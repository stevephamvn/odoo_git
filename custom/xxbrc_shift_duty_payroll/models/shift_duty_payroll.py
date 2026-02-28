# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ShiftDutyPayroll(models.Model):
    _name = 'shift.duty.payroll'
    _description = 'Shift Duty Payroll'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'payroll_period desc, company_id'
    _rec_name = 'name'

    # Header Information
    name = fields.Char(
        string='Tên bảng lương',
        required=True,
        copy=False,
        readonly=True,
        index=True,
        default='New',
        tracking=True
    )
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True
    )
    payroll_period = fields.Date(
        string='Kỳ lương',
        required=True,
        default=fields.Date.today,
        index=True,
        help='Tháng/năm của kỳ lương',
        tracking=True
    )
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('done', 'Hoàn thành'),
    ], string='Trạng thái', default='draft', required=True, tracking=True)
    
    # Line Items
    line_ids = fields.One2many(
        'shift.duty.payroll.line',
        'payroll_id',
        string='Chi tiết nhân viên',
        copy=True
    )
    
    # Summary Fields
    total_shift_amount = fields.Float(
        string='Tổng lương trực ca',
        compute='_compute_totals',
        store=True,
        digits='Product Price'
    )
    total_fuel_amount = fields.Float(
        string='Tổng phụ cấp xăng xe',
        compute='_compute_totals',
        store=True,
        digits='Product Price'
    )
    total_amount = fields.Float(
        string='Tổng cộng',
        compute='_compute_totals',
        store=True,
        digits='Product Price'
    )
    total_employees = fields.Integer(
        string='Số nhân viên',
        compute='_compute_totals',
        store=True
    )
    
    # Notes
    note = fields.Text(string='Ghi chú')

    @api.model
    def create(self, vals):
        """Generate sequence for name"""
        if vals.get('name', 'New') == 'New':
            payroll_period = vals.get('payroll_period', fields.Date.today())
            if isinstance(payroll_period, str):
                period_obj = fields.Date.from_string(payroll_period)
            else:
                period_obj = payroll_period
            
            period_str = period_obj.strftime('%m/%Y')
            vals['name'] = f"PC-{period_str}-{self.env['ir.sequence'].next_by_code('shift.duty.payroll') or '001'}"
        
        return super(ShiftDutyPayroll, self).create(vals)

    @api.depends('line_ids.total_shift_amount', 'line_ids.total_fuel_amount', 'line_ids.total_amount')
    def _compute_totals(self):
        """Calculate total amounts"""
        for record in self:
            record.total_shift_amount = sum(record.line_ids.mapped('total_shift_amount'))
            record.total_fuel_amount = sum(record.line_ids.mapped('total_fuel_amount'))
            record.total_amount = sum(record.line_ids.mapped('total_amount'))
            record.total_employees = len(record.line_ids)

    @api.constrains('company_id', 'payroll_period')
    def _check_unique_period(self):
        """Check for unique payroll period per company"""
        for record in self:
            if record.company_id and record.payroll_period:
                domain = [
                    ('company_id', '=', record.company_id.id),
                    ('payroll_period', '=', record.payroll_period),
                    ('id', '!=', record.id),
                ]
                existing = self.search(domain, limit=1)
                if existing:
                    raise ValidationError(
                        f"Đã tồn tại bảng lương cho kỳ {record.payroll_period.strftime('%m/%Y')} "
                        f"của công ty {record.company_id.name}!"
                    )

    def action_confirm(self):
        """Confirm payroll"""
        self.write({'state': 'confirmed'})
        self.message_post(body="Bảng lương đã được xác nhận")

    def action_done(self):
        """Mark as done"""
        self.write({'state': 'done'})
        self.message_post(body="Bảng lương đã hoàn thành")

    def action_draft(self):
        """Reset to draft"""
        self.write({'state': 'draft'})
        self.message_post(body="Bảng lương đã chuyển về nháp")