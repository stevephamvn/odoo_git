from odoo import models, fields, api
from odoo.exceptions import ValidationError

class HrCoefficient(models.Model):
    _name = 'hr.coefficient'
    _description = 'Hệ số CV và KSP theo Công ty' # Đổi mô tả
    
    name = fields.Char(string="Mô tả", compute='_compute_name', store=True)
    
    company_id = fields.Many2one(
        'res.company', 
        string="Công ty", 
        required=True, 
        default=lambda self: self.env.company
    )
    
    # Đã XÓA trường job_id
    
    he_so_cv = fields.Float(string="Hệ số CV")
    
    he_so_ksp = fields.Float(string="Hệ số KSP") 

    _sql_constraints = [
        # Đảm bảo mỗi Công ty chỉ có 1 bản ghi
        ('uniq_company',
         'UNIQUE(company_id)',
         'Đã tồn tại hệ số cho công ty này!')
    ]

    @api.depends('company_id') # Bỏ job_id
    def _compute_name(self):
        """Tạo tên hiển thị động"""
        for record in self:
            if record.company_id:
                # Cập nhật lại tên hiển thị
                record.name = f"Hệ số cho {record.company_id.name}"
            else:
                record.name = "Bản nháp"

    @api.constrains('he_so_cv', 'he_so_ksp')
    def _check_non_negative(self):
        """Đảm bảo các hệ số không âm"""
        for record in self:
            if record.he_so_cv < 0:
                raise ValidationError("Hệ số CV không được âm!")
            if record.he_so_ksp < 0:
                raise ValidationError("Hệ số KSP không được âm!")