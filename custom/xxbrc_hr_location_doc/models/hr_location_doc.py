# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrLocationDoc(models.Model):
    """Quản lý vị trí hồ sơ tài liệu nhân sự"""
    _name = 'hr.location.doc'
    _description = 'Vị trí Hồ sơ Tài liệu'
    _order = 'company_id, department_id, employee_id'

    name = fields.Char(
        string='Tên vị trí',
        required=True,
        help='Tên vị trí lưu trữ hồ sơ'
    )
    
    # Link đến danh mục vị trí từ xxbrc_category
    location_category_id = fields.Many2one(
        'xxbrc.category.detail',
        string='Danh mục vị trí',
        domain="[('category_id.code', '=', 'DANH_MUC_VI_TRI')]",
        help='Chọn từ danh mục vị trí đã định nghĩa'
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company,
        help='Công ty sở hữu vị trí hồ sơ'
    )
    
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        help='Phòng ban liên quan'
    )
    
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        help='Nhân viên phụ trách hoặc sở hữu hồ sơ'
    )
    
    document_count = fields.Integer(
        string='Số lượng hồ sơ',
        default=0,
        help='Số lượng hồ sơ tại vị trí này'
    )
    
    description = fields.Text(
        string='Mô tả',
        help='Ghi chú thêm về vị trí lưu trữ'
    )
    
    active = fields.Boolean(
        string='Hoạt động',
        default=True
    )

    @api.onchange('department_id')
    def _onchange_department_id(self):
        """Clear employee nếu thay đổi phòng ban"""
        if self.department_id and self.employee_id:
            if self.employee_id.department_id != self.department_id:
                self.employee_id = False

    def name_get(self):
        result = []
        for record in self:
            name = record.name
            if record.department_id:
                name = f"{record.name} - {record.department_id.name}"
            if record.employee_id:
                name = f"{record.name} - {record.employee_id.name}"
            result.append((record.id, name))
        return result
