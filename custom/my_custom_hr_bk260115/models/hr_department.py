# -*- coding: utf-8 -*-
from odoo import models, fields


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    # Trường mã phòng/ban (dạng text)
    x_department_code = fields.Char(
        string="Mã phòng/ban",
        help="Mã định danh của phòng/ban"
    )
