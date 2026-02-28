from odoo import fields, models


class HrDepartment(models.Model):
    _inherit = "hr.department"

    overtime_calc_type = fields.Selection(
        [
            ("he_so_gio", "Hệ số (theo Ca trực)"),
            ("he_so_m", "Hệ số (theo Ngoài giờ)"),
            ("he_so_phim", "Theo bộ phim"),
            ("he_so_thethao", "Phòng thể thao"),
        ],
        string="Cách tính lương ngoài giờ",
        default="he_so_gio",
        required=True,
    )


