# -*- coding: utf-8 -*-
from odoo import models, fields


class HrDecisionType(models.Model):
    _name = "hr.decision.type"
    _description = "Loại quyết định"
    _order = "sequence, id"

    name = fields.Char(string="Tên loại quyết định", required=True)
    code = fields.Char(string="Mã loại")
    sequence = fields.Integer(string="Thứ tự", default=10)
    active = fields.Boolean(string="Hoạt động", default=True)
