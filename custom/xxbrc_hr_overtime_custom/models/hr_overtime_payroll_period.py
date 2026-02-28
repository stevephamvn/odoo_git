from odoo import fields, models


class HrOvertimePayrollPeriod(models.Model):
    _name = "hr.overtime.payroll.period"
    _description = "Kỳ tính lương OT"
    _order = "code"

    name = fields.Char(string="Tên tháng", required=True)
    code = fields.Char(string="Mã", required=True)
    
    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Mã tháng phải là duy nhất!'),
    ]

