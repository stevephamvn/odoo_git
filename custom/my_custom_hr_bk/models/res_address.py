from odoo import models, fields, api

class ResDistrict(models.Model):
    _name = 'res.district'
    _description = 'Quận/Huyện'
    _order = 'name'

    name = fields.Char(string='Tên Quận/Huyện', required=True)
    country_id = fields.Many2one(
        'res.country',
        string='Quốc gia',
        default=lambda self: self.env.ref('base.vn', raise_if_not_found=False),
    )
    state_id = fields.Many2one(
        'res.country.state',
        string='Tỉnh/Thành phố',
        required=True,
        domain="[('country_id', '=', country_id)]",
    )
    code = fields.Char(string='Mã hành chính')
    active = fields.Boolean(default=True, help="Bỏ tích nếu đơn vị này bị giải thể/sáp nhập")

class ResWard(models.Model):
    _name = 'res.ward'
    _description = 'Phường/Xã'
    _order = 'name'

    name = fields.Char(string='Tên Phường/Xã', required=True)
    code = fields.Char(string='Mã hành chính')
    type_ward = fields.Selection(
        [
            ('phuong', 'Phường'),
            ('xa', 'Xã'),
            ('dac_khu', 'Đặc khu'),
        ],
        string='Loại Phường/Xã',
        default='phuong',
    )

    country_id = fields.Many2one(
        'res.country',
        string='Quốc gia',
        default=lambda self: self.env.ref('base.vn', raise_if_not_found=False),
    )
    # Liên kết trực tiếp với Tỉnh (Để hỗ trợ mô hình 2 cấp hoặc khi bỏ qua Huyện)
    state_id = fields.Many2one(
        'res.country.state',
        string='Tỉnh/Thành phố',
        required=True,
        domain="[('country_id', '=', country_id)]",
    )
    
    # Liên kết với Huyện (Không bắt buộc - required=False)
    district_id = fields.Many2one('res.district', string='Quận/Huyện')


class ResCountryState(models.Model):
    _inherit = 'res.country.state'

    # Thêm cột "Đang sử dụng" kiểu boolean vào DB res_country_state
    is_active = fields.Boolean(
        string='Đang sử dụng',
        default=True,
        help="Bỏ chọn nếu tỉnh/thành này không còn sử dụng, sẽ ẩn khỏi các ô chọn"
    )
