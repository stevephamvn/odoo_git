from odoo import models, fields, api

class ImportFuelAllowanceErrorWizard(models.TransientModel):
    _name = 'import.fuel.allowance.error.wizard'
    _description = 'Báo cáo lỗi Import Phụ cấp xăng xe'

    title = fields.Char(string='Tiêu đề', readonly=True)
    
    total_rows = fields.Integer(string='Tổng số dòng', readonly=True)
    success_count = fields.Integer(string='Số dòng thành công', readonly=True)
    error_count = fields.Integer(string='Số dòng lỗi', readonly=True)
    
    error_details = fields.Html(string='Chi tiết lỗi', readonly=True)
    
    has_success = fields.Boolean(string='Có dòng thành công', compute='_compute_has_success')
    
    @api.depends('success_count')
    def _compute_has_success(self):
        for record in self:
            record.has_success = record.success_count > 0