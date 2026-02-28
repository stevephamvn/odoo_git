# -*- coding: utf-8 -*-

from odoo import models, fields


class HrDisciplineType(models.Model):
    """Loại quyết định kỷ luật"""
    _name = 'hr.discipline.type'
    _description = 'Loại Quyết định Kỷ luật'
    _order = 'sequence, name'

    name = fields.Char(string='Tên loại kỷ luật', required=True)
    code = fields.Char(string='Mã', size=20)
    sequence = fields.Integer(string='Thứ tự', default=10)
    description = fields.Text(string='Mô tả')
    active = fields.Boolean(string='Hoạt động', default=True)
