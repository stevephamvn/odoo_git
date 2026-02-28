# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date

class MaintenanceFundSheet(models.Model):
    _name = 'maintenance.fund.sheet'
    _description = 'Quỹ lương tháng Bảo trì'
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
        readonly=True, states={'draft': [('readonly',False)]}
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
    
    department_id = fields.Many2one(
        'hr.department', string='Phòng ban',
        # Domain này tự động lọc phòng ban theo công ty đã chọn
        domain="[('company_id', '=', company_id)]", 
        readonly=True, states={'draft': [('readonly', False)]}
    )
    
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='company_id.currency_id', store=True
    )
    state = fields.Selection(
        [('draft', 'Nháp'),
         ('confirmed', 'Xác nhận'), # <-- ĐÃ SỬA
         ('done', 'Hoàn thành')],
        string='Trạng thái', default='draft', required=True, copy=False
    )
    line_ids = fields.One2many(
        'maintenance.fund.line', 'sheet_id',
        string='Chi tiết quỹ lương',
        readonly=True, states={'draft': [('readonly', False)]}
    )
    
    total_monthly_salary_fund = fields.Monetary(
        string='Tổng lương khoán tháng (Quỹ)',
        compute='_compute_total_monthly_salary_fund',
        store=True
    )
    
    note = fields.Text(string='Ghi chú')

    @api.depends('line_ids.total_salary')
    def _compute_total_monthly_salary_fund(self):
        for record in self:
            record.total_monthly_salary_fund = sum(record.line_ids.mapped('total_salary'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            month = vals.get('month', '1')
            year = vals.get('year', str(date.today().year))
            vals['name'] = f"QUYLUONG-BT/{year}/{month.zfill(2)}/{self.env['ir.sequence'].next_by_code('maintenance.fund.sheet') or '001'}"
        return super().create(vals)

    def action_confirm(self):
        self.write({'state': 'confirmed'})
    def action_done(self):
        self.write({'state': 'done'})
    def action_draft(self):
        self.write({'state': 'draft'})

    # --- BẮT ĐẦU SỬA ĐỔI RÀNG BUỘC ---
    @api.constrains('month', 'year', 'company_id', 'department_id', 'state') # Thêm department_id
    def _check_unique_final_period(self):
        for record in self:
            # Chỉ kiểm tra khi trạng thái là 'Xác nhận'
            if record.state == 'confirmed':
                existing = self.search([
                    ('id', '!=', record.id),
                    ('month', '=', record.month),
                    ('year', '=', record.year),
                    ('company_id', '=', record.company_id.id),
                    ('department_id', '=', record.department_id.id), # Thêm điều kiện phòng ban
                    ('state', '=', 'confirmed'), # Chỉ tìm trạng thái 'Xác nhận'
                ])
                if existing:
                    # Cập nhật lại thông báo lỗi
                    raise ValidationError(
                        f"Đã tồn tại bảng quỹ lương (Trạng thái Xác nhận) cho công ty {record.company_id.name} "
                        f"và phòng ban {record.department_id.name} "
                        f"tháng {record.month}/{record.year}!"
                    )
    # --- KẾT THÚC SỬA ĐỔI RÀNG BUỘC ---


class MaintenanceFundLine(models.Model):
    _name = 'maintenance.fund.line'
    _description = 'Chi tiết quỹ lương Bảo trì'
    _order = 'sequence'

    sheet_id = fields.Many2one(
        'maintenance.fund.sheet', string='Bảng tính',
        required=True, ondelete='cascade'
    )
    sequence = fields.Integer(string='STT', default=10)
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        related='sheet_id.company_id', store=True
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='sheet_id.currency_id', store=True
    )

    service_name = fields.Char(string='Dịch vụ')
    fixed_price = fields.Monetary(string='Đơn giá khoán')
    qty_q1 = fields.Integer(string='Số lượng DV Q1')
    qty_cc_ks = fields.Integer(string='Số lượng DV CC-KS')

    total_qty = fields.Integer(
        string='Tổng số lượng dịch vụ',
        compute='_compute_totals',
        store=True,
        help="= Q1 + CC-KS"
    )
    total_salary = fields.Monetary(
        string='Tổng lương khoán hàng tháng',
        compute='_compute_totals',
        store=True,
        help="= Tổng số lượng dịch vụ * Đơn giá khoán"
    )

    @api.depends('qty_q1', 'qty_cc_ks', 'fixed_price')
    def _compute_totals(self):
        for record in self:
            record.total_qty = record.qty_q1 + record.qty_cc_ks
            record.total_salary = record.total_qty * record.fixed_price