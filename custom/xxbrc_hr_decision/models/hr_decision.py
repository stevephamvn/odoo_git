# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrDecision(models.Model):
    _name = "hr.decision"
    _description = "Quyết định nhân sự"
    _order = "date_sign desc, id desc"

    sequence = fields.Integer(string="STT", default=10, help="Số thứ tự")
    
    name = fields.Char(
        string="Mã phiếu",
        default="/",
        copy=False,
        readonly=True,
        help="Mã phiếu theo quy tắc QD/yyyy/00001"
    )
    decision_number = fields.Char(string="Số quyết định", required=True)
    summary = fields.Text(string="Trích yếu")
    type_id = fields.Many2one(
        "hr.decision.type",
        string="Loại quyết định",
        required=True
    )
    type_code = fields.Char(
        string="Mã loại QĐ",
        related="type_id.code",
        store=True
    )
    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        default=lambda self: self.env.company,
        required=True
    )
    
    company_currency_id = fields.Many2one(
        "res.currency",
        string="Đơn vị tiền tệ",
        related="company_id.currency_id",
        readonly=True,
        store=True
    )

    # Chức danh bổ nhiệm (cho QD_BO_NHIEM)
    # Note: Model hr.job có _order='sequence' nên dropdown tự động sắp xếp theo thứ tự sequence
    job_id = fields.Many2one(
        "hr.job",
        string="Chức danh",
        help="Chức danh (áp dụng cho QĐ bổ nhiệm, kiêm nhiệm, điều động)"
    )
    
    # Thông tin lương & bậc (cho QD_NANG_LUONG, QD_BO_NHIEM, QD_KIEM_NHIEM)
    salary_grade = fields.Char(
        string="Bậc",
        help="Bậc lương (áp dụng cho QĐ nâng lương, bổ nhiệm, điều động)"
    )
    
    salary_level = fields.Float(
        string="Mức lương hưởng",
        help="Mức lương hưởng (áp dụng cho QĐ nâng lương, bổ nhiệm, điều động)",
        digits=(16, 0)  # Không có số thập phân
    )
    
    concurrent_salary = fields.Float(
        string="Mức lương kiêm nhiệm",
        help="Mức lương kiêm nhiệm (chỉ áp dụng cho QĐ kiêm nhiệm)",
        digits=(16, 0)  # Không có số thập phân
    )

    # Phạm vi áp dụng - Chỉ cho phép cá nhân
    scope = fields.Selection(
        [
            ("individual", "Cá nhân"),
            ("collective", "Tập thể"),
            ("both", "Cả cá nhân và tập thể"),
        ],
        string="Phạm vi áp dụng",
        default="individual",
        required=True,
        readonly=True  # Không cho phép thay đổi, mặc định là individual
    )

    # Cá nhân (nhiều người) - BẮT BUỘC
    employee_ids = fields.Many2many(
        "hr.employee",
        "hr_decision_employee_rel",
        "decision_id",
        "employee_id",
        string="Cá nhân áp dụng",
        required=True  # Bắt buộc phải chọn ít nhất 1 nhân viên
    )

    # Tập thể (nhiều phòng ban)
    department_ids = fields.Many2many(
        "hr.department",
        "hr_decision_department_rel",
        "decision_id",
        "department_id",
        string="Tập thể áp dụng"
    )

    # Ngày ký
    date_sign = fields.Date(string="Ngày ký", required=True, default=fields.Date.today)
    date_effective = fields.Date(string="Ngày có hiệu lực")
    date_expiry = fields.Date(string="Ngày hết hiệu lực")



    # File đính kèm - Đổi lại Many2many để upload được
    scan_attachment_ids = fields.Many2many(
        "ir.attachment",
        "hr_decision_scan_attachment_rel",
        "decision_id",
        "attachment_id",
        string="Bản scan quyết định đã ký"
    )
    
    appendix_attachment_ids = fields.Many2many(
        "ir.attachment",
        "hr_decision_appendix_attachment_rel",
        "decision_id",
        "attachment_id",
        string="Tài liệu đính kèm"
    )

    # Trạng thái
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("confirmed", "Đã xác nhận"),
            ("cancelled", "Đã hủy"),
        ],
        string="Trạng thái",
        default="draft"
    )

    @api.constrains('scan_attachment_ids')
    def _check_scan_attachment_limit(self):
        """Chỉ cho phép tối đa 1 file scan quyết định"""
        for record in self:
            if len(record.scan_attachment_ids) > 1:
                raise ValidationError("Chỉ được phép đính kèm 1 file scan quyết định duy nhất!")

    def action_download_attachment(self):
        """Tải file đính kèm"""
        self.ensure_one()
        if not self.scan_attachment_ids:
            raise ValidationError("Không có file đính kèm để tải!")
        
        attachment = self.scan_attachment_ids[0]  # Lấy file đầu tiên (chỉ có 1)
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("hr.decision") or "/"
        return super().create(vals_list)

    def action_confirm(self):
        self.write({"state": "confirmed"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_set_draft(self):
        self.write({"state": "draft"})
