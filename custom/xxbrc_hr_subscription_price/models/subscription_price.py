from odoo import models, fields, api
from odoo.exceptions import ValidationError

class SubscriptionPriceHeader(models.Model):
    _name = 'subscription.price.header'
    _description = 'Đơn giá trợ cấp thuê bao'
    _order = 'date_from desc'

    name = fields.Char(
        string='Tên bảng giá',
        required=True,
        help='Tên gợi nhớ cho bảng giá này'
    )

    date_from = fields.Date(
        string='Hiệu lực từ ngày',
        required=True,
        help='Ngày bắt đầu áp dụng'
    )

    date_to = fields.Date(
        string='Hiệu lực đến ngày',
        required=True,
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

    active = fields.Boolean(
        string='Kích hoạt',
        default=True
    )

    line_ids = fields.One2many(
        'subscription.price.line',
        'header_id',
        string='Chi tiết đơn giá'
    )

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from and record.date_to:
                if record.date_from > record.date_to:
                    raise ValidationError("Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc!")
                
                # Kiểm tra overlap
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
                        f"Khoảng thời gian này bị trùng với bảng giá: {overlapping[0].name} "
                        f"({overlapping[0].date_from} - {overlapping[0].date_to})"
                    )


class SubscriptionPriceLine(models.Model):
    _name = 'subscription.price.line'
    _description = 'Chi tiết đơn giá trợ cấp thuê bao'
    _order = 'percentage'

    header_id = fields.Many2one(
        'subscription.price.header',
        string='Bảng giá',
        required=True,
        ondelete='cascade'
    )

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        related='header_id.company_id',
        store=True,
        readonly=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        related='header_id.currency_id',
        store=True,
        readonly=True
    )

    percentage = fields.Float(
        string='Tỷ lệ % số hộ',
        required=True,
        help='Tỷ lệ phần trăm số hộ'
    )

    thc = fields.Monetary(
        string='THC',
        currency_field='currency_id',
        default=0.0,
        help='Tiền hỗ trợ công việc'
    )

    net = fields.Monetary(
        string='NET',
        currency_field='currency_id',
        default=0.0,
        help='Internet'
    )

    kts = fields.Monetary(
        string='KTS',
        currency_field='currency_id',
        default=0.0,
        help='Kỹ thuật số'
    )

    # === TRƯỜNG MỚI ĐƯỢC THÊM ===
    dvb_t2 = fields.Monetary(
        string='DVB-T2',
        currency_field='currency_id',
        default=0.0,
        help='Trợ cấp DVB-T2'
    )
    # ============================

    xang = fields.Monetary(
        string='Xăng',
        currency_field='currency_id',
        default=0.0,
        help='Trợ cấp xăng'
    )

    _sql_constraints = [
        ('header_percentage_uniq',
         'unique(header_id, percentage)',
         'Tỷ lệ % này đã tồn tại trong bảng giá!'),
        ('percentage_check',
         'CHECK(percentage >= 0 AND percentage <= 200)',
         'Tỷ lệ % phải từ 0 đến 200!'),
    ]

    @api.constrains('percentage')
    def _check_percentage(self):
        for record in self:
            if record.percentage < 0 or record.percentage > 200:
                raise ValidationError("Tỷ lệ % phải từ 0 đến 200!")

    # === CẬP NHẬT HÀM CONSTRAINT ===
    @api.constrains('thc', 'net', 'kts', 'xang', 'dvb_t2')
    def _check_amounts_positive(self):
        for record in self:
            if record.thc < 0:
                raise ValidationError("THC không được âm!")
            if record.net < 0:
                raise ValidationError("NET không được âm!")
            if record.kts < 0:
                raise ValidationError("KTS không được âm!")
            if record.xang < 0:
                raise ValidationError("Xăng không được âm!")
            if record.dvb_t2 < 0:
                raise ValidationError("DVB-T2 không được âm!")
    # ==============================

    def name_get(self):
        result = []
        for record in self:
            name = f"{record.percentage}% - THC: {record.thc:,.0f}"
            result.append((record.id, name))
        return result