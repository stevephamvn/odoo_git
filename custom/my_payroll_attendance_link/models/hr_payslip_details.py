# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class HrPayslipAttendanceDetail(models.Model):
    """
    Chi tiết chấm công từng ngày trong phiếu lương
    """
    _name = 'hr.payslip.attendance.detail'
    _description = 'Payslip Attendance Detail'
    _order = 'date desc'
    
    payslip_id = fields.Many2one('hr.payslip', string='Phiếu lương', required=True, ondelete='cascade')
    date = fields.Date(string='Ngày', required=True)
    day_of_week = fields.Char(string='Thứ', compute='_compute_day_of_week', store=True)
    attendance_id = fields.Many2one('hr.attendance', string='Chấm công')
    check_in = fields.Datetime(string='Giờ vào')
    check_out = fields.Datetime(string='Giờ ra')
    worked_hours = fields.Float(string='Giờ làm', digits=(16, 2))
    overtime_type = fields.Selection([
        ('normal', 'Ngày thường'),
        ('weekend', 'Cuối tuần'),
        ('holiday', 'Ngày lễ')
    ], string='Loại ngày')
    standard_hours = fields.Float(string='Giờ chuẩn', default=8.0)
    overtime_hours = fields.Float(string='Giờ OT', compute='_compute_overtime', store=True)
    
    @api.depends('date')
    def _compute_day_of_week(self):
        weekdays = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật']
        for record in self:
            if record.date:
                record.day_of_week = weekdays[record.date.weekday()]
            else:
                record.day_of_week = ''
    
    @api.depends('worked_hours', 'overtime_type', 'standard_hours')
    def _compute_overtime(self):
        for record in self:
            if record.overtime_type == 'normal':
                # Ngày thường: OT = giờ làm - giờ chuẩn
                record.overtime_hours = max(0, record.worked_hours - record.standard_hours)
            elif record.overtime_type in ('weekend', 'holiday'):
                # Cuối tuần/Lễ: toàn bộ là OT
                record.overtime_hours = record.worked_hours
            else:
                record.overtime_hours = 0


class HrPayslipSalaryDetail(models.Model):
    """
    Chi tiết tính lương từng ngày trong phiếu lương
    """
    _name = 'hr.payslip.salary.detail'
    _description = 'Payslip Salary Detail'
    _order = 'date desc'
    
    payslip_id = fields.Many2one('hr.payslip', string='Phiếu lương', required=True, ondelete='cascade')
    date = fields.Date(string='Ngày', required=True)
    day_of_week = fields.Char(string='Thứ', compute='_compute_day_of_week', store=True)
    overtime_type = fields.Selection([
        ('normal', 'Ngày thường'),
        ('weekend', 'Cuối tuần'),
        ('holiday', 'Ngày lễ')
    ], string='Loại ngày', required=True)
    
    # Giờ làm
    worked_hours = fields.Float(string='Giờ làm', digits=(16, 2))
    standard_hours = fields.Float(string='Giờ chuẩn', digits=(16, 2))
    overtime_hours = fields.Float(string='Giờ OT', digits=(16, 2))
    
    # Lương
    hourly_rate = fields.Monetary(string='Lương giờ chuẩn', currency_field='currency_id')
    standard_salary = fields.Monetary(string='Lương giờ chuẩn', currency_field='currency_id', compute='_compute_salary', store=True)
    overtime_rate = fields.Float(string='Hệ số OT', digits=(16, 2))
    overtime_salary = fields.Monetary(string='Lương OT', currency_field='currency_id', compute='_compute_salary', store=True)
    total_salary = fields.Monetary(string='Tổng lương ngày', currency_field='currency_id', compute='_compute_salary', store=True)
    
    currency_id = fields.Many2one('res.currency', string='Currency', 
                                   related='payslip_id.company_id.currency_id')
    
    @api.depends('date')
    def _compute_day_of_week(self):
        weekdays = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật']
        for record in self:
            if record.date:
                record.day_of_week = weekdays[record.date.weekday()]
            else:
                record.day_of_week = ''
    
    @api.depends('standard_hours', 'overtime_hours', 'hourly_rate', 'overtime_rate')
    def _compute_salary(self):
        for record in self:
            # Lương giờ chuẩn
            record.standard_salary = record.standard_hours * record.hourly_rate
            
            # Lương OT
            record.overtime_salary = record.overtime_hours * record.hourly_rate * record.overtime_rate
            
            # Tổng
            record.total_salary = record.standard_salary + record.overtime_salary


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'
    
    
    def _compute_detail_lines(self):
        """
        Tính toán chi tiết chấm công và lương từng ngày
        """
        for payslip in self:
            if not payslip.employee_id or not payslip.date_from or not payslip.date_to:
                continue
            
            # Xóa detail cũ
            payslip.attendance_detail_ids.unlink()
            payslip.salary_detail_ids.unlink()
            
            # Lấy attendance
            attendances = self.env['hr.attendance'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('check_in', '>=', payslip.date_from),
                ('check_in', '<=', payslip.date_to),
                ('check_out', '!=', False),
            ])
            
            if not attendances:
                continue
            
            # Timezone
            from pytz import timezone
            user_tz = self.env.user.tz or 'UTC'
            tz = timezone(user_tz)
            
            # Lương giờ
            contract = payslip.contract_id
            if not contract:
                continue
                
            standard_hours = contract.resource_calendar_id.hours_per_day or 8.0
            monthly_wage = contract.wage
            hourly_rate = monthly_wage / (22 * standard_hours)  # Lương giờ
            
            # Nhóm theo ngày
            daily_data = {}
            for att in attendances:
                local_date = att.check_in.astimezone(tz).date()
                
                if local_date not in daily_data:
                    daily_data[local_date] = {
                        'attendance_id': att.id,
                        'check_in': att.check_in,
                        'check_out': att.check_out,
                        'worked_hours': 0,
                        'overtime_type': att.overtime_type,
                    }
                
                daily_data[local_date]['worked_hours'] += att.worked_hours
            
            # Tạo detail lines
            for work_date, data in daily_data.items():
                # 1. Attendance detail
                self.env['hr.payslip.attendance.detail'].create({
                    'payslip_id': payslip.id,
                    'date': work_date,
                    'attendance_id': data['attendance_id'],
                    'check_in': data['check_in'],
                    'check_out': data['check_out'],
                    'worked_hours': data['worked_hours'],
                    'overtime_type': data['overtime_type'],
                    'standard_hours': standard_hours,
                })
                
                # 2. Salary detail
                ot_type = data['overtime_type']
                worked_hours = data['worked_hours']
                
                if ot_type == 'holiday':
                    std_hours = 0
                    ot_hours = worked_hours
                    ot_rate = 3.0  # 300%
                elif ot_type == 'weekend':
                    std_hours = 0
                    ot_hours = worked_hours
                    ot_rate = 2.0  # 200%
                else:  # normal
                    std_hours = min(worked_hours, standard_hours)
                    ot_hours = max(0, worked_hours - standard_hours)
                    ot_rate = 1.5  # 150%
                
                self.env['hr.payslip.salary.detail'].create({
                    'payslip_id': payslip.id,
                    'date': work_date,
                    'overtime_type': ot_type,
                    'worked_hours': worked_hours,
                    'standard_hours': std_hours,
                    'overtime_hours': ot_hours,
                    'hourly_rate': hourly_rate,
                    'overtime_rate': ot_rate,
                })
    
    def compute_sheet(self):
        """Override compute_sheet để tính detail lines"""
        res = super(HrPayslip, self).compute_sheet()
        self._compute_detail_lines()
        return res