# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployeeRelationInherit(models.Model):
    """Inherit to add active field for hiding unwanted relations"""
    _inherit = 'hr.employee.relation'

    active = fields.Boolean(string='Active', default=True)
