# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrDashboardCard(models.Model):
    """Model để cấu hình các card trên HR Dashboard"""
    _name = 'hr.dashboard.card'
    _description = 'HR Dashboard Card Configuration'
    _order = 'section, sequence'

    name = fields.Char(string='Tên card', required=True)
    subtitle = fields.Char(string='Mô tả ngắn')
    icon = fields.Char(string='Icon (FontAwesome)', default='fa-link', 
                       help='Ví dụ: fa-users, fa-file-text-o, fa-calendar')
    color = fields.Selection([
        ('indigo', 'Indigo (Tím xanh)'),
        ('teal', 'Teal (Xanh lục)'),
        ('amber', 'Amber (Cam vàng)'),
        ('violet', 'Violet (Tím)'),
        ('rose', 'Rose (Hồng)'),
        ('blue', 'Blue (Xanh dương)'),
        ('emerald', 'Emerald (Xanh ngọc)'),
        ('slate', 'Slate (Xám)'),
        ('red', 'Red (Đỏ)'),
        ('cyan', 'Cyan (Xanh cyan)'),
        ('purple', 'Purple (Tím đậm)'),
        ('orange', 'Orange (Cam)'),
        ('lime', 'Lime (Xanh lá)'),
        ('green', 'Green (Xanh lục đậm)'),
        ('gray', 'Gray (Xám nhạt)'),
        ('pink', 'Pink (Hồng đậm)'),
        ('sky', 'Sky (Xanh trời)'),
        ('yellow', 'Yellow (Vàng)'),
    ], string='Màu sắc', default='blue')
    
    url = fields.Char(string='URL / Link', required=True,
                      help='URL để navigate khi click, ví dụ: /odoo/employees')
    
    section = fields.Selection([
        ('hr', 'Nhân sự'),
        ('payroll', 'Tiền lương'),
        ('tools', 'Công cụ'),
    ], string='Phân mục', default='hr', required=True)
    
    sequence = fields.Integer(string='Thứ tự', default=10)
    active = fields.Boolean(string='Hoạt động', default=True)
    
    tags = fields.Char(string='Tags (tìm kiếm)', 
                       help='Các từ khóa phân cách bởi dấu phẩy, ví dụ: employee, hr, nhân sự')

    @api.model
    def get_dashboard_cards(self):
        """API để lấy danh sách cards cho dashboard"""
        cards = self.search([('active', '=', True)])
        result = []
        for card in cards:
            result.append({
                'key': f'card_{card.id}',
                'title': card.name,
                'subtitle': card.subtitle or '',
                'icon': card.icon or 'fa-link',
                'color': card.color or 'blue',
                'url': card.url,
                'section': card.section,
                'tags': [t.strip() for t in (card.tags or '').split(',') if t.strip()],
            })
        return result
