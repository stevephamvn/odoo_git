# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrContractDependentCount(models.Model):
    """
    Inherit hr.contract để tính tự động số người phụ thuộc
    từ bảng hr.employee.dependent
    """
    _inherit = 'hr.contract'

    # Override field so_nguoi_phu_thuoc thành computed field
    so_nguoi_phu_thuoc = fields.Integer(
        string="Số người phụ thuộc được giảm trừ",
        compute="_compute_so_nguoi_phu_thuoc",
        store=True,
        help="Tự động đếm số người phụ thuộc đang active từ danh sách người phụ thuộc"
    )

    @api.depends('employee_id', 'employee_id.dependent_ids', 'employee_id.dependent_ids.is_active')
    def _compute_so_nguoi_phu_thuoc(self):
        """Tự động đếm số người phụ thuộc đang active từ bảng hr.employee.dependent"""
        for record in self:
            if record.employee_id and hasattr(record.employee_id, 'dependent_ids'):
                # Đếm số người phụ thuộc có is_active = True
                record.so_nguoi_phu_thuoc = len(
                    record.employee_id.dependent_ids.filtered(lambda d: d.is_active)
                )
            else:
                record.so_nguoi_phu_thuoc = 0
