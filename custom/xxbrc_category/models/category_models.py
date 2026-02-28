from odoo import models, fields

class CategoryHeader(models.Model):
    _name = 'xxbrc.category.header'
    _description = 'Nhóm danh mục'

    code = fields.Char(string='Mã nhóm', size=50, required=True)
    name = fields.Char(string='Tên nhóm', size=250, required=True)

    effective_date = fields.Date(string='Ngày hiệu lực')
    expire_date = fields.Date(string='Ngày hết hạn')
    detail_ids = fields.One2many('xxbrc.category.detail', 'category_id', string='Chi tiết')


class CategoryDetail(models.Model):
    _name = 'xxbrc.category.detail'
    _description = 'Chi tiết danh mục'

    category_id = fields.Many2one('xxbrc.category.header', string='Category', ondelete='cascade')
    code = fields.Char(string='Mã giá trị', size=50, required=True)
    name = fields.Char(string='Tên giá trị', size=250, required=True)
    value = fields.Float(string='Giá trị', size=10, required=True)
    effective_date = fields.Date(string='Ngày hiệu lực')
    expire_date = fields.Date(string='Ngày hết hạn')
