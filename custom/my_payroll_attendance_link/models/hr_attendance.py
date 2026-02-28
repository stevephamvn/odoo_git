# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime, timedelta
from pytz import timezone, UTC

class HrAttendance(models.Model):
    _inherit = 'hr.attendance'
    
    overtime_type = fields.Selection([
        ('normal', 'OT Ngày thường (150%)'),
        ('weekend', 'OT Ngày nghỉ (200%)'),
        ('holiday', 'OT Ngày lễ (300%)')
    ], string='Loại OT', compute='_compute_overtime_type', store=True, 
       help='Phân loại tự động dựa vào ngày làm việc')
    
    @api.depends('check_in', 'employee_id')
    def _compute_overtime_type(self):
        """Tự động phân loại OT dựa vào ngày check-in"""
        for record in self:
            if not record.check_in or not record.employee_id:
                record.overtime_type = False
                continue
            
            # Lấy timezone của user hoặc UTC
            user_tz = self.env.user.tz or 'UTC'
            tz = timezone(user_tz)
            
            # Chuyển check_in sang giờ địa phương
            local_checkin = record.check_in.astimezone(tz)
            local_date = local_checkin.date()
            
            # Lấy hợp đồng của nhân viên
            contract = record.employee_id.contract_id
            
            # Kiểm tra ngày lễ
            if contract and contract.resource_calendar_id:
                # Tìm ngày lễ trong khoảng thời gian check_in
                public_holiday = self.env['resource.calendar.leaves'].search([
                    ('calendar_id', '=', contract.resource_calendar_id.id),
                    ('date_from', '<=', record.check_in),
                    ('date_to', '>=', record.check_in),
                ], limit=1)
                
                if public_holiday:
                    record.overtime_type = 'holiday'
                    continue
            
            # Kiểm tra cuối tuần
            # weekday(): Thứ 2=0, Thứ 3=1, ..., Thứ 7=5, CN=6
            if local_date.weekday() >= 5:
                record.overtime_type = 'weekend'
            else:
                record.overtime_type = 'normal'