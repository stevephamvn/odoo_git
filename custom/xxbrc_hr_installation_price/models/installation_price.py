# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class InstallationPriceHeader(models.Model):
    _name = 'installation.price.header'
    _description = 'Đơn giá lắp đặt'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_from desc'

    name = fields.Char(
        string='Tên bảng giá',
        required=True,
        tracking=True,
        help='Tên gợi nhớ cho bảng giá này (vd: Đơn giá 2025)'
    )
    date_from = fields.Date(
        string='Hiệu lực từ ngày',
        required=True,
        tracking=True
    )
    date_to = fields.Date(
        string='Hiệu lực đến ngày',
        required=False,
        tracking=True,
        help='Để trống nếu áp dụng vô thời hạn'
    )
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        required=True,
        tracking=True
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        related='company_id.currency_id',
        store=True
    )
    active = fields.Boolean(
        string='Kích hoạt',
        default=True,
        tracking=True
    )

    # --- 1. KHÁCH HÀNG LẮP ĐẶT TRUYỀN HÌNH CÁP ---
    
    field_1_1 = fields.Monetary(
        string='Lắp đặt THC Analog trọn gói (Điểm chính và các điểm phụ)',
        tracking=True
    )
    field_1_2 = fields.Monetary(
        string='Lắp đặt điểm phụ THC Analog (áp dụng khách hàng cũ chưa vào trọn gói)',
        tracking=True
    )
    field_1_3 = fields.Monetary(
        string='Lắp đặt điểm chính THC KTS (địa bàn các tỉnh/thành chỉ có KTS – không có Analog)',
        tracking=True
    )
    field_1_4 = fields.Monetary(
        string='Lắp đặt điểm phụ KTS (địa bàn các tỉnh/thành chỉ có KTS - không có Analog)',
        tracking=True
    )

    # --- 2. KHÁCH HÀNG LẮP ĐẶT INTERNET VÀ CÁC DỊCH VỤ GIA TĂNG ---
    
    field_2_1 = fields.Monetary(
        string='Lắp đặt khách hàng Internet',
        tracking=True
    )
    field_2_2 = fields.Monetary(
        string='Lắp đầu KTS khách hàng riêng lẻ',
        tracking=True
    )
    field_2_3 = fields.Monetary(
        string='Lắp đặt dịch vụ VoD, Android',
        tracking=True
    )
    field_2_4 = fields.Monetary(
        string='Lắp đặt đầu KTS DVB T, KTS HD hoặc dò tín hiệu DVB T (Tivi nhà KH có DVB T) và phát sinh thuê bao',
        tracking=True
    )
    field_2_5 = fields.Monetary(
        string='Lắp đặt Phòng khách sạn (do SCTV đầu tư khai thác)',
        tracking=True
    )
    field_2_6 = fields.Monetary(
        string='Di dời trong địa bàn (trọn gói cho 1 hộ gia đình – bao gồm các dịch vụ SCTV KH đang sử dụng)',
        tracking=True
    )
    field_2_7 = fields.Monetary(
        string='Di dời từ ngoài địa bàn (trọn gói cho 1 hộ gia đình bao gồm các dịch vụ SCTV KH đang sử dụng) từ địa bàn khác đến',
        tracking=True
    )
    field_2_8 = fields.Monetary(
        string='Tháo dây, thu hồi thiết bị di dời chuyến đi địa bàn khác (trọn gói cho 1 hộ gia đình – bao gồm các dịch vụ SCTV KH đang sử dụng)',
        tracking=True
    )
    field_2_9 = fields.Monetary(
        string='Di dời Internet trong địa bàn (tháo lắp)',
        tracking=True
    )
    field_2_10 = fields.Monetary(
        string='Di dời đầu KTS, VoD trong địa bàn (tháo lắp)',
        tracking=True
    )
    field_2_11 = fields.Monetary(
        string='Cài đặt SCTVonline mua gói tính phí nội mạng',
        tracking=True
    )
    field_2_12 = fields.Monetary(
        string='Cài đặt SCTVonline mua gói tính phí ngoại mạng',
        tracking=True
    )

    # --- 3. KHÁCH HÀNG LẮP ĐẶT INTERNET & TRUYỀN HÌNH HẠ TẦNG GPON ---
    
    field_3_1 = fields.Monetary(
        string='Thi công cáp quang thuê bao kết nối tín hiệu quang từ ODF vào đến thiết bị Mini optical receiver/ONT/ONU',
        tracking=True
    )
    field_3_2 = fields.Monetary(
        string='Lắp đặt hệ thống cung cấp dịch vụ truyền hình trọn gói hộ gia đình (từ Mini optical receiver đến các Tivi)',
        tracking=True
    )
    field_3_3 = fields.Monetary(
        string='Lắp đặt hệ thống cung cấp dịchVụ Internet (từ ONT/ONU đến các wifi/thiết bị sử dụng internet của KH)',
        tracking=True
    )
    field_3_4 = fields.Monetary(
        string='Di dời trong địa bàn (tháo, thu hồi thiết bị+lắp trọn gói cho 1 hộ gia đình - bao gồm các dịch vụ SCTV KH đang sử dụng)',
        tracking=True
    )
    field_3_5 = fields.Monetary(
        string='Di dời từ ngoài địa bàn (trọn gói cho 1 hộ gia đình – bao gồm các dịch vụ SCTV KH đang sử dụng) từ địa bàn khác đến',
        tracking=True
    )
    field_3_6 = fields.Monetary(
        string='Tháo dây, thu hồi thiết bị di dời chuyển đi địa bàn khác (trọn gói cho 1 hộ gia đình – bao gồm các dịch vụ SCTV KH đang sử dụng)',
        tracking=True
    )
    field_3_7 = fields.Monetary(
        string='Di dời Internet trong địa bàn (tháo lắp)',
        tracking=True
    )

    # Ràng buộc ngày hiệu lực
    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            # Kiểm tra date_from <= date_to
            if record.date_from and record.date_to:
                if record.date_from > record.date_to:
                    raise ValidationError("Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc!")
            
            # Kiểm tra overlap với các bảng giá active khác
            domain = [
                ('id', '!=', record.id),
                ('company_id', '=', record.company_id.id),
                ('active', '=', True),
            ]
            
            # Xử lý các trường hợp overlap
            if record.date_to:
                # Bảng giá có date_to
                domain += [
                    '|',
                    '&', ('date_from', '<=', record.date_from), 
                         '|', ('date_to', '>=', record.date_from), ('date_to', '=', False),
                    '&', ('date_from', '<=', record.date_to), 
                         '|', ('date_to', '>=', record.date_to), ('date_to', '=', False),
                ]
            else:
                # Bảng giá không có date_to (vô thời hạn)
                domain += [
                    '|',
                    ('date_to', '=', False),
                    ('date_to', '>=', record.date_from),
                ]
            
            overlapping = self.search(domain, limit=1)
            
            if overlapping:
                date_to_str = overlapping.date_to or 'Không giới hạn'
                raise ValidationError(
                    f"Khoảng thời gian này bị trùng với bảng giá: {overlapping.name}\n"
                    f"Hiệu lực: {overlapping.date_from} → {date_to_str}"
                )
