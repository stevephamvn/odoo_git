# -*- coding: utf-8 -*-
from odoo import fields, models


class ResBank(models.Model):
    _inherit = "res.bank"

    # Override label cho field gốc để tránh phụ thuộc vào external id của view (Odoo 18)
    name = fields.Char(string="Tên ngân hàng", required=True)


