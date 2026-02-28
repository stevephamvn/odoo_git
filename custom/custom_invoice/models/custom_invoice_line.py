# -*- coding: utf-8 -*-
# ==========================================================
#  File: custom_invoice_line.py
#  Mô tả: Định nghĩa model chi tiết hóa đơn tùy chỉnh (Custom Invoice Line)
# ==========================================================

from odoo import models, fields, api


class CustomInvoiceLine(models.Model):
    """
    Model con lưu chi tiết từng dòng của hóa đơn tùy chỉnh.
    Mỗi dòng tương ứng với một sản phẩm trong hóa đơn.
    """
    _name = 'custom.invoice.line'
    _description = 'Dòng hóa đơn tùy chỉnh'

    # ==========================================================
    # 1️⃣ Các trường dữ liệu (fields)
    # ==========================================================

    invoice_id = fields.Many2one(
        'custom.invoice',
        string='Hóa đơn',
        ondelete='cascade'
    )

    product_id = fields.Many2one(
        'product.product',
        string='Sản phẩm',
        help='Chọn sản phẩm áp dụng cho dòng hóa đơn này'
    )

    quantity = fields.Float(
        string='Số lượng',
        default=1.0,
        help='Nhập số lượng sản phẩm trong dòng hóa đơn này'
    )

    price_unit = fields.Float(
        string='Đơn giá',
        default=0.0,
        help='Đơn giá của sản phẩm tại thời điểm lập hóa đơn'
    )

    subtotal = fields.Float(
        string='Thành tiền',
        compute='_compute_subtotal',
        store=True,
        help='Tổng tiền cho dòng này = Số lượng × Đơn giá'
    )

    # ✅ KHÔNG liên kết đến invoice_id.currency_id nữa
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        help='Chọn loại tiền tệ cho dòng hóa đơn này'
    )
   
    

    # ==========================================================
    # 2️⃣ Hàm tính toán (Compute methods)
    # ==========================================================

    @api.depends('quantity', 'price_unit')
    def _compute_subtotal(self):
        """Tính trường 'subtotal' = quantity × price_unit"""
        for line in self:
            line.subtotal = line.quantity * line.price_unit

    # ==========================================================
    # 3️⃣ Hàm onchange (Tự động cập nhật đơn giá)
    # ==========================================================

    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Tự động cập nhật đơn giá khi người dùng chọn sản phẩm"""
        for line in self:
            if line.product_id:
                line.price_unit = line.product_id.list_price

    # ==========================================================
    # 4️⃣ Tùy chọn: Hiển thị tên dòng hóa đơn
    # ==========================================================

    def name_get(self):
        """Hiển thị tên dòng hóa đơn trong form chọn"""
        result = []
        for line in self:
            name = f"{line.product_id.display_name or 'Chưa chọn sản phẩm'} - SL: {line.quantity}"
            result.append((line.id, name))
        return result
