# -*- coding: utf-8 -*-
"""
Model danh mục bậc lương
"""
from odoo import models, fields, api


class HrSalaryGrade(models.Model):
    """Danh mục bậc lương"""
    _name = 'hr.salary.grade'
    _description = 'Danh mục bậc lương'
    _order = 'sequence, code'

    # Mã bậc
    code = fields.Char(
        string="Mã",
        required=True,
        help="Mã bậc lương"
    )
    
    # Chức vụ
    position = fields.Char(
        string="Chức vụ",
        help="Chức vụ/Ngạch lương"
    )
    
    # Bậc
    grade = fields.Char(
        string="Bậc",
        required=True,
        help="Bậc lương"
    )
    
    # Hệ số
    coefficient = fields.Float(
        string="Hệ số",
        digits=(10, 2),
        help="Hệ số lương"
    )
    
    # Thứ tự sắp xếp
    sequence = fields.Integer(
        string="Thứ tự",
        default=10
    )
    
    # Trạng thái hoạt động
    active = fields.Boolean(
        string="Hoạt động",
        default=True
    )
    
    # Ghi chú
    note = fields.Text(
        string="Ghi chú"
    )

    # Tên hiển thị
    name = fields.Char(
        string="Tên hiển thị",
        compute='_compute_name',
        store=True
    )

    @api.depends('code', 'position', 'grade', 'coefficient')
    def _compute_name(self):
        """Tính tên hiển thị từ các trường"""
        for record in self:
            parts = []
            if record.code:
                parts.append(f"[{record.code}]")
            if record.position:
                parts.append(record.position)
            if record.grade:
                parts.append(f"- Bậc {record.grade}")
            if record.coefficient:
                parts.append(f"(HS: {record.coefficient})")
            record.name = ' '.join(parts) if parts else 'N/A'

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Mã bậc lương phải là duy nhất!')
    ]
