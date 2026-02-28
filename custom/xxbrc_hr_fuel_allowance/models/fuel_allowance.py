from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from datetime import date


class FuelAllowanceSheet(models.Model):
    _name = 'fuel.allowance.sheet'
    _description = 'Bảng tính phụ cấp xăng xe'
    _order = 'year desc, month desc'

    name = fields.Char(
        string='Số phiếu',
        required=True,
        copy=False,
        readonly=True,
        default='New'
    )

    month = fields.Selection(
        [('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
         ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
         ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
         ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')],
        string='Tháng',
        required=True,
        default=lambda self: str(date.today().month)
    )

    year = fields.Char(
        string='Năm',
        required=True,
        default=lambda self: str(date.today().year)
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

    state = fields.Selection(
        [('draft', 'Nháp'),
         ('confirmed', 'Xác nhận'),
         ('done', 'Hoàn thành')],
        string='Trạng thái',
        default='draft',
        required=True
    )

    line_ids = fields.One2many(
        'fuel.allowance.line',
        'sheet_id',
        string='Chi tiết nhân viên'
    )

    total_amount = fields.Monetary(
        string='Tổng phụ cấp',
        currency_field='currency_id',
        compute='_compute_total_amount',
        store=True
    )

    total_households_collected = fields.Integer(
        string='Tổng số hộ thu được',
        compute='_compute_totals',
        store=True
    )

    total_households_advance = fields.Integer(
        string='Tổng số hộ thu trước',
        compute='_compute_totals',
        store=True
    )

    note = fields.Text(string='Ghi chú')

    @api.depends('line_ids.total_amount')
    def _compute_total_amount(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('total_amount'))

    @api.depends('line_ids.households_collected', 'line_ids.households_advance')
    def _compute_totals(self):
        for record in self:
            record.total_households_collected = sum(record.line_ids.mapped('households_collected'))
            record.total_households_advance = sum(record.line_ids.mapped('households_advance'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            month = vals.get('month', '1')
            year = vals.get('year', str(date.today().year))
            vals['name'] = f"FUEL/{year}/{month.zfill(2)}/{self.env['ir.sequence'].next_by_code('fuel.allowance.sheet') or '001'}"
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
            ])
            if existing:
                raise ValidationError(
                    f"Đã tồn tại bảng tính cho công ty {record.company_id.name} "
                    f"tháng {record.month}/{record.year}!"
                )


class FuelAllowanceLine(models.Model):
    _name = 'fuel.allowance.line'
    _description = 'Chi tiết phụ cấp xăng xe'
    _order = 'sequence, employee_name'

    sheet_id = fields.Many2one(
        'fuel.allowance.sheet',
        string='Bảng tính',
        required=True,
        ondelete='cascade'
    )

    sequence = fields.Integer(string='STT', default=10)

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        related='sheet_id.company_id',
        store=True,
        readonly=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        related='sheet_id.currency_id',
        store=True,
        readonly=True
    )

    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True,
        help='Chọn nhân viên từ danh sách'
    )

    employee_name = fields.Char(
        string='Họ và tên',
        related='employee_id.name',
        store=True,
        readonly=True
    )

    # === THÊM TRƯỜNG MÃ NHÂN VIÊN ===
    x_manhanvien = fields.Char(
        related='employee_id.x_manhanvien',
        string='Mã nhân viên',
        store=True,
        readonly=True,
        help='Mã nhân viên (custom field từ xxbrc_hr_employee_extend)'
    )
    # =================================

    households_collected = fields.Integer(
        string='Số hộ thu được',
        default=0,
        help='Tổng số hộ thu được trong tháng'
    )

    households_advance = fields.Integer(
        string='Số hộ thu trước',
        default=0,
        help='Số hộ thu trước (đóng trước 6 tháng)'
    )

    collection_rate = fields.Float(
        string='Tỷ lệ % thu',
        digits=(5, 2),
        help='Nhập thủ công tỷ lệ % thu. Trường này dùng để tra cứu đơn giá công nợ.'
    )

    price_advance = fields.Monetary(
        string='Đơn giá thu trước',
        currency_field='currency_id',
        default=0.0,
        help='Đơn giá cho hộ thu trước (6 tháng)'
    )

    price_debt = fields.Monetary(
        string='Đơn giá thu công nợ',
        currency_field='currency_id',
        compute='_compute_price_debt',
        store=True,
        help='Tự động lấy từ bảng giá theo tỷ lệ %'
    )

    total_amount = fields.Monetary(
        string='Số tiền phụ cấp',
        currency_field='currency_id',
        compute='_compute_total_amount',
        store=True,
        help='= (Số hộ thu được * Đơn giá công nợ) + (Số hộ thu trước * Đơn giá thu trước)'
    )

    note = fields.Char(string='Ghi chú')
    
    @api.depends('collection_rate', 'sheet_id.month', 'sheet_id.year')
    def _compute_price_debt(self):
        """Lookup đơn giá từ bảng subscription.price.line THEO BẬC THANG"""
        for record in self:
            # Nếu không có tỷ lệ hoặc tỷ lệ = 0 thì trả về 0
            if not record.sheet_id or not record.collection_rate or record.collection_rate == 0.0:
                record.price_debt = 0.0
                continue

            # Tính ngày trong tháng để tìm bảng giá phù hợp
            month = int(record.sheet_id.month)
            year = int(record.sheet_id.year)
            check_date = date(year, month, 15)  # Giữa tháng

            # Tìm bảng giá header phù hợp
            price_header = self.env['subscription.price.header'].search([
                ('company_id', '=', record.company_id.id),
                ('active', '=', True),
                ('date_from', '<=', check_date),
                ('date_to', '>=', check_date),
            ], limit=1)

            if not price_header:
                record.price_debt = 0.0
                continue

            # Tìm price line phù hợp theo bậc thang
            price_line = self.env['subscription.price.line'].search([
                ('header_id', '=', price_header.id),
                ('percentage', '<=', record.collection_rate), 
            ], 
            order='percentage desc', 
            limit=1)

            if price_line:
                record.price_debt = price_line.xang  # Lấy giá xăng
            else:
                record.price_debt = 0.0

    @api.depends('households_collected', 'households_advance', 'price_debt', 'price_advance')
    def _compute_total_amount(self):
        """Tính tổng phụ cấp"""
        for record in self:
            # Phụ cấp thu trước
            allowance_advance = record.households_advance * record.price_advance
            
            # Phụ cấp công nợ (có IF)
            allowance_debt = 0.0
            
            if record.price_debt > 0:
                households_debt = record.households_collected 
                allowance_debt = households_debt * record.price_debt
            else:
                allowance_debt = 300000
            
            # Tổng
            record.total_amount = allowance_advance + allowance_debt

    @api.constrains('households_collected', 'households_advance')
    def _check_households(self):
        for record in self:
            if record.households_collected < 0:
                raise ValidationError("Số hộ thu được không được âm!")
            if record.households_advance < 0:
                raise ValidationError("Số hộ thu trước không được âm!")
            if record.households_advance > record.households_collected:
                raise ValidationError(
                    f"Số hộ thu trước ({record.households_advance}) "
                    f"không thể lớn hơn số hộ thu được ({record.households_collected})!"
                )