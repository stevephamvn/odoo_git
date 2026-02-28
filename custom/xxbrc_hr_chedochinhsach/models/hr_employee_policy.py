# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrEmployeePolicy(models.Model):
    _name = 'hr.employee.policy'
    _description = 'Phiếu Chính sách Chế độ Nhân viên'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_from desc, id desc'

    name = fields.Char(
        string='Mã phiếu',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        tracking=True
    )
    
    decision_number = fields.Char(
        string='Số QĐ/Tờ trình',
        tracking=True
    )
    
    # Loại chế độ (không còn bắt buộc, sử dụng policy_category_id thay thế)
    policy_type = fields.Selection([
        ('sick', 'Ốm đau'),
        ('maternity', 'Thai sản'),
        ('bereavement', 'Hiếu'),
        ('wedding', 'Hỷ'),
        ('other', 'Khác'),
    ], string='Loại chế độ', tracking=True)
    
    policy_category_id = fields.Many2one(
        'hr.policy.category',
        string='Danh mục chính sách',
        tracking=True
    )
    
    # Thông tin nhân viên
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True,
        tracking=True
    )
    
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        related='employee_id.department_id',
        store=True,
        readonly=True
    )
    
    job_id = fields.Many2one(
        'hr.job',
        string='Chức vụ',
        related='employee_id.job_id',
        store=True,
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        tracking=True
    )
    
    # Thời gian
    date_from = fields.Date(
        string='Từ ngày',
        required=True,
        tracking=True
    )
    
    date_to = fields.Date(
        string='Đến ngày',
        tracking=True
    )
    
    # Định mức
    quota = fields.Float(
        string='Định mức',
        tracking=True,
        help='Số ngày hoặc số tiền được hưởng'
    )
    
    quota_type = fields.Selection([
        ('days', 'Số ngày'),
        ('amount', 'Số tiền'),
    ], string='Loại định mức', default='days')
    
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.company.currency_id
    )
    
    # Trạng thái
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Xác nhận'),
        ('approved', 'Đã duyệt'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái', default='draft', tracking=True)
    
    # Đính kèm tờ trình
    proposal_attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_employee_policy_proposal_attachment_rel',
        'policy_id',
        'attachment_id',
        string='Đính kèm tờ trình'
    )
    
    # Đính kèm khác
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_employee_policy_attachment_rel',
        'policy_id',
        'attachment_id',
        string='File đính kèm'
    )
    
    attachment_count = fields.Integer(
        string='Số file đính kèm',
        compute='_compute_attachment_count'
    )
    
    note = fields.Text(
        string='Ghi chú'
    )

    @api.depends('attachment_ids', 'proposal_attachment_ids')
    def _compute_attachment_count(self):
        for record in self:
            record.attachment_count = len(record.attachment_ids) + len(record.proposal_attachment_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('hr.employee.policy') or 'New'
        return super().create(vals_list)

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_view_attachments(self):
        self.ensure_one()
        all_attachments = self.attachment_ids | self.proposal_attachment_ids
        return {
            'name': 'File đính kèm',
            'type': 'ir.actions.act_window',
            'res_model': 'ir.attachment',
            'view_mode': 'kanban,list,form',
            'domain': [('id', 'in', all_attachments.ids)],
            'context': {
                'default_res_model': self._name,
                'default_res_id': self.id,
            },
        }

    def action_download_attachments(self):
        """Download tất cả file đính kèm"""
        self.ensure_one()
        all_attachments = self.attachment_ids | self.proposal_attachment_ids
        if not all_attachments:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Thông báo',
                    'message': 'Không có file đính kèm nào.',
                    'type': 'warning',
                    'sticky': False,
                }
            }
        # Nếu chỉ có 1 file, tải trực tiếp
        if len(all_attachments) == 1:
            attachment = all_attachments[0]
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'self',
            }
        # Nếu có nhiều file, tải file đầu tiên (hoặc có thể zip - cần module bổ sung)
        # Hiện tại mở popup để người dùng chọn file tải
        return {
            'name': 'Chọn file để tải',
            'type': 'ir.actions.act_window',
            'res_model': 'ir.attachment',
            'view_mode': 'list',
            'domain': [('id', 'in', all_attachments.ids)],
            'target': 'new',
        }
