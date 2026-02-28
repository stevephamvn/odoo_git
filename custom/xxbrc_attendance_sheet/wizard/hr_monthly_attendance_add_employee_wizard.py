from odoo import api, fields, models, _
from odoo.exceptions import UserError


class HrMonthlyAttendanceGridAddEmployeeWizard(models.TransientModel):
    _name = "hr.monthly.attendance.grid.add.employee.wizard"
    _description = "Add Employee to Monthly Attendance Grid"

    monthly_sheet_id = fields.Many2one(
        "hr.monthly.attendance",
        string="Bảng công tháng",
        readonly=True,
    )

    month = fields.Selection(
        [(str(i), f"Tháng {i}") for i in range(1, 13)],
        string="Tháng",
        required=True,
        readonly=True,
    )
    year = fields.Integer(string="Năm", required=True, readonly=True)

    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        required=True,
        default=lambda self: self.env.company,
        readonly=True,
    )
    department_id = fields.Many2one("hr.department", string="Phòng ban", readonly=True)

    employee_id = fields.Many2one(
        "hr.employee",
        string="Nhân viên",
        required=True,
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        # Ưu tiên lấy context từ monthly_sheet_id (nếu mở từ bảng công tháng)
        sheet_id = res.get("monthly_sheet_id") or self.env.context.get("default_monthly_sheet_id")
        if sheet_id:
            sheet = self.env["hr.monthly.attendance"].browse(sheet_id)
            if sheet.exists():
                res.setdefault("month", sheet.month)
                res.setdefault("year", sheet.year)
                res.setdefault("company_id", sheet.company_id.id)
                res.setdefault("department_id", sheet.department_id.id)

        # Fallback: lấy từ context của Grid
        month = res.get("month") or self.env.context.get("default_month")
        if month:
            res["month"] = str(month)

        year = res.get("year") or self.env.context.get("default_year")
        if year:
            res["year"] = int(year)

        dept = res.get("department_id") or self.env.context.get("default_department_id")
        if dept:
            res["department_id"] = dept

        if not res.get("company_id"):
            res["company_id"] = self.env.company.id

        return res

    @api.onchange("company_id", "department_id", "month", "year")
    def _onchange_employee_domain(self):
        domain = []
        if self.company_id:
            domain.append(("company_id", "=", self.company_id.id))
        if self.department_id:
            domain.append(("department_id", "=", self.department_id.id))

        # Không cho chọn nhân viên đã có trong grid kỳ này
        if self.month and self.year:
            existing_ids = self.env["hr.monthly.attendance.grid"].search([
                ("month", "=", self.month),
                ("year", "=", self.year),
            ]).mapped("employee_id").ids
            if existing_ids:
                domain.append(("id", "not in", existing_ids))

        return {"domain": {"employee_id": domain}}

    def action_add_employee(self):
        self.ensure_one()

        if not self.employee_id:
            raise UserError(_("Vui lòng chọn nhân viên."))
        if not self.month or not self.year:
            raise UserError(_("Thiếu thông tin tháng/năm."))

        Grid = self.env["hr.monthly.attendance.grid"].sudo()

        # Không cho trùng
        existing = Grid.search([
            ("employee_id", "=", self.employee_id.id),
            ("month", "=", self.month),
            ("year", "=", self.year),
        ], limit=1)
        if existing:
            raise UserError(_("Nhân viên đã có trong Grid của tháng này."))

        vals = {
            "employee_id": self.employee_id.id,
            "month": self.month,
            "year": self.year,
        }
        if self.monthly_sheet_id:
            vals["monthly_sheet_id"] = self.monthly_sheet_id.id

        grid = Grid.create(vals)

        # Load dữ liệu từ daily attendance (nếu có)
        grid.action_sync_from_daily()

        # Đồng bộ totals sang monthly line (nếu có sheet)
        if grid.monthly_sheet_id:
            grid._sync_totals_to_monthly_line()

        return {"type": "ir.actions.act_window_close"}


