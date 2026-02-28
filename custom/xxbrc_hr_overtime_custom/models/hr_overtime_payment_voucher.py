from odoo import models, fields, api, _


class HrOvertimePaymentVoucher(models.Model):
    _name = "hr.overtime.payment.voucher"
    _description = "Phiếu chứng từ thanh toán ngoài giờ, trực cho phòng ban"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(string="Số chứng từ", default="New", readonly=True, required=True)
    company_id = fields.Many2one("res.company", string="Công ty", required=True, default=lambda self: self.env.company)
    department_id = fields.Many2one("hr.department", string="Phòng/Ban", required=True)
    
    payroll_period = fields.Selection(
        [
            ("01", "Tháng 1"),
            ("02", "Tháng 2"),
            ("03", "Tháng 3"),
            ("04", "Tháng 4"),
            ("05", "Tháng 5"),
            ("06", "Tháng 6"),
            ("07", "Tháng 7"),
            ("08", "Tháng 8"),
            ("09", "Tháng 9"),
            ("10", "Tháng 10"),
            ("11", "Tháng 11"),
            ("12", "Tháng 12"),
        ],
        string="Tháng",
        required=True,
    )
    payroll_year = fields.Char(string="Năm", required=True, default=lambda self: str(fields.Date.context_today(self).year))
    
    total_amount = fields.Float(string="Tổng tiền", compute="_compute_total_amount", store=True)
    
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("confirmed", "Xác nhận"),
            ("posted", "Đã vào lương"),
        ],
        string="Trạng thái",
        default="draft",
        tracking=True,
    )
    
    batch_id = fields.Many2one("hr.overtime.department.batch", string="Bảng ngoài giờ liên quan", readonly=True)
    
    @api.depends("batch_id.total_amount")
    def _compute_total_amount(self):
        for rec in self:
            if rec.batch_id:
                rec.total_amount = rec.batch_id.total_amount
            else:
                rec.total_amount = 0.0
    
    @api.model
    def create(self, vals):
        if not vals.get("name") or vals.get("name") == "New":
            seq = self.env["ir.sequence"].next_by_code("hr.overtime.payment.voucher")
            if seq:
                vals["name"] = seq
            else:
                vals["name"] = f"VOUCHER/{fields.Date.context_today(self).year}"
        return super().create(vals)
    
    def action_confirm(self):
        self.write({"state": "confirmed"})
    
    def action_post(self):
        self.write({"state": "posted"})

