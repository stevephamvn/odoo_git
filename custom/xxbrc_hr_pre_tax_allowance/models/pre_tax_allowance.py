# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class PreTaxAllowance(models.Model):
    _name = 'pre.tax.allowance'
    _description = 'Lương thu trước thuê bao'
    _order = 'date_from desc'

    name = fields.Char(
        string='Tên cấu hình',
        required=True,
        help='Tên gợi nhớ cho cấu hình này'
    )

    date_from = fields.Date(
        string='Hiệu lực từ ngày',
        required=True,
        help='Ngày bắt đầu áp dụng'
    )

    date_to = fields.Date(
        string='Hiệu lực đến ngày',
        required=False,
        help='Ngày kết thúc áp dụng'
    )

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        required=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        related='company_id.currency_id',
        store=True,
        readonly=True
    )

    # -------------------------------
    # 🔹 CÁC KHOẢN PHỤ CẤP
    # -------------------------------
    thc = fields.Monetary(
        string='THC',
        default=0.0,
        currency_field='currency_id',
        help='Tiền hỗ trợ công việc'
    )

    internet = fields.Monetary(
        string='Internet',
        default=0.0,
        currency_field='currency_id',
        help='Phụ cấp Internet'
    )

    digital_service = fields.Monetary(
        string='DV GTGT (VTS, VOD, DVB-T2, OTT)',
        default=0.0,
        currency_field='currency_id',
        help='Dịch vụ gia tăng truyền hình - có thu phí'
    )

    total = fields.Monetary(
        string='Tổng cộng',
        compute='_compute_total',
        store=True,
        currency_field='currency_id',
        help='Tổng các khoản lương thu trước thuê bao'
    )

    active = fields.Boolean(
        string='Kích hoạt',
        default=True
    )

    # -------------------------------
    # 🔹 HÀM TÍNH TỔNG
    # -------------------------------
    @api.depends('thc', 'internet', 'digital_service')
    def _compute_total(self):
        for record in self:
            record.total = record.thc + record.internet + record.digital_service

    # --- RÀNG BUỘC DỮ LIỆU ---
    _sql_constraints = [
        ('thc_check',
         'CHECK(thc >= 0)',
         'THC không được âm!'),
        ('internet_check',
         'CHECK(internet >= 0)',
         'Internet không được âm!'),
        ('digital_service_check',
         'CHECK(digital_service >= 0)',
         'DV GTGT không được âm!'),
    ]

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from and record.date_to:
                if record.date_from > record.date_to:
                    raise ValidationError("Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc!")
                
                # Kiểm tra overlap với các records khác
                overlapping = self.search([
                    ('id', '!=', record.id),
                    ('company_id', '=', record.company_id.id),
                    ('active', '=', True),
                    '|',
                    '&', ('date_from', '<=', record.date_from), ('date_to', '>=', record.date_from),
                    '&', ('date_from', '<=', record.date_to), ('date_to', '>=', record.date_to),
                ])
                
                if overlapping:
                    raise ValidationError(
                        f"Khoảng thời gian này bị trùng với cấu hình: {overlapping[0].name} "
                        f"({overlapping[0].date_from} - {overlapping[0].date_to})"
                    )

    @api.constrains('thc', 'internet', 'digital_service')
    def _check_amounts_positive(self):
        for record in self:
            if record.thc < 0:
                raise ValidationError("THC không được âm!")
            if record.internet < 0:
                raise ValidationError("Internet không được âm!")
            if record.digital_service < 0:
                raise ValidationError("DV GTGT không được âm!")