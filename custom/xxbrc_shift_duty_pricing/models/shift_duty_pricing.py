# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ShiftDutyPricing(models.Model):
    _name = 'shift.duty.pricing'
    _description = 'Shift Duty Pricing'
    _order = 'date_from desc, company_id'
    _rec_name = 'display_name'

    # Basic Information
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company,
        index=True
    )
    date_from = fields.Date(
        string='Ngày hiệu lực từ',
        required=True,
        default=fields.Date.today,
        index=True
    )
    date_to = fields.Date(
        string='Đến ngày',
        required=True,
        index=True
    )
    active = fields.Boolean(
        string='Active',
        default=True
    )
    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name',
        store=True
    )

    # Shift 1: Ca tối 17h->21h (4 giờ/ca)
    shift_evening_4h_fuel = fields.Float(
        string='ĐG Phụ cấp xăng xe',
        digits='Product Price',
        help='Đơn giá phụ cấp xăng xe cho ca tối 17h-21h (4 giờ)'
    )
    shift_evening_4h_duty = fields.Float(
        string='ĐG Trực',
        digits='Product Price',
        help='Đơn giá trực cho ca tối 17h-21h (4 giờ)'
    )

    # Shift 2: Ngày CN (7h/ca) 2 ca
    shift_sunday_fuel = fields.Float(
        string='ĐG Phụ cấp xăng xe',
        digits='Product Price',
        help='Đơn giá phụ cấp xăng xe cho ca ngày Chủ nhật (7h/ca, 2 ca)'
    )
    shift_sunday_duty = fields.Float(
        string='ĐG Trực',
        digits='Product Price',
        help='Đơn giá trực cho ca ngày Chủ nhật (7h/ca, 2 ca)'
    )

    # Shift 3: Ca tối 10.5h (21H-7H30HS)
    shift_night_10_5h_fuel = fields.Float(
        string='ĐG Phụ cấp xăng xe',
        digits='Product Price',
        help='Đơn giá phụ cấp xăng xe cho ca tối 21h-7h30 sáng (10.5 giờ)'
    )
    shift_night_10_5h_duty = fields.Float(
        string='ĐG Trực',
        digits='Product Price',
        help='Đơn giá trực cho ca tối 21h-7h30 sáng (10.5 giờ)'
    )

    # Shift 4: Ca tối 14.5h (17h->7h hôm sau)
    shift_evening_14_5h_fuel = fields.Float(
        string='ĐG Phụ cấp xăng xe',
        digits='Product Price',
        help='Đơn giá phụ cấp xăng xe cho ca tối 17h-7h sáng hôm sau (14.5 giờ)'
    )
    shift_evening_14_5h_duty = fields.Float(
        string='ĐG Trực',
        digits='Product Price',
        help='Đơn giá trực cho ca tối 17h-7h sáng hôm sau (14.5 giờ)'
    )

    # Notes
    note = fields.Text(
        string='Ghi chú'
    )

    @api.depends('company_id', 'date_from', 'date_to')
    def _compute_display_name(self):
        """Compute display name for the record"""
        for record in self:
            if record.company_id and record.date_from and record.date_to:
                record.display_name = f"{record.company_id.name} ({record.date_from} - {record.date_to})"
            else:
                record.display_name = "Đơn giá ca trực mới"

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        """Validate date range"""
        for record in self:
            if record.date_from and record.date_to:
                if record.date_from > record.date_to:
                    raise ValidationError(
                        "Ngày hiệu lực từ phải nhỏ hơn hoặc bằng ngày kết thúc!"
                    )

    @api.constrains('company_id', 'date_from', 'date_to')
    def _check_date_overlap(self):
        """Check for overlapping date ranges for the same company"""
        for record in self:
            if record.company_id and record.date_from and record.date_to:
                domain = [
                    ('company_id', '=', record.company_id.id),
                    ('id', '!=', record.id),
                    '|',
                    '&',
                    ('date_from', '<=', record.date_from),
                    ('date_to', '>=', record.date_from),
                    '&',
                    ('date_from', '<=', record.date_to),
                    ('date_to', '>=', record.date_to),
                ]
                overlapping = self.search(domain, limit=1)
                if overlapping:
                    raise ValidationError(
                        f"Khoảng thời gian bị trùng với bản ghi: {overlapping.display_name}"
                    )
