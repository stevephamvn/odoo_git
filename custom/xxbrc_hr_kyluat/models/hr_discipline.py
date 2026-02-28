# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class HrDiscipline(models.Model):
    """Quyết định kỷ luật"""
    _name = 'hr.discipline'
    _description = 'Quyết định Kỷ luật'
    _order = 'sign_date desc, id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Số phiếu - tự sinh
    reference_code = fields.Char(
        string='Số phiếu',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
        tracking=True
    )
    
    # Số quyết định - nhập tay
    name = fields.Char(
        string='Số quyết định',
        tracking=True,
        help='Số quyết định trên văn bản (nhập tay)'
    )
    
    sign_date = fields.Date(
        string='Ngày ký',
        required=True,
        default=fields.Date.today,
        tracking=True
    )
    
    effective_date = fields.Date(
        string='Ngày hiệu lực',
        tracking=True
    )
    
    summary = fields.Text(
        string='Trích yếu',
        tracking=True
    )
    
    discipline_type_id = fields.Many2one(
        'hr.discipline.type',
        string='Loại quyết định',
        tracking=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company,
        tracking=True
    )
    
    scope = fields.Selection([
        ('individual', 'Cá nhân'),
        ('collective', 'Tập thể'),
    ], string='Phạm vi áp dụng', required=True, default='individual', tracking=True)
    
    # Cá nhân (multi-select)
    employee_ids = fields.Many2many(
        'hr.employee',
        'hr_discipline_employee_rel',
        'discipline_id',
        'employee_id',
        string='Nhân viên',
        tracking=True
    )
    
    # Tập thể (multi-select departments)
    department_ids = fields.Many2many(
        'hr.department',
        'hr_discipline_department_rel',
        'discipline_id',
        'department_id',
        string='Phòng/Ban',
        tracking=True
    )
    
    # Phòng ban - hiển thị khi chọn 1 cá nhân
    employee_department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        compute='_compute_employee_info',
        store=True
    )
    
    # Chức vụ - hiển thị khi chọn 1 cá nhân
    job_id = fields.Many2one(
        'hr.job',
        string='Chức vụ',
        compute='_compute_employee_info',
        store=True
    )
    
    # Bản scan quyết định đã ký
    scan_attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_discipline_scan_attachment_rel',
        'discipline_id',
        'attachment_id',
        string='Bản scan QĐ đã ký'
    )
    
    # Phụ lục đính kèm
    appendix_attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_discipline_appendix_attachment_rel',
        'discipline_id',
        'attachment_id',
        string='Phụ lục đính kèm'
    )
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái', default='draft', tracking=True)
    
    note = fields.Text(string='Ghi chú')

    @api.depends('employee_ids', 'scope')
    def _compute_employee_info(self):
        for rec in self:
            if rec.scope == 'individual' and len(rec.employee_ids) == 1:
                rec.job_id = rec.employee_ids[0].job_id
                rec.employee_department_id = rec.employee_ids[0].department_id
            else:
                rec.job_id = False
                rec.employee_department_id = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference_code', _('New')) == _('New'):
                vals['reference_code'] = self.env['ir.sequence'].next_by_code('hr.discipline') or _('New')
        return super().create(vals_list)

    def action_confirm(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_('Chỉ có thể xác nhận quyết định ở trạng thái Nháp.'))
            rec.state = 'confirmed'

    def action_cancel(self):
        for rec in self:
            rec.state = 'cancelled'

    def action_reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'

    def action_download_attachment(self):
        """Tải bản scan quyết định"""
        self.ensure_one()
        if not self.scan_attachment_ids:
            raise UserError(_('Không có file đính kèm!'))
        
        attachment = self.scan_attachment_ids[0]
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    @api.constrains('scan_attachment_ids')
    def _check_scan_attachment_limit(self):
        """Giới hạn chỉ 1 file scan"""
        for record in self:
            if len(record.scan_attachment_ids) > 1:
                raise UserError(_('Chỉ được đính kèm tối đa 1 file bản scan quyết định!'))
