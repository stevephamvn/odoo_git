# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrPolicyCategory(models.Model):
    _name = 'hr.policy.category'
    _description = 'Danh mục Chính sách Chế độ'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'sequence, id'

    name = fields.Char(
        string='Tên chính sách',
        required=True,
        tracking=True
    )
    code = fields.Char(
        string='Mã chính sách',
        tracking=True
    )
    sequence = fields.Integer(
        string='Thứ tự',
        default=10
    )
    
    # Loại chế độ
    policy_type = fields.Selection([
        ('sick', 'Ốm đau'),
        ('maternity', 'Thai sản'),
        ('bereavement', 'Hiếu'),
        ('wedding', 'Hỷ'),
        ('other', 'Khác'),
    ], string='Loại chế độ', required=True, tracking=True)
    
    # Thời gian áp dụng
    date_from = fields.Date(
        string='Từ ngày',
        tracking=True
    )
    date_to = fields.Date(
        string='Đến ngày',
        tracking=True
    )
    
    # Chức vụ áp dụng
    job_ids = fields.Many2many(
        'hr.job',
        'hr_policy_category_job_rel',
        'policy_id',
        'job_id',
        string='Chức vụ áp dụng',
        help='Để trống nếu áp dụng cho tất cả chức vụ'
    )
    
    # Giá trị áp dụng
    value_type = fields.Selection([
        ('days', 'Số ngày'),
        ('amount', 'Số tiền'),
        ('percent', 'Phần trăm'),
    ], string='Loại giá trị', default='days')
    
    value = fields.Float(
        string='Giá trị',
        tracking=True
    )
    
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.company.currency_id
    )
    
    description = fields.Text(
        string='Mô tả'
    )
    
    active = fields.Boolean(
        string='Hoạt động',
        default=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company
    )

    @api.depends('name', 'code')
    def _compute_display_name(self):
        for record in self:
            if record.code:
                record.display_name = f"[{record.code}] {record.name}"
            else:
                record.display_name = record.name
