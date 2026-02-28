# -*- coding: utf-8 -*-
from odoo import models, fields

class PurchaseOrderLine(models.Model):
    # Kế thừa model gốc
    _inherit = 'purchase.order.line'

    # Thêm trường mới
    # 'x_' là tiền tố tiêu chuẩn cho các trường tùy chỉnh
    x_custom_note = fields.Char(string="Cột customize")