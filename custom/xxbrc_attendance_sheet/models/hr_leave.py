# -*- coding: utf-8 -*-

from odoo import api, models, _
from datetime import timedelta
import logging

_logger = logging.getLogger(__name__)


class HrLeave(models.Model):
    _inherit = "hr.leave"

    def action_approve(self):
        """Override để tự động cập nhật grid khi phê duyệt đơn nghỉ"""
        res = super(HrLeave, self).action_approve()
        
        # Tự động cập nhật grid cho từng đơn nghỉ được phê duyệt
        for leave in self:
            if leave.state == 'validate' and leave.employee_id:
                self._update_grid_for_leave(leave)
        
        return res

    def action_validate(self, check_state=True):
        """Override để tự động cập nhật grid khi validate đơn nghỉ"""
        res = super(HrLeave, self).action_validate(check_state=check_state)
        
        # Tự động cập nhật grid cho từng đơn nghỉ được validate
        for leave in self:
            if leave.state == 'validate' and leave.employee_id:
                self._update_grid_for_leave(leave)
        
        return res

    def _update_grid_for_leave(self, leave):
        """Cập nhật grid record cho đơn nghỉ
        
        Args:
            leave: hr.leave record đã được phê duyệt
        """
        if not leave.request_date_from or not leave.request_date_to:
            return
        
        Grid = self.env['hr.monthly.attendance.grid']
        
        # Lấy code của loại nghỉ
        leave_code = (
            leave.holiday_status_id.code 
            if leave.holiday_status_id and leave.holiday_status_id.code 
            else "P"
        )
        
        # Nếu nghỉ nửa ngày
        if leave.number_of_days == 0.5:
            leave_code = f"{leave_code}/2"
        
        # Duyệt qua từng tháng có ngày nghỉ
        current_date = leave.request_date_from
        while current_date <= leave.request_date_to:
            year = current_date.year
            month = current_date.month
            
            # Tìm hoặc tạo grid record cho tháng này
            grid_record = Grid.search([
                ('employee_id', '=', leave.employee_id.id),
                ('month', '=', str(month)),
                ('year', '=', year),
            ], limit=1)
            
            if not grid_record:
                # Nếu chưa có grid record, tạo mới
                grid_record = Grid.create({
                    'employee_id': leave.employee_id.id,
                    'month': str(month),
                    'year': year,
                })
                _logger.info(
                    f"✨ Created new grid record: {leave.employee_id.name} - {month}/{year}"
                )
            
            # Cập nhật các ngày trong tháng hiện tại
            import calendar
            last_day = calendar.monthrange(year, month)[1]
            
            month_start = current_date if current_date.month == month else current_date.replace(day=1)
            if leave.request_date_to.month == month and leave.request_date_to.year == year:
                month_end = leave.request_date_to
            else:
                month_end = current_date.replace(day=last_day)
            
            # Cập nhật từng ngày
            temp_date = month_start
            while temp_date <= month_end and temp_date <= leave.request_date_to:
                day_num = temp_date.day
                field_name = f"day_{day_num:02d}"
                
                # Cập nhật giá trị
                setattr(grid_record, field_name, leave_code)
                
                _logger.info(
                    f"✓ Updated {field_name} = '{leave_code}' for {leave.employee_id.name}"
                )
                
                # Chuyển sang ngày tiếp theo
                temp_date = temp_date + timedelta(days=1)
            
            # Trigger recompute totals
            grid_record._compute_totals()
            
            # Chuyển sang tháng tiếp theo
            if month == 12:
                current_date = current_date.replace(year=year+1, month=1, day=1)
            else:
                current_date = current_date.replace(month=month+1, day=1)
        
        _logger.info(
            f"🎉 Grid updated for leave: {leave.employee_id.name} - "
            f"{leave.request_date_from} to {leave.request_date_to} ({leave_code})"
        )

    def action_refuse(self):
        """Override để xóa dữ liệu grid khi từ chối đơn nghỉ"""
        # Lưu thông tin trước khi refuse
        leaves_to_clear = []
        for leave in self:
            if leave.state == 'validate' and leave.employee_id:
                leaves_to_clear.append({
                    'employee_id': leave.employee_id.id,
                    'date_from': leave.request_date_from,
                    'date_to': leave.request_date_to,
                })
        
        res = super(HrLeave, self).action_refuse()
        
        # Xóa dữ liệu grid cho những đơn đã từ chối
        for leave_info in leaves_to_clear:
            self._clear_grid_for_leave(leave_info)
        
        return res

    def _clear_grid_for_leave(self, leave_info):
        """Xóa dữ liệu grid cho đơn nghỉ bị từ chối
        
        Args:
            leave_info: dict chứa employee_id, date_from, date_to
        """
        Grid = self.env['hr.monthly.attendance.grid']
        
        current_date = leave_info['date_from']
        while current_date <= leave_info['date_to']:
            year = current_date.year
            month = current_date.month
            
            grid_record = Grid.search([
                ('employee_id', '=', leave_info['employee_id']),
                ('month', '=', str(month)),
                ('year', '=', year),
            ], limit=1)
            
            if grid_record:
                # Xóa giá trị các ngày
                import calendar
                last_day = calendar.monthrange(year, month)[1]
                
                month_start = current_date if current_date.month == month else current_date.replace(day=1)
                if leave_info['date_to'].month == month and leave_info['date_to'].year == year:
                    month_end = leave_info['date_to']
                else:
                    month_end = current_date.replace(day=last_day)
                
                temp_date = month_start
                while temp_date <= month_end and temp_date <= leave_info['date_to']:
                    day_num = temp_date.day
                    field_name = f"day_{day_num:02d}"
                    setattr(grid_record, field_name, "")
                    temp_date = temp_date + timedelta(days=1)
                
                # Trigger recompute
                grid_record._compute_totals()
                
                _logger.info(f"🗑️ Cleared grid for refused leave: {leave_info}")
            
            # Chuyển sang tháng tiếp theo
            if month == 12:
                current_date = current_date.replace(year=year+1, month=1, day=1)
            else:
                current_date = current_date.replace(month=month+1, day=1)

    def write(self, vals):
        """Override write để cập nhật grid khi sửa đơn nghỉ đã duyệt"""
        res = super(HrLeave, self).write(vals)
        
        # Nếu sửa ngày nghỉ của đơn đã duyệt, cập nhật lại grid
        if any(field in vals for field in ['request_date_from', 'request_date_to', 'number_of_days']):
            for leave in self:
                if leave.state == 'validate' and leave.employee_id:
                    # Xóa dữ liệu cũ và cập nhật mới
                    self._update_grid_for_leave(leave)
        
        return res

    def unlink(self):
        """Override unlink để xóa dữ liệu grid khi xóa đơn nghỉ"""
        # Lưu thông tin trước khi xóa
        leaves_to_clear = []
        for leave in self:
            if leave.state == 'validate' and leave.employee_id:
                leaves_to_clear.append({
                    'employee_id': leave.employee_id.id,
                    'date_from': leave.request_date_from,
                    'date_to': leave.request_date_to,
                })
        
        res = super(HrLeave, self).unlink()
        
        # Xóa dữ liệu grid
        for leave_info in leaves_to_clear:
            self._clear_grid_for_leave(leave_info)
        
        return res
