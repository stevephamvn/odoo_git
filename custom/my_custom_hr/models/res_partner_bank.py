from odoo import fields, models

class ResPartnerBank(models.Model):
    _inherit = "res.partner.bank"

    # Nếu hệ bạn chưa có field chi nhánh, bạn thêm:
    branch_name = fields.Char(string="Chi nhánh")
