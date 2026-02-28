from odoo import models, fields, api
from odoo.exceptions import ValidationError
import re  # Thêm import thư viện 're'

class CompanyProductivityRate(models.Model):
    _name = 'company.productivity.rate'
    _description = 'Tỷ lệ năng suất hàng tháng của công ty'
    
    name = fields.Char(string="Mô tả", compute='_compute_name', store=True)
    
    company_id = fields.Many2one(
        'res.company', 
        string="Công ty", 
        required=True, 
        default=lambda self: self.env.company
    )
    
    month = fields.Selection([
        ('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
        ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
        ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
        ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')
    ], string="Tháng", required=True)
    
    # THAY ĐỔI 1: Chuyển từ Integer sang Char
    year = fields.Char(
        string="Năm",
        size=4,  # Giới hạn 4 ký tự
        required=True, 
        default=lambda self: str(fields.Date.today().year) # Default là string
    )
    
    productivity_rate = fields.Float(
        string="Tỷ lệ năng suất (%)",
        help="Nhập tỷ lệ năng suất, ví dụ: 95.5 cho 95.5%"
    )

    _sql_constraints = [
        ('uniq_company_month_year',
         'UNIQUE(company_id, month, year)',
         'Đã tồn tại tỷ lệ cho công ty này vào tháng/năm này!')
    ]

    @api.depends('company_id', 'month', 'year')
    def _compute_name(self):
        """Tạo tên hiển thị động"""
        for record in self:
            if record.company_id and record.month and record.year:
                record.name = f"Tỷ lệ {record.company_id.name} - {record.month}/{record.year}"
            else:
                record.name = "Bản nháp"
                
    @api.constrains('productivity_rate')
    def _check_rate(self):
        """Đảm bảo tỷ lệ không âm"""
        for record in self:
            if record.productivity_rate < 0:
                raise ValidationError("Tỷ lệ năng suất không được âm!")

    # THAY ĐỔI 2: Thêm ràng buộc cho trường 'year'
    @api.constrains('year')
    def _check_year(self):
        """Đảm bảo năm là 4 chữ số"""
        for record in self:
            if record.year and not re.match(r'^\d{4}$', record.year):
                raise ValidationError("Năm phải là 4 chữ số (ví dụ: 2025)!")