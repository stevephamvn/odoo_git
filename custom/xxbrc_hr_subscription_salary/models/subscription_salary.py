from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date

class SubscriptionSalarySheet(models.Model):
    _name = 'subscription.salary.sheet'
    _description = 'Bảng tính lương khoán thuê bao'
    _order = 'year desc, month desc'

    name = fields.Char(
        string='Số phiếu', required=True, copy=False,
        readonly=True, default='New'
    )
    month = fields.Selection(
        [('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
         ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
         ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
         ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')],
        string='Tháng', required=True,
        default=lambda self: str(date.today().month),
        readonly=True, states={'draft': [('readonly', False)]}
    )
    year = fields.Char(
        string='Năm', required=True,
        default=lambda self: str(date.today().year),
        readonly=True, states={'draft': [('readonly', False)]}
    )
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        default=lambda self: self.env.company, required=True,
        readonly=True, states={'draft': [('readonly', False)]}
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='company_id.currency_id', store=True
    )
    state = fields.Selection(
        [('draft', 'Nháp'),
         ('confirmed', 'Xác nhận'),
         ('done', 'Hoàn thành')],
        string='Trạng thái', default='draft', required=True
    )
    line_ids = fields.One2many(
        'subscription.salary.line', 'sheet_id',
        string='Chi tiết lương',
        readonly=True, states={'draft': [('readonly', False)]}
    )
    total_luong = fields.Monetary(
        string='Tổng mức lương (Cộng)',
        compute='_compute_total_luong',
        store=True
    )
    note = fields.Text(string='Ghi chú')

    @api.depends('line_ids.tong_luong')
    def _compute_total_luong(self):
        for record in self:
            record.total_luong = sum(record.line_ids.mapped('tong_luong'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            month = vals.get('month', '1')
            year = vals.get('year', str(date.today().year))
            vals['name'] = f"LUONG/{year}/{month.zfill(2)}/{self.env['ir.sequence'].next_by_code('subscription.salary.sheet') or '001'}"
        return super().create(vals)

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_draft(self):
        self.write({'state': 'draft'})

    @api.constrains('month', 'year', 'company_id')
    def _check_unique_period(self):
        for record in self:
            existing = self.search([
                ('id', '!=', record.id),
                ('month', '=', record.month),
                ('year', '=', record.year),
                ('company_id', '=', record.company_id.id),
                ('state', '!=', 'draft'),
            ])
            if existing:
                raise ValidationError(
                    f"Đã tồn tại bảng tính lương cho công ty {record.company_id.name} "
                    f"tháng {record.month}/{record.year}!"
                )


class SubscriptionSalaryLine(models.Model):
    _name = 'subscription.salary.line'
    _description = 'Chi tiết lương khoán thuê bao'
    _order = 'sequence, employee_id'

    sheet_id = fields.Many2one(
        'subscription.salary.sheet', string='Bảng tính',
        required=True, ondelete='cascade'
    )
    sequence = fields.Integer(string='STT', default=10)
    employee_id = fields.Many2one(
        'hr.employee', string='Họ và tên', required=True
    )
    
    x_manhanvien = fields.Char(
        related='employee_id.x_manhanvien',
        string="Mã nhân viên",
        readonly=True,
        store=True 
    )
    
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        related='sheet_id.company_id', store=True
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='sheet_id.currency_id', store=True
    )

    # --- CÁC CỘT IMPORT (NHẬP VÀO) ---
    sl_dv_chinh = fields.Integer(string='S.lượng DV chính (T.H.Cáp)')
    ty_le_so_ho = fields.Float(string='Tỷ lệ % số hộ', digits=(5, 2))
    sl_dv_chinh_inet = fields.Integer(string='S.lượng DV chính (Internet)')
    sl_dv_gtgt = fields.Integer(string='S.lượng DV GTGT')
    
    sl_dv_dvb_t2 = fields.Integer(string='S.lượng DV (DVB-T2)')
    
    luong_thc = fields.Monetary(string='Lương (THC)')
    luong_internet = fields.Monetary(string='Lương (Internet)')
    luong_gtgt = fields.Monetary(string='Lương (DV GTGT)')

    luong_dvb_t2 = fields.Monetary(string='Lương (DVB-T2)')

    # --- CÁC CỘT TÍNH TOÁN (TỰ ĐỘNG) ---
    
    don_gia_dv_chinh = fields.Monetary(
        string='Đơn giá (DV chính)',
        compute='_compute_don_gia', store=True
    )
    don_gia_dv_chinh_inet = fields.Monetary(
        string='Đơn giá (Internet)',
        compute='_compute_don_gia', store=True
    )
    don_gia_dv_gtgt = fields.Monetary(
        string='Đơn giá (DV GTGT)',
        compute='_compute_don_gia', store=True
    )
    
    don_gia_dvb_t2 = fields.Monetary(
        string='Đơn giá (DVB-T2)',
        compute='_compute_don_gia', store=True
    )
    
    tong_luong = fields.Monetary(
        string='Tổng mức lương',
        compute='_compute_tong_luong', store=True
    )
    
    note = fields.Char(string='Ghi chú')

    # --- HÀM COMPUTE ---
    
    # === HÀM 1: CẬP NHẬT _compute_don_gia ===
    @api.depends('ty_le_so_ho', 'sheet_id.month', 'sheet_id.year')
    def _compute_don_gia(self):
        """
        Tra cứu 4 cột Đơn giá từ 'subscription.price.line'
        (SỬA: Đơn giá DVB-T2 = Đơn giá DV GTGT)
        """
        for record in self:
            if not record.sheet_id or not record.ty_le_so_ho or record.ty_le_so_ho == 0.0:
                record.don_gia_dv_chinh = 0.0
                record.don_gia_dv_chinh_inet = 0.0
                record.don_gia_dv_gtgt = 0.0
                record.don_gia_dvb_t2 = 0.0
                continue

            month = int(record.sheet_id.month)
            year = int(record.sheet_id.year)
            check_date = date(year, month, 15) 

            price_header = self.env['subscription.price.header'].search([
                ('company_id', '=', record.company_id.id),
                ('active', '=', True),
                ('date_from', '<=', check_date),
                ('date_to', '>=', check_date), 
            ], limit=1)

            if not price_header:
                record.don_gia_dv_chinh = 0.0
                record.don_gia_dv_chinh_inet = 0.0
                record.don_gia_dv_gtgt = 0.0
                record.don_gia_dvb_t2 = 0.0
                continue

            price_line = self.env['subscription.price.line'].search([
                ('header_id', '=', price_header.id),
                ('percentage', '<=', record.ty_le_so_ho), 
            ], 
            order='percentage desc', 
            limit=1)

            if price_line:
                record.don_gia_dv_chinh = price_line.thc
                record.don_gia_dv_chinh_inet = price_line.net
                record.don_gia_dv_gtgt = price_line.kts
                
                # === SỬA LOGIC THEO YÊU CẦU ===
                # Đơn giá DVB-T2 lấy bằng đơn giá GTGT (trường kts)
                record.don_gia_dvb_t2 = price_line.kts 
                # ==============================
            else:
                record.don_gia_dv_chinh = 0.0
                record.don_gia_dv_chinh_inet = 0.0
                record.don_gia_dv_gtgt = 0.0
                record.don_gia_dvb_t2 = 0.0

    # === HÀM 2: CẬP NHẬT _compute_tong_luong ===
    @api.depends(
        'sl_dv_chinh', 'don_gia_dv_chinh',
        'sl_dv_chinh_inet', 'don_gia_dv_chinh_inet',
        'sl_dv_gtgt', 'don_gia_dv_gtgt',
        'sl_dv_dvb_t2', 'don_gia_dvb_t2', 
        'luong_thc', 'luong_internet', 'luong_gtgt',
        'luong_dvb_t2', 
        'sheet_id.month', 'sheet_id.year'
    )
    def _compute_tong_luong(self):
        """
        Tính Tổng mức lương (SỬA LẦN 2)
        Lương DVB-T2 (input) tính giống Lương GTGT (input)
        """
        for record in self:
            if not record.sheet_id:
                record.tong_luong = 0.0
                continue

            month = int(record.sheet_id.month)
            year = int(record.sheet_id.year)
            check_date = date(year, month, 15)

            allowance_rec = self.env['pre.tax.allowance'].search([
                ('company_id', '=', record.company_id.id),
                ('active', '=', True),
                ('date_from', '<=', check_date),
                '|',
                ('date_to', '>=', check_date),
                ('date_to', '=', False), 
            ], limit=1)
            
            base_thc = 0.0
            base_internet = 0.0
            base_digital = 0.0 # Dùng chung cho GTGT và DVB-T2

            if allowance_rec:
                base_thc = allowance_rec.thc
                base_internet = allowance_rec.internet
                base_digital = allowance_rec.digital_service
                
            part1 = record.sl_dv_chinh * record.don_gia_dv_chinh
            part2 = record.sl_dv_chinh_inet * record.don_gia_dv_chinh_inet
            part3 = record.sl_dv_gtgt * record.don_gia_dv_gtgt
            part4 = record.luong_thc * base_thc
            part5 = record.luong_internet * base_internet
            
            # === THAY ĐỔI LOGIC TÍNH TOÁN ===
            
            # Lương GTGT (input) * hệ số
            part6 = record.luong_gtgt * base_digital
            
            # (Số lượng * Đơn giá) của DVB-T2
            # (don_gia_dvb_t2 giờ đã được tính = don_gia_dv_gtgt)
            part7 = record.sl_dv_dvb_t2 * record.don_gia_dvb_t2
            
            # Lương DVB-T2 (input) * cùng hệ số với GTGT
            part8 = record.luong_dvb_t2 * base_digital
            
            total = part1 + part2 + part3 + part4 + part5 + part6 + part7 + part8
            # =======================================
            
            record.tong_luong = round(total)