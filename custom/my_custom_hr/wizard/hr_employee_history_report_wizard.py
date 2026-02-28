# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class HrEmployeeHistoryReportWizard(models.TransientModel):
    _name = 'hr.employee.history.report.wizard'
    _description = 'Wizard báo cáo lịch sử nhân viên'

    x_manhanvien = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True
    )
    
    include_contracts = fields.Boolean(
        string='Hợp đồng',
        default=True
    )
    include_family = fields.Boolean(
        string='Quan hệ gia đình',
        default=True
    )
    include_education = fields.Boolean(
        string='Học vấn',
        default=True
    )
    include_job_history = fields.Boolean(
        string='Lịch sử công việc',
        default=True
    )
    
    export_format = fields.Selection([
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
    ], string='Định dạng xuất', default='pdf', required=True)

    def action_print_report(self):
        """In báo cáo lịch sử nhân viên"""
        self.ensure_one()
        
        if not self.x_manhanvien:
            raise UserError(_('Vui lòng chọn nhân viên!'))
        
        data = {
            'x_manhanvien': self.x_manhanvien.id,
            'include_contracts': self.include_contracts,
            'include_family': self.include_family,
            'include_education': self.include_education,
            'include_job_history': self.include_job_history,
        }
        
        return self.env.ref('my_custom_hr.action_report_employee_history').report_action(self.x_manhanvien, data=data)
