# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
from odoo import models, fields

class HrEmployee(models.Model):
    # Kế thừa model 'hr.employee' có sẵn
    _inherit = 'hr.employee'

    # Thêm trường mới của bạn
    x_manhanvien = fields.Char(
        string="Mã Nhân Viên", 
        copy=False,
        help="Mã nhân viên tùy chỉnh, dùng để import và liên kết dữ liệu."
    )

    # --- THÊM RÀNG BUỘC DUY NHẤT ---
    _sql_constraints = [
        ('x_manhanvien_uniq', 'unique(x_manhanvien)', 'Mã Nhân Viên này đã tồn tại trên hệ thống!')
    ]