# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date

class InstallationSalarySheet(models.Model):
    _name = 'installation.salary.sheet'
    _description = 'Bảng tính lương Lắp đặt'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'year desc, month desc'

    name = fields.Char(
        string='Số phiếu', required=True, copy=False,
        readonly=True, default='New', tracking=True
    )
    month = fields.Selection(
        [('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
         ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
         ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
         ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')],
        string='Tháng', required=True,
        default=lambda self: str(date.today().month),
        readonly=True, states={'draft': [('readonly', False)]},
        tracking=True
    )
    year = fields.Char(
        string='Năm', required=True,
        default=lambda self: str(date.today().year),
        readonly=True, states={'draft': [('readonly', False)]},
        tracking=True
    )
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        default=lambda self: self.env.company, required=True,
        readonly=True, states={'draft': [('readonly', False)]},
        tracking=True
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='company_id.currency_id', store=True
    )
    state = fields.Selection(
        [('draft', 'Nháp'),
         ('confirmed', 'Xác nhận'),
         ('done', 'Hoàn thành')],
        string='Trạng thái', default='draft', required=True,
        tracking=True
    )
    line_ids = fields.One2many(
        'installation.salary.line', 'sheet_id',
        string='Chi tiết lương',
        readonly=True, states={'draft': [('readonly', False)]}
    )
    total_luong = fields.Monetary(
        string='Tổng mức lương',
        compute='_compute_total_luong',
        store=True
    )

    @api.depends('line_ids.tong_luong')
    def _compute_total_luong(self):
        for record in self:
            record.total_luong = sum(record.line_ids.mapped('tong_luong'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            month = vals.get('month', '1')
            year = vals.get('year', str(date.today().year))
            seq = self.env['ir.sequence'].next_by_code('installation.salary.sheet') or '001'
            vals['name'] = f"LUONG-LD/{year}/{month.zfill(2)}/{seq}"
        return super().create(vals)

    def action_confirm(self):
        self.write({'state': 'confirmed'})
    
    def action_done(self):
        self.write({'state': 'done'})
    
    def action_draft(self):
        self.write({'state': 'draft'})


class InstallationSalaryLine(models.Model):
    _name = 'installation.salary.line'
    _description = 'Chi tiết lương Lắp đặt'
    _order = 'employee_id'

    sheet_id = fields.Many2one(
        'installation.salary.sheet', string='Bảng tính',
        required=True, ondelete='cascade'
    )
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        related='sheet_id.company_id', store=True
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='sheet_id.currency_id', store=True
    )
    
    employee_id = fields.Many2one(
        'hr.employee', string='Họ và tên', required=True
    )
    x_manhanvien = fields.Char(
        related='employee_id.x_manhanvien',
        string="Mã NV", readonly=True, store=True
    )
    
    tong_luong = fields.Monetary(
        string='Tổng mức lương',
        compute='_compute_tong_luong', 
        store=True
    )

    # === TAB 1: TRUYỀN HÌNH CÁP (4 fields) ===
    sl_lap_dat_thc_analog = fields.Integer(string='SL Lắp đặt THC Analog trọn gói')
    sl_diem_phu_analog = fields.Integer(string='SL Lắp đặt điểm phụ THC Analog')
    sl_diem_chinh_kts = fields.Integer(string='SL Lắp đặt điểm chính THC KTS')
    sl_diem_phu_kts = fields.Integer(string='SL Lắp đặt điểm phụ KTS')
    
    dg_lap_dat_thc_analog = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_diem_phu_analog = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_diem_chinh_kts = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_diem_phu_kts = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)

    # === TAB 2: INTERNET (12 fields) ===
    sl_lap_dat_internet = fields.Integer(string='SL Lắp đặt Internet')
    sl_lap_dau_kts = fields.Integer(string='SL Lắp đầu KTS riêng lẻ')
    sl_lap_dat_vod_android = fields.Integer(string='SL Lắp đặt VoD, Android')
    sl_lap_dat_kts_dvbt = fields.Integer(string='SL Lắp đặt đầu KTS DVB T, KTS HD')
    sl_lap_dat_phong_ks = fields.Integer(string='SL Lắp đặt Phòng khách sạn')
    sl_di_doi_trong_db = fields.Integer(string='SL Di dời trong địa bàn')
    sl_di_doi_ngoai_db = fields.Integer(string='SL Di dời từ ngoài địa bàn')
    sl_thao_day_di_doi = fields.Integer(string='SL Tháo dây thu hồi thiết bị di dời')
    sl_di_doi_internet = fields.Integer(string='SL Di dời Internet trong địa bàn')
    sl_di_doi_kts_vod = fields.Integer(string='SL Di dời đầu KTS, VoD')
    sl_cai_dat_noi_mang = fields.Integer(string='SL Cài đặt SCTVonline nội mạng')
    sl_cai_dat_ngoai_mang = fields.Integer(string='SL Cài đặt SCTVonline ngoại mạng')
    
    dg_lap_dat_internet = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_lap_dau_kts = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_lap_dat_vod_android = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_lap_dat_kts_dvbt = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_lap_dat_phong_ks = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_trong_db = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_ngoai_db = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_thao_day_di_doi = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_internet = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_kts_vod = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_cai_dat_noi_mang = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_cai_dat_ngoai_mang = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)

    # === TAB 3: GPON (7 fields) ===
    sl_thi_cong_cap_quang = fields.Integer(string='SL Thi công cáp quang thuê bao')
    sl_he_thong_truyen_hinh = fields.Integer(string='SL Lắp đặt hệ thống truyền hình')
    sl_he_thong_internet = fields.Integer(string='SL Lắp đặt hệ thống Internet')
    sl_di_doi_trong_db_gpon = fields.Integer(string='SL Di dời trong địa bàn (GPON)')
    sl_di_doi_ngoai_db_gpon = fields.Integer(string='SL Di dời từ ngoài địa bàn (GPON)')
    sl_thao_day_di_doi_gpon = fields.Integer(string='SL Tháo dây di dời (GPON)')
    sl_di_doi_internet_gpon = fields.Integer(string='SL Di dời Internet (GPON)')
    
    dg_thi_cong_cap_quang = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_he_thong_truyen_hinh = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_he_thong_internet = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_trong_db_gpon = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_ngoai_db_gpon = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_thao_day_di_doi_gpon = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)
    dg_di_doi_internet_gpon = fields.Monetary(string='ĐG', compute='_compute_don_gia', store=True)

    # === TÍNH TOÁN ĐƠN GIÁ ===
    @api.depends('sheet_id.month', 'sheet_id.year', 'sheet_id.company_id')
    def _compute_don_gia(self):
        price_header = False
        if self:
            first_line = self[0]
            if first_line.sheet_id:
                month = int(first_line.sheet_id.month)
                year = int(first_line.sheet_id.year)
                check_date = date(year, month, 15)

                price_header = self.env['installation.price.header'].search([
                    ('company_id', '=', first_line.company_id.id),
                    ('active', '=', True),
                    ('date_from', '<=', check_date),
                    '|', ('date_to', '>=', check_date), ('date_to', '=', False),
                ], limit=1)

        for record in self:
            if price_header:
                # Tab 1
                record.dg_lap_dat_thc_analog = price_header.field_1_1 or 0.0
                record.dg_diem_phu_analog = price_header.field_1_2 or 0.0
                record.dg_diem_chinh_kts = price_header.field_1_3 or 0.0
                record.dg_diem_phu_kts = price_header.field_1_4 or 0.0
                # Tab 2
                record.dg_lap_dat_internet = price_header.field_2_1 or 0.0
                record.dg_lap_dau_kts = price_header.field_2_2 or 0.0
                record.dg_lap_dat_vod_android = price_header.field_2_3 or 0.0
                record.dg_lap_dat_kts_dvbt = price_header.field_2_4 or 0.0
                record.dg_lap_dat_phong_ks = price_header.field_2_5 or 0.0
                record.dg_di_doi_trong_db = price_header.field_2_6 or 0.0
                record.dg_di_doi_ngoai_db = price_header.field_2_7 or 0.0
                record.dg_thao_day_di_doi = price_header.field_2_8 or 0.0
                record.dg_di_doi_internet = price_header.field_2_9 or 0.0
                record.dg_di_doi_kts_vod = price_header.field_2_10 or 0.0
                record.dg_cai_dat_noi_mang = price_header.field_2_11 or 0.0
                record.dg_cai_dat_ngoai_mang = price_header.field_2_12 or 0.0
                # Tab 3
                record.dg_thi_cong_cap_quang = price_header.field_3_1 or 0.0
                record.dg_he_thong_truyen_hinh = price_header.field_3_2 or 0.0
                record.dg_he_thong_internet = price_header.field_3_3 or 0.0
                record.dg_di_doi_trong_db_gpon = price_header.field_3_4 or 0.0
                record.dg_di_doi_ngoai_db_gpon = price_header.field_3_5 or 0.0
                record.dg_thao_day_di_doi_gpon = price_header.field_3_6 or 0.0
                record.dg_di_doi_internet_gpon = price_header.field_3_7 or 0.0
            else:
                # Set all to 0
                record.dg_lap_dat_thc_analog = 0.0
                record.dg_diem_phu_analog = 0.0
                record.dg_diem_chinh_kts = 0.0
                record.dg_diem_phu_kts = 0.0
                record.dg_lap_dat_internet = 0.0
                record.dg_lap_dau_kts = 0.0
                record.dg_lap_dat_vod_android = 0.0
                record.dg_lap_dat_kts_dvbt = 0.0
                record.dg_lap_dat_phong_ks = 0.0
                record.dg_di_doi_trong_db = 0.0
                record.dg_di_doi_ngoai_db = 0.0
                record.dg_thao_day_di_doi = 0.0
                record.dg_di_doi_internet = 0.0
                record.dg_di_doi_kts_vod = 0.0
                record.dg_cai_dat_noi_mang = 0.0
                record.dg_cai_dat_ngoai_mang = 0.0
                record.dg_thi_cong_cap_quang = 0.0
                record.dg_he_thong_truyen_hinh = 0.0
                record.dg_he_thong_internet = 0.0
                record.dg_di_doi_trong_db_gpon = 0.0
                record.dg_di_doi_ngoai_db_gpon = 0.0
                record.dg_thao_day_di_doi_gpon = 0.0
                record.dg_di_doi_internet_gpon = 0.0
    
    # === TÍNH TỔNG LƯƠNG ===
    @api.depends(
        'sl_lap_dat_thc_analog', 'sl_diem_phu_analog', 'sl_diem_chinh_kts', 'sl_diem_phu_kts',
        'sl_lap_dat_internet', 'sl_lap_dau_kts', 'sl_lap_dat_vod_android', 'sl_lap_dat_kts_dvbt',
        'sl_lap_dat_phong_ks', 'sl_di_doi_trong_db', 'sl_di_doi_ngoai_db', 'sl_thao_day_di_doi',
        'sl_di_doi_internet', 'sl_di_doi_kts_vod', 'sl_cai_dat_noi_mang', 'sl_cai_dat_ngoai_mang',
        'sl_thi_cong_cap_quang', 'sl_he_thong_truyen_hinh', 'sl_he_thong_internet',
        'sl_di_doi_trong_db_gpon', 'sl_di_doi_ngoai_db_gpon', 'sl_thao_day_di_doi_gpon',
        'sl_di_doi_internet_gpon',
        'dg_lap_dat_thc_analog', 'dg_diem_phu_analog', 'dg_diem_chinh_kts', 'dg_diem_phu_kts',
        'dg_lap_dat_internet', 'dg_lap_dau_kts', 'dg_lap_dat_vod_android', 'dg_lap_dat_kts_dvbt',
        'dg_lap_dat_phong_ks', 'dg_di_doi_trong_db', 'dg_di_doi_ngoai_db', 'dg_thao_day_di_doi',
        'dg_di_doi_internet', 'dg_di_doi_kts_vod', 'dg_cai_dat_noi_mang', 'dg_cai_dat_ngoai_mang',
        'dg_thi_cong_cap_quang', 'dg_he_thong_truyen_hinh', 'dg_he_thong_internet',
        'dg_di_doi_trong_db_gpon', 'dg_di_doi_ngoai_db_gpon', 'dg_thao_day_di_doi_gpon',
        'dg_di_doi_internet_gpon'
    )
    def _compute_tong_luong(self):
        for record in self:
            total = 0.0
            # Tab 1
            total += (record.sl_lap_dat_thc_analog or 0) * (record.dg_lap_dat_thc_analog or 0.0)
            total += (record.sl_diem_phu_analog or 0) * (record.dg_diem_phu_analog or 0.0)
            total += (record.sl_diem_chinh_kts or 0) * (record.dg_diem_chinh_kts or 0.0)
            total += (record.sl_diem_phu_kts or 0) * (record.dg_diem_phu_kts or 0.0)
            # Tab 2
            total += (record.sl_lap_dat_internet or 0) * (record.dg_lap_dat_internet or 0.0)
            total += (record.sl_lap_dau_kts or 0) * (record.dg_lap_dau_kts or 0.0)
            total += (record.sl_lap_dat_vod_android or 0) * (record.dg_lap_dat_vod_android or 0.0)
            total += (record.sl_lap_dat_kts_dvbt or 0) * (record.dg_lap_dat_kts_dvbt or 0.0)
            total += (record.sl_lap_dat_phong_ks or 0) * (record.dg_lap_dat_phong_ks or 0.0)
            total += (record.sl_di_doi_trong_db or 0) * (record.dg_di_doi_trong_db or 0.0)
            total += (record.sl_di_doi_ngoai_db or 0) * (record.dg_di_doi_ngoai_db or 0.0)
            total += (record.sl_thao_day_di_doi or 0) * (record.dg_thao_day_di_doi or 0.0)
            total += (record.sl_di_doi_internet or 0) * (record.dg_di_doi_internet or 0.0)
            total += (record.sl_di_doi_kts_vod or 0) * (record.dg_di_doi_kts_vod or 0.0)
            total += (record.sl_cai_dat_noi_mang or 0) * (record.dg_cai_dat_noi_mang or 0.0)
            total += (record.sl_cai_dat_ngoai_mang or 0) * (record.dg_cai_dat_ngoai_mang or 0.0)
            # Tab 3
            total += (record.sl_thi_cong_cap_quang or 0) * (record.dg_thi_cong_cap_quang or 0.0)
            total += (record.sl_he_thong_truyen_hinh or 0) * (record.dg_he_thong_truyen_hinh or 0.0)
            total += (record.sl_he_thong_internet or 0) * (record.dg_he_thong_internet or 0.0)
            total += (record.sl_di_doi_trong_db_gpon or 0) * (record.dg_di_doi_trong_db_gpon or 0.0)
            total += (record.sl_di_doi_ngoai_db_gpon or 0) * (record.dg_di_doi_ngoai_db_gpon or 0.0)
            total += (record.sl_thao_day_di_doi_gpon or 0) * (record.dg_thao_day_di_doi_gpon or 0.0)
            total += (record.sl_di_doi_internet_gpon or 0) * (record.dg_di_doi_internet_gpon or 0.0)
            
            record.tong_luong = round(total)
