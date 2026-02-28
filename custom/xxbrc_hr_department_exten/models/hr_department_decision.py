# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrDepartmentDecision(models.Model):
    _name = 'hr.department.decision'
    _description = 'Quyết định của phòng ban'
    _order = 'decision_date desc, id desc'

    name = fields.Char(
        string='Tên quyết định',
        required=True,
        help='Tên đầy đủ của quyết định'
    )
    
    decision_number = fields.Char(
        string='Số quyết định',
        required=True,
        help='Số hiệu quyết định'
    )
    
    decision_type = fields.Selection(
        selection=[
            ('function', 'Quyết định Chức năng, nhiệm vụ'),
            ('establishment', 'Quyết định thành lập'),
            ('merger', 'Quyết định sát nhập'),
        ],
        string='Loại quyết định',
        required=True,
        help='Phân loại quyết định'
    )
    
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        required=True,
        ondelete='cascade',
        help='Phòng ban liên quan đến quyết định'
    )
    
    decision_date = fields.Date(
        string='Ngày ký',
        required=True,
        help='Ngày ký ban hành quyết định'
    )
    
    effective_date = fields.Date(
        string='Ngày hiệu lực',
        required=True,
        help='Ngày quyết định có hiệu lực'
    )
    
    status = fields.Selection(
        selection=[
            ('active', 'Hiệu lực'),
            ('inactive', 'Hết hiệu lực'),
        ],
        string='Trạng thái',
        default='active',
        required=True,
        help='Trạng thái hiện tại của quyết định'
    )
    
    description = fields.Text(
        string='Mô tả',
        help='Mô tả chi tiết nội dung quyết định'
    )
    
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_department_decision_attachment_rel',
        'decision_id',
        'attachment_id',
        string='Tài liệu đính kèm',
        help='Tệp đính kèm quyết định (PDF, Word, v.v.)'
    )
    
    @api.constrains('attachment_ids')
    def _check_attachment_limit(self):
        """Chỉ cho phép tối đa 1 file đính kèm"""
        for record in self:
            if len(record.attachment_ids) > 1:
                from odoo.exceptions import ValidationError
                raise ValidationError("Chỉ được phép đính kèm 1 file quyết định duy nhất!")
    
    def action_download_attachment(self):
        """Tải file đính kèm"""
        self.ensure_one()
        if not self.attachment_ids:
            from odoo.exceptions import ValidationError
            raise ValidationError("Không có file đính kèm để tải!")
        
        attachment = self.attachment_ids[0]  # Lấy file đầu tiên
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
    
    @api.onchange('effective_date')
    def _onchange_effective_date(self):
        """Tự động cập nhật trạng thái dựa trên ngày hiệu lực"""
        if self.effective_date:
            today = fields.Date.today()
            if self.effective_date <= today:
                self.status = 'active'
            else:
                self.status = 'inactive'
    
    def name_get(self):
        """Hiển thị tên với số quyết định"""
        result = []
        for record in self:
            name = f'[{record.decision_number}] {record.name}'
            result.append((record.id, name))
        return result
