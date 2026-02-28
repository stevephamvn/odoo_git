# -*- coding: utf-8 -*-
import calendar
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class XxbrcMealAllowance(models.Model):
    _name = 'xxbrc.meal.allowance'
    _description = 'Quản lý Tiền ăn giữa ca'
    _inherit = ['mail.thread', 'mail.activity.mixin'] # Thêm chatter/log
    _order = 'year desc, month desc, company_id'

    # --- Trường để hiển thị tên record (ví dụ: T7/2025 - Công ty A) ---
    name = fields.Char(string='Mô tả', compute='_compute_name', store=True, readonly=True)

    # --- Các trường nhập liệu chính ---
    month = fields.Selection([
        ('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
        ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
        ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
        ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')
    ], string='Tháng', required=True, tracking=True)
    
    year = fields.Integer(string='Năm', required=True, default=lambda self: fields.Date.today().year, tracking=True)
    
    company_id = fields.Many2one(
        'res.company', 
        string='Công ty', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )
    
    # --- Các trường dữ liệu theo yêu cầu ---
    # Dựa theo yêu cầu "Ngày công tiêu chuẩn" - Nhập tay
    standard_meal_days = fields.Float(string='Ngày công tiêu chuẩn', tracking=True) 
    
    # Dựa theo hình ảnh và yêu cầu "Ngày công thực tế" (25.0)
    # Tự động tính: Tổng ngày - CN - (T7 × 0.5)
    actual_work_days = fields.Float(
        string='Ngày công thực tế', 
        compute='_compute_actual_work_days',
        store=True,
        tracking=True
    ) 
    
    # Dựa theo hình ảnh và yêu cầu "Ngày cơm" (27.0)
    # Tự động tính: Số ngày trong tháng - Tất cả CN
    meal_days = fields.Float(
        string='Ngày cơm', 
        compute='_compute_meal_days',
        store=True,
        tracking=True
    ) 
    
    # --- Trường tiền tệ ---
    currency_id = fields.Many2one(
        'res.currency', 
        string='Tiền tệ', 
        related='company_id.currency_id', 
        readonly=True
    )
    
    # Dựa theo hình ảnh và yêu cầu "Tiền ăn giữa ca" (730.000)
    meal_allowance_amount = fields.Monetary(
        string='Tiền ăn giữa ca', 
        currency_field='currency_id', 
        tracking=True
    )
    
    notes = fields.Text(string='Ghi chú')

    # --- Ràng buộc SQL ---
    _sql_constraints = [
        ('month_year_company_uniq', 
         'unique(month, year, company_id)', 
         'Đã tồn tại bản ghi cho Tháng/Năm và Công ty này!')
    ]

    # --- Hàm Compute ---
    @api.depends('month', 'year', 'company_id')
    def _compute_name(self):
        for record in self:
            month_str = dict(record._fields['month'].selection).get(record.month, '')
            
            # === DÒNG SỬA LỖI LÀ DÒNG NÀY ===
            company_name = record.company_id.name if record.company_id else ''
            # =================================
            
            record.name = f"Tiền ăn {month_str}/{record.year} - {company_name}"

    @api.depends('month', 'year')
    def _compute_actual_work_days(self):
        """
        Tự động tính ngày công thực tế:
        - Thứ 2 đến Thứ 6: làm cả ngày (1.0)
        - Thứ 7: làm nửa ngày buổi sáng (0.5)
        - Chủ nhật: nghỉ (0)
        Công thức: Tổng ngày - CN - (T7 × 0.5)
        """
        for record in self:
            if record.month and record.year:
                month = int(record.month)
                year = record.year
                
                # Lấy tổng số ngày trong tháng
                total_days = calendar.monthrange(year, month)[1]
                
                # Đếm số ngày Chủ nhật và Thứ 7 trong tháng
                sundays = 0
                saturdays = 0
                for day in range(1, total_days + 1):
                    weekday = calendar.weekday(year, month, day)
                    if weekday == 6:  # Chủ nhật (Sunday = 6)
                        sundays += 1
                    elif weekday == 5:  # Thứ 7 (Saturday = 5)
                        saturdays += 1
                
                # Công thức: Tổng ngày - CN - (T7 × 0.5)
                record.actual_work_days = total_days - sundays - (saturdays * 0.5)
            else:
                record.actual_work_days = 0

    @api.depends('month', 'year')
    def _compute_meal_days(self):
        """
        Tự động tính ngày cơm:
        = Tổng số ngày trong tháng - Tất cả ngày Chủ nhật
        """
        for record in self:
            if record.month and record.year:
                month = int(record.month)
                year = record.year
                
                # Lấy tổng số ngày trong tháng
                total_days = calendar.monthrange(year, month)[1]
                
                # Đếm số ngày Chủ nhật trong tháng
                sundays = 0
                for day in range(1, total_days + 1):
                    weekday = calendar.weekday(year, month, day)
                    if weekday == 6:  # Chủ nhật (Sunday = 6)
                        sundays += 1
                
                # Công thức: Tổng ngày - Tất cả CN
                record.meal_days = total_days - sundays
            else:
                record.meal_days = 0
            
    @api.constrains('year')
    def _check_year(self):
        for record in self:
            if record.year < 2000 or record.year > 2100:
                raise ValidationError("Năm không hợp lệ. Vui lòng nhập năm trong khoảng 2000-2100.")