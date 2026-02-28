from odoo import fields, models


class HrContract(models.Model):
    _inherit = "hr.contract"

    contract_type_id2 = fields.Many2one(
        comodel_name="xxbrc.category.detail",
        string="Loại hợp đồng",
        domain="[('category_id.code', '=', 'LOAI_HOP_DONG')]",
        tracking=True,
    )
