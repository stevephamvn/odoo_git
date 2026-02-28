import calendar
from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class HrOvertimeType(models.Model):
    _name = "hr.overtime.type"
    _description = "Overtime Type"

    name = fields.Char(string="Tên loại OT", required=True)
    code = fields.Char(string="Mã")
    rate = fields.Float(string="Hệ số", required=True, default=1.5)
    active = fields.Boolean(default=True)


class HrOvertime(models.Model):
    _name = "hr.overtime"
    _description = "Overtime Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(default="New", readonly=True)
    employee_id = fields.Many2one("hr.employee", required=True)
    department_id = fields.Many2one(
        related="employee_id.department_id", store=True
    )
    contract_id = fields.Many2one(
        "hr.contract",
        string="Hợp đồng",
        compute="_compute_contract_id",
        store=True,
        readonly=False,
        domain="[('employee_id', '=', employee_id)]",
    )

    @api.depends('employee_id')
    def _compute_contract_id(self):
        for rec in self:
            if rec.employee_id:
                # Lấy hợp đồng đang hoạt động (active contract)
                contract = self.env['hr.contract'].search([
                    ('employee_id', '=', rec.employee_id.id),
                    ('state', 'in', ['open', 'active']),  # hoặc tuỳ trường hợp bạn cần lấy các hợp đồng nào
                ], limit=1, order="date_start desc")
                rec.contract_id = contract.id if contract else False
            else:
                rec.contract_id = False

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
        string="Kỳ tính lương OT",
        required=True,
    )
    payroll_year = fields.Char(
        string="Năm",
        required=True,
        default=lambda self: str(fields.Date.context_today(self).year),
    )
    # Bộ lọc và preview bảng lương khoán
    summary_payroll_period = fields.Selection(
        selection=[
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
        string="Kỳ lọc (preview)",
        default=lambda self: self.payroll_period,
    )
    summary_payroll_year = fields.Integer(
        string="Năm (preview)",
        default=lambda self: fields.Date.context_today(self).year,
    )
    summary_department_id = fields.Many2one(
        "hr.department",
        string="Phòng ban (preview)",
        default=lambda self: self.department_id,
    )
    summary_html = fields.Html(
        string="Bảng lương khoán",
        compute="_compute_summary_html",
        sanitize=False,
    )

    hours = fields.Float(string="Số giờ OT", required=True, default=0.0)

    # Legacy OT type (seeded by data/ot_types_data.xml). Kept for backward compatibility.
    ot_type_id = fields.Many2one("hr.overtime.type")
    ot_rate = fields.Float(related="ot_type_id.rate", store=True)

    # New OT type source: xxbrc_category group LIST_LUONG_KHOAN_CA (6 items)
    def _default_ot_category_detail_id(self):
        """Default OT type for quick create/import (prefer OT_NT_CA1 in LIST_LUONG_KHOAN_CA)."""
        header = self.env["xxbrc.category.header"].search([("code", "=", "LIST_LUONG_KHOAN_CA")], limit=1)
        if not header:
            return False
        detail = self.env["xxbrc.category.detail"].search(
            [("category_id", "=", header.id), ("code", "=", "OT_NT_CA1")],
            limit=1,
        )
        return detail.id if detail else (header.detail_ids[:1].id if header.detail_ids else False)

    ot_category_detail_id = fields.Many2one(
        "xxbrc.category.detail",
        string="Loại OT",
        required=True,
        compute="_compute_ot_category_detail_id",
        store=True,
        readonly=False,
        domain="[('category_id.code', '=', 'LIST_LUONG_KHOAN_CA')]",
        default=_default_ot_category_detail_id,
    )
    ot_value = fields.Float(related="ot_category_detail_id.value", store=True, readonly=True)

    hourly_wage = fields.Float(string="Lương giờ")
    amount = fields.Float(
        string="Thành tiền", compute="_compute_amount", store=True
    )

    note = fields.Text()
    attachment_ids = fields.Many2many("ir.attachment")

    payslip_input_id = fields.Many2one("hr.payslip.input", readonly=True)

    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("submitted", "Gửi duyệt"),
            ("approved", "Đã duyệt"),
            ("rejected", "Từ chối"),
            ("posted", "Đã vào lương"),
        ],
        default="draft",
        tracking=True,
    )

    @api.depends(
        "hours",
        "hourly_wage",
        "ot_rate",
        "employee_id",
        "payroll_period",
        "payroll_year",
        "ot_type_id",
        "ot_type_id.code",
        "ot_category_detail_id",
        "ot_category_detail_id.code",
        "ot_category_detail_id.value",
        "contract_id",
        "contract_id.wage",
    )
    def _compute_amount(self):
        # Legacy fallback hourly map (in case category value is missing).
        fixed_hourly_map = {
            "OT_NT_CA1": 110000,
            "OT_NT_CA2_95": 210000,
            "OT_NT_CA2_145": 210000,
            "OT_NN_CA1": 130000,
            "OT_NN_CA2_95": 260000,
            "OT_NN_CA2_145": 260000,
        }
        for rec in self:
            amount = 0.0
            code = (
                (rec.ot_category_detail_id and rec.ot_category_detail_id.code)
                or (rec.ot_type_id and rec.ot_type_id.code)
                or ""
            )

            # OT_Lễ: (Tổng lương / 176) * 3 * giờ
            if code == "OT_LE" and rec.employee_id and rec.payroll_period and rec.payroll_year:
                salary_tc_map = rec._get_salary_tc_map(rec.payroll_period, rec.payroll_year, [rec.employee_id.id])
                productivity_map = rec._get_productivity_allowance_map(rec.payroll_period, rec.payroll_year, [rec.employee_id.id])
                total_salary = (salary_tc_map.get(rec.employee_id.id, 0.0) or 0.0) + (
                    productivity_map.get(rec.employee_id.id, 0.0) or 0.0
                )
                base_hourly = total_salary / 176.0 if total_salary else 0.0
                rec.hourly_wage = base_hourly
                amount = (rec.hours or 0.0) * base_hourly * 3

            # OT_NT / OT_NN: (Tổng lương / 176) * hệ số * giờ
            elif (code.startswith("OT_NT") or code.startswith("OT_NN")) and rec.employee_id and rec.payroll_period and rec.payroll_year:
                salary_tc_map = rec._get_salary_tc_map(rec.payroll_period, rec.payroll_year, [rec.employee_id.id])
                productivity_map = rec._get_productivity_allowance_map(rec.payroll_period, rec.payroll_year, [rec.employee_id.id])
                total_salary = (salary_tc_map.get(rec.employee_id.id, 0.0) or 0.0) + (
                    productivity_map.get(rec.employee_id.id, 0.0) or 0.0
                )
                base_hourly = total_salary / 176.0 if total_salary else 0.0
                factor = 1.5 if code.startswith("OT_NT") else 2.0
                rec.hourly_wage = base_hourly
                amount = (rec.hours or 0.0) * base_hourly * factor

            elif rec.ot_category_detail_id:
                # fallback: dùng đơn giá danh mục nếu thiếu dữ liệu lương
                hourly = rec.ot_category_detail_id.value or fixed_hourly_map.get(code, 0.0)
                rec.hourly_wage = hourly
                amount = (rec.hours or 0.0) * hourly
            else:
                # Fallback legacy khác (nếu có)
                total_salary = rec.contract_id.wage if rec.contract_id else 0.0
                amount = rec.hours * total_salary * 3

            rec.amount = amount

    @api.depends("ot_type_id")
    def _compute_ot_category_detail_id(self):
        """Auto-map legacy hr.overtime.type -> xxbrc.category.detail by code (for existing records)."""
        header = self.env["xxbrc.category.header"].search([("code", "=", "LIST_LUONG_KHOAN_CA")], limit=1)
        details_by_code = {}
        if header:
            for d in header.detail_ids:
                if d.code:
                    details_by_code[d.code] = d
        for rec in self:
            if rec.ot_category_detail_id:
                continue
            code = rec.ot_type_id.code if rec.ot_type_id else False
            rec.ot_category_detail_id = details_by_code.get(code) if code else False

    @api.onchange("employee_id")
    def _onchange_employee_id_set_department(self):
        for rec in self:
            if rec.employee_id:
                rec.department_id = rec.employee_id.department_id

    @api.onchange("department_id")
    def _onchange_department_domain_ot(self):
        """Restrict OT selection theo cấu hình phòng ban (he_so_gio vs he_so_m)."""
        domain = []
        if self.department_id and self.department_id.overtime_calc_type == "he_so_m":
            domain = [("category_id.code", "=", "LIST_OT_M")]
        else:
            domain = [("category_id.code", "=", "LIST_LUONG_KHOAN_CA")]
        return {"domain": {"ot_category_detail_id": domain}}

    @api.constrains("hourly_wage")
    def _check_hourly_wage(self):
        for rec in self:
            if rec.hourly_wage is not None and rec.hourly_wage < 0:
                raise ValidationError(_("Lương giờ phải lớn hơn hoặc bằng 0."))

    @api.onchange("contract_id")
    def _onchange_contract_id(self):
        for rec in self:
            if rec.contract_id:
                # Ưu tiên trường hourly_wage nếu hợp đồng có; nếu không dùng wage.
                hourly = getattr(rec.contract_id, "hourly_wage", False)
                rec.hourly_wage = hourly or rec.contract_id.wage or 0.0

    @api.model
    def create(self, vals):
        if not vals.get("name") or vals.get("name") == "New":
            seq = self.env["ir.sequence"].next_by_code("hr.overtime")
            if seq:
                vals["name"] = seq
            else:
                employee = self.env["hr.employee"].browse(vals.get("employee_id")) if vals.get("employee_id") else False
                period = vals.get("payroll_period")
                year = vals.get("payroll_year")
                fallback = "OT"
                if employee and period and year:
                    fallback = f"OT/{employee.id}/{period}/{year}"
                vals["name"] = fallback

        return super().create(vals)

    def action_submit(self):
        self.write({"state": "submitted"})

    def action_approve(self):
        self.write({"state": "approved"})

    def action_reject(self):
        self.write({"state": "rejected"})

    def action_post_to_payroll(self):
        for rec in self:
            if rec.state != "approved":
                raise UserError(_("OT chưa được duyệt"))
            if not rec.contract_id:
                raise UserError(_("Chưa chọn hợp đồng để vào lương."))
            if rec.payslip_input_id:
                raise UserError(_("Bản ghi OT đã được vào lương."))
            if rec.amount <= 0:
                raise UserError(_("Số tiền OT phải lớn hơn 0."))

            payslip_input = self.env["hr.payslip.input"].create({
                "name": rec.name,
                "code": (rec.ot_category_detail_id.code if rec.ot_category_detail_id else (rec.ot_type_id.code or "OT")),
                "amount": rec.amount,
                "employee_id": rec.employee_id.id,
                "contract_id": rec.contract_id.id,
            })
            rec.payslip_input_id = payslip_input.id
            rec.state = "posted"

    # ------------------------------------------------------------
    # Preview helpers
    # ------------------------------------------------------------
    def _get_salary_tc_map(self, period, year, employee_ids):
        if not employee_ids or not period or not year:
            return {}
        month = int(period)
        year_int = int(year)
        start_date = date(year_int, month, 1)
        last_day = calendar.monthrange(year_int, month)[1]
        end_date = date(year_int, month, last_day)
        payslip_domain = [
            ("employee_id", "in", employee_ids),
            ("date_from", "<=", end_date),
            ("date_to", ">=", start_date),
        ]
        payslips = self.env["hr.payslip"].search(payslip_domain + [("state", "=", "done")])
        if not payslips:
            payslips = self.env["hr.payslip"].search(payslip_domain)
        if not payslips:
            return {}
        result = {}
        for slip in payslips:
            emp_id = slip.employee_id.id
            total = sum(slip.line_ids.filtered(lambda l: l.code == "LDBHXH").mapped("total"))
            result[emp_id] = result.get(emp_id, 0.0) + total
        return result

    def _get_productivity_allowance_map(self, period, year, employee_ids):
        """Lấy map phụ cấp năng suất từ work.support.rate theo employee_id và tháng/năm."""
        if not employee_ids or not period or not year:
            return {}
        month = int(period)
        year_int = int(year)
        # Tìm period trong work.support.rate: period là Date field, cần match với tháng/năm
        start_date = date(year_int, month, 1)
        end_date = date(year_int, month, calendar.monthrange(year_int, month)[1])
        domain = [
            ("employee_id", "in", employee_ids),
            ("period", ">=", start_date),
            ("period", "<=", end_date),
        ]
        records = self.env["work.support.rate"].search(domain)
        result = {}
        for rec in records:
            emp_id = rec.employee_id.id
            result[emp_id] = rec.productivity_allowance or 0.0
        return result

    def _aggregate_preview(self, period, year, department_id=False):
        domain = [("payroll_period", "=", period), ("payroll_year", "=", str(year))]
        if department_id:
            domain.append(("department_id", "=", department_id))
        records = self.env["hr.overtime"].search(domain)
        if not records:
            return [], {}

        code_map = {
            "OT_NT_CA1": ("hours_nt_ca1", "amount_nt"),
            "OT_NT_CA2_95": ("hours_nt_ca2_95", "amount_nt"),
            "OT_NT_CA2_145": ("hours_nt_ca2_145", "amount_nt"),
            "OT_NN_CA1": ("hours_nn_ca1", "amount_nn"),
            "OT_NN_CA2_95": ("hours_nn_ca2_95", "amount_nn"),
            "OT_NN_CA2_145": ("hours_nn_ca2_145", "amount_nn"),
            "OT_LE": ("hours_le", "amount_le"),
        }

        employees = {}
        for rec in records:
            emp = rec.employee_id
            emp_key = emp.id
            k_factor = (emp.contract_id and getattr(emp.contract_id, "he_so_k", False)) or 1.0
            if emp_key not in employees:
                employees[emp_key] = {
                    "employee": emp,
                    "department": emp.department_id,
                    "hours_nt_ca1": 0.0,
                    "hours_nt_ca2_95": 0.0,
                    "hours_nt_ca2_145": 0.0,
                    "hours_nn_ca1": 0.0,
                    "hours_nn_ca2_95": 0.0,
                    "hours_nn_ca2_145": 0.0,
                    "hours_le": 0.0,
                    "amount_nt": 0.0,
                    "amount_nn": 0.0,
                    "amount_le": 0.0,
                    "k_factor": k_factor,
                }
            code = (
                (rec.ot_category_detail_id and rec.ot_category_detail_id.code)
                or (rec.ot_type_id and rec.ot_type_id.code)
                or ""
            )
            if code in code_map:
                hour_key, amount_key = code_map[code]
                employees[emp_key][hour_key] += rec.hours or 0.0
                employees[emp_key][amount_key] += rec.amount or 0.0
            else:
                employees[emp_key]["hours_le"] += rec.hours or 0.0
                employees[emp_key]["amount_le"] += rec.amount or 0.0

        salary_tc_map = self._get_salary_tc_map(period, year, list(employees.keys()))
        productivity_allowance_map = self._get_productivity_allowance_map(period, year, list(employees.keys()))

        dataset = []
        for emp_dict in employees.values():
            total_hours = (
                emp_dict["hours_nt_ca1"]
                + emp_dict["hours_nt_ca2_95"]
                + emp_dict["hours_nt_ca2_145"]
                + emp_dict["hours_nn_ca1"]
                + emp_dict["hours_nn_ca2_95"]
                + emp_dict["hours_nn_ca2_145"]
                + emp_dict["hours_le"]
            )
            amount_nt = emp_dict["amount_nt"]
            amount_nn = emp_dict["amount_nn"]
            amount_le = emp_dict["amount_le"]
            salary_tc = salary_tc_map.get(emp_dict["employee"].id, 0.0)
            productivity_allowance = productivity_allowance_map.get(emp_dict["employee"].id, 0.0)
            emp_dict.update(
                {
                    "total_hours": total_hours,
                    "salary_ot": salary_tc,
                    "productivity_allowance": productivity_allowance,
                    "total_salary": salary_tc + productivity_allowance,
                    "completion_rate": 1.0,
                    "m_factor": 1.0,
                    "amount_nt_only": amount_nt,
                    "amount_nn_only": amount_nn,
                    "amount_le_only": amount_le,
                    "total_received": amount_nt + amount_nn + amount_le,
                }
            )
            dataset.append(emp_dict)

        dataset.sort(key=lambda d: d["employee"].name or "")
        return dataset, salary_tc_map

    @api.depends("summary_payroll_period", "summary_payroll_year", "summary_department_id")
    def _compute_summary_html(self):
        headers = """
        <table style="width:100%; border-collapse:collapse; font-size:12px;" border="1">
          <tr>
            <th rowspan="3">STT</th>
            <th rowspan="3">HỌ VÀ TÊN</th>
            <th colspan="7">CÔNG LÀM THÊM</th>
            <th rowspan="3">TỔNG GIỜ</th>
            <th rowspan="3">LƯƠNG TC</th>
            <th rowspan="3">PHỤ CẤP NĂNG SUẤT</th>
            <th rowspan="3">TỔNG LƯƠNG</th>
            <th rowspan="3">K</th>
            <th rowspan="3">TỶ LỆ HOÀN THÀNH</th>
            <th rowspan="3">M</th>
            <th colspan="6">ĐỊNH MỨC TIỀN/CA</th>
            <th colspan="3">LƯƠNG KHOÁN THỰC NHẬN</th>
            <th rowspan="3">TỔNG THỰC NHẬN</th>
            <th rowspan="3">SỐ TK VIETINBANK</th>
            <th rowspan="3">GHI CHÚ</th>
          </tr>
          <tr>
            <th colspan="3">Ngày thường</th>
            <th colspan="3">Ngày nghỉ</th>
            <th rowspan="2">Ngày lễ</th>
            <th rowspan="2">NT Ca1 (5g)</th>
            <th rowspan="2">NT Ca2 (9,5g)</th>
            <th rowspan="2">NT Ca2 (14,5g)</th>
            <th rowspan="2">NN Ca1 (5g)</th>
            <th rowspan="2">NN Ca2 (9,5g)</th>
            <th rowspan="2">NN Ca2 (14,5g)</th>
            <th rowspan="2">Ngày thường</th>
            <th rowspan="2">Ngày nghỉ</th>
            <th rowspan="2">Ngày lễ</th>
          </tr>
          <tr>
            <th>Ca 1 (5g)</th>
            <th>Ca 2 (9,5g)</th>
            <th>Ca 2 (14,5g)</th>
            <th>Ca 1 (5g)</th>
            <th>Ca 2 (9,5g)</th>
            <th>Ca 2 (14,5g)</th>
          </tr>
        """
        rate_values = {
            "nt_ca1": 110000,
            "nt_ca2_95": 210000,
            "nt_ca2_145": 210000,
            "nn_ca1": 130000,
            "nn_ca2_95": 260000,
            "nn_ca2_145": 260000,
        }
        for rec in self:
            period = rec.summary_payroll_period or rec.payroll_period
            year = rec.summary_payroll_year or rec.payroll_year
            dept = rec.summary_department_id.id if rec.summary_department_id else False
            dataset, _salary_map = rec._aggregate_preview(period, year, dept)
            rows_html = ""
            idx = 1
            totals = [0.0] * 24
            for item in dataset:
                vals = [
                    item["hours_nt_ca1"],
                    item["hours_nt_ca2_95"],
                    item["hours_nt_ca2_145"],
                    item["hours_nn_ca1"],
                    item["hours_nn_ca2_95"],
                    item["hours_nn_ca2_145"],
                    item["hours_le"],
                    item["total_hours"],
                    item["salary_ot"],
                    item["productivity_allowance"],
                    item["total_salary"],
                    item["k_factor"],
                    item["completion_rate"],
                    item["m_factor"],
                    rate_values["nt_ca1"],
                    rate_values["nt_ca2_95"],
                    rate_values["nt_ca2_145"],
                    rate_values["nn_ca1"],
                    rate_values["nn_ca2_95"],
                    rate_values["nn_ca2_145"],
                    item["amount_nt_only"],
                    item["amount_nn_only"],
                    item["amount_le_only"],
                    item["total_received"],
                ]
                for i, v in enumerate(vals):
                    if isinstance(v, (int, float)):
                        totals[i] += v
                rows_html += f"""
                <tr>
                  <td style="text-align:center">{idx}</td>
                  <td>{item['employee'].name or ''}</td>
                  <td style="text-align:center">{item['hours_nt_ca1']}</td>
                  <td style="text-align:center">{item['hours_nt_ca2_95']}</td>
                  <td style="text-align:center">{item['hours_nt_ca2_145']}</td>
                  <td style="text-align:center">{item['hours_nn_ca1']}</td>
                  <td style="text-align:center">{item['hours_nn_ca2_95']}</td>
                  <td style="text-align:center">{item['hours_nn_ca2_145']}</td>
                  <td style="text-align:center">{item['hours_le']}</td>
                  <td style="text-align:center">{item['total_hours']}</td>
                  <td style="text-align:right">{int(item['salary_ot']):,}</td>
                  <td style="text-align:right">{int(item['productivity_allowance']):,}</td>
                  <td style="text-align:right">{int(item['total_salary']):,}</td>
                  <td style="text-align:center">{item['k_factor']}</td>
                  <td style="text-align:center">{item['completion_rate']}</td>
                  <td style="text-align:center">{item['m_factor']}</td>
                  <td style="text-align:right">{rate_values['nt_ca1']:,}</td>
                  <td style="text-align:right">{rate_values['nt_ca2_95']:,}</td>
                  <td style="text-align:right">{rate_values['nt_ca2_145']:,}</td>
                  <td style="text-align:right">{rate_values['nn_ca1']:,}</td>
                  <td style="text-align:right">{rate_values['nn_ca2_95']:,}</td>
                  <td style="text-align:right">{rate_values['nn_ca2_145']:,}</td>
                  <td style="text-align:right">{int(item['amount_nt_only']):,}</td>
                  <td style="text-align:right">{int(item['amount_nn_only']):,}</td>
                  <td style="text-align:right">{int(item['amount_le_only']):,}</td>
                  <td style="text-align:right">{int(item['total_received']):,}</td>
                  <td>{getattr(item['employee'].bank_account_id, 'acc_number', '') or ''}</td>
                  <td></td>
                </tr>
                """
                idx += 1
            total_row = f"""
            <tr style="font-weight:bold">
              <td colspan="2" style="text-align:center">TỔNG</td>
              <td style="text-align:center">{totals[0]}</td>
              <td style="text-align:center">{totals[1]}</td>
              <td style="text-align:center">{totals[2]}</td>
              <td style="text-align:center">{totals[3]}</td>
              <td style="text-align:center">{totals[4]}</td>
              <td style="text-align:center">{totals[5]}</td>
              <td style="text-align:center">{totals[6]}</td>
              <td style="text-align:center">{totals[7]}</td>
              <td style="text-align:right">{int(totals[8]):,}</td>
              <td style="text-align:right">{int(totals[9]):,}</td>
              <td style="text-align:right">{int(totals[10]):,}</td>
              <td></td>
              <td></td>
              <td></td>
              <td></td>
              <td></td>
              <td></td>
              <td></td>
              <td style="text-align:right">{int(totals[20]):,}</td>
              <td style="text-align:right">{int(totals[21]):,}</td>
              <td style="text-align:right">{int(totals[22]):,}</td>
              <td style="text-align:right">{int(totals[23]):,}</td>
              <td></td>
              <td></td>
            </tr>
            """
            rec.summary_html = headers + rows_html + total_row + "</table>"