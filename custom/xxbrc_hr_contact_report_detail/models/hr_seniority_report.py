# -*- coding: utf-8 -*-
"""
Model báo cáo thâm niên công tác
Tính toán thâm niên dựa trên ngày vào làm việc của nhân viên
"""
from odoo import models, fields, api
from dateutil.relativedelta import relativedelta


class HrEmployeeSeniority(models.Model):
    """Kế thừa hr.employee để bổ sung tính toán thâm niên"""
    _inherit = 'hr.employee'

    seniority_years = fields.Integer(
        string="Thâm niên (Năm)",
        compute='_compute_seniority',
        store=False,
    )
    seniority_months = fields.Integer(
        string="Thâm niên (Tháng)",
        compute='_compute_seniority',
        store=False,
    )
    seniority_days = fields.Integer(
        string="Thâm niên (Ngày)",
        compute='_compute_seniority',
        store=False,
    )
    seniority_display = fields.Char(
        string="Thâm niên",
        compute='_compute_seniority',
        store=False,
    )

    @api.depends('first_contract_date')
    def _compute_seniority(self):
        """Tính thâm niên công tác dựa trên ngày bắt đầu hợp đồng đầu tiên"""
        today = fields.Date.today()
        for employee in self:
            start_date = employee.first_contract_date
            if start_date:
                delta = relativedelta(today, start_date)
                employee.seniority_years = delta.years
                employee.seniority_months = delta.months
                employee.seniority_days = delta.days
                
                parts = []
                if delta.years > 0:
                    parts.append(f"{delta.years} năm")
                if delta.months > 0:
                    parts.append(f"{delta.months} tháng")
                if delta.days > 0:
                    parts.append(f"{delta.days} ngày")
                employee.seniority_display = ' '.join(parts) if parts else '0 ngày'
            else:
                employee.seniority_years = 0
                employee.seniority_months = 0
                employee.seniority_days = 0
                employee.seniority_display = ''
