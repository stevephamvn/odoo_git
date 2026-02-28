import base64
import io

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class OtSummaryMWizard(models.TransientModel):
    _name = "ot.summary.m.wizard"
    _description = "Bảng thanh toán Lương ngoài giờ"
    _rec_name = "display_name"
    display_name = fields.Char(
        compute="_compute_display_name_M",
        store=True,
    )

    @api.depends("payroll_period", "payroll_year", "department_id")
    def _compute_display_name_M(self):
        period_dict = dict(self._fields["payroll_period"].selection)
        for rec in self:
            if not rec.payroll_period or not rec.payroll_year:
                rec.display_name = "Bảng thanh toán"
                continue
            period_name = period_dict.get(rec.payroll_period, rec.payroll_period)
            dept_name = rec.department_id.name if rec.department_id else "Tất cả phòng ban"
            rec.display_name = f"Bảng thanh toán Lương ngoài giờ - {period_name}/{rec.payroll_year} - {dept_name}"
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
        string="Kỳ OT",
        required=True,
        default=lambda self: str(fields.Date.context_today(self).month).zfill(2),
    )
    payroll_year = fields.Integer(
        string="Năm",
        required=True,
        default=lambda self: fields.Date.context_today(self).year,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Phòng ban",
        domain="[('overtime_calc_type', '=', 'he_so_m')]",
    )

    def _default_summary_html(self):
        # Show empty table immediately (same UX as ot_summary_wizard)
        return self._build_html([])

    summary_html = fields.Html(
        string="Bảng thanh toán Lương ngoài giờ",
        sanitize=False,
        readonly=True,
        default=_default_summary_html,
    )
    file = fields.Binary(string="File Excel", readonly=True)
    filename = fields.Char(string="Tên file", readonly=True)

    M1 = 1.5
    M2 = 2.0
    M3 = 3.0
    DIVISOR = 176.0

    def _get_records(self):
        domain = [
            ("payroll_period", "=", self.payroll_period),
            ("payroll_year", "=", str(self.payroll_year)),
        ]

        if self.department_id:
            domain.append(("department_id", "=", self.department_id.id))
        return self.env["hr.overtime"].search(domain)

    def _aggregate(self, records):
        if not records:
            return []

        def _day_group(code: str) -> str:
            if not code:
                return ""
            if code.startswith("OT_NT"):
                return "nt"
            if code.startswith("OT_NN"):
                return "nn"
            if code == "OT_LE":
                return "le"
            return ""

        # group hours by employee
        emp_map = {}
        for rec in records:
            emp = rec.employee_id
            if not emp:
                continue
            key = emp.id
            if key not in emp_map:
                k_factor = (emp.contract_id and getattr(emp.contract_id, "he_so_k", False)) or 1.0
                emp_map[key] = {
                    "employee": emp,
                    "department": emp.department_id,
                    "ot_nt": 0.0,
                    "ot_nn": 0.0,
                    "ot_le": 0.0,
                    "k_factor": k_factor,
                    "completion_rate": 1.0,
                    "m_factor": 1.0,
                }

            code = (rec.ot_category_detail_id and rec.ot_category_detail_id.code) or (rec.ot_type_id and rec.ot_type_id.code) or ""
            grp = _day_group(code)
            if grp == "nt":
                emp_map[key]["ot_nt"] += rec.hours or 0.0
            elif grp == "nn":
                emp_map[key]["ot_nn"] += rec.hours or 0.0
            elif grp == "le":
                emp_map[key]["ot_le"] += rec.hours or 0.0

        employee_ids = list(emp_map.keys())
        salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(self.payroll_period, self.payroll_year, employee_ids)
        productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(self.payroll_period, self.payroll_year, employee_ids)

        rows = []
        for d in emp_map.values():
            emp = d["employee"]
            total_salary = (salary_tc_map.get(emp.id, 0.0) or 0.0) + (productivity_map.get(emp.id, 0.0) or 0.0)
            weighted = (self.M1 * d["ot_nt"]) + (self.M2 * d["ot_nn"]) + (self.M3 * d["ot_le"])
            amount_nt_only = (total_salary * (self.M1 * d["ot_nt"])) / self.DIVISOR if self.DIVISOR else 0.0
            amount_nn_only = (total_salary * (self.M2 * d["ot_nn"])) / self.DIVISOR if self.DIVISOR else 0.0
            amount_le_only = (total_salary * (self.M3 * d["ot_le"])) / self.DIVISOR if self.DIVISOR else 0.0
            amount_ot = amount_nt_only + amount_nn_only + amount_le_only
            total_hours = (d["ot_nt"] or 0.0) + (d["ot_nn"] or 0.0) + (d["ot_le"] or 0.0)
            d.update(
                {
                    "salary_ot": salary_tc_map.get(emp.id, 0.0) or 0.0,
                    "productivity_allowance": productivity_map.get(emp.id, 0.0) or 0.0,
                    "total_salary": total_salary,
                    "weighted": weighted,
                    "total_hours": total_hours,
                    "amount_nt_only": amount_nt_only,
                    "amount_nn_only": amount_nn_only,
                    "amount_le_only": amount_le_only,
                    "total_received": amount_ot,
                    "amount_ot": amount_ot,  # alias
                    "bank_acc": getattr(emp.bank_account_id, "acc_number", "") or "",
                }
            )
            rows.append(d)

        rows.sort(key=lambda r: r["employee"].name or "")
        return rows

    def _build_html(self, dataset):
        header = """
        <style>
          .m-table { width:100%; border-collapse:collapse; font-size:12px; }
          .m-table th, .m-table td { border:1px solid #999; padding:4px; }
          .n { text-align:left; width: 100px; }
          .c { text-align:center; width: 50px; }
          .r { text-align:right; width: 80px; }
        </style>
        <table class="m-table">
          <tr>
            <th class="c" rowspan="2">STT</th>
            <th class="n" rowspan="2">HỌ VÀ TÊN</th>
            <th class="c" colspan="3">CÔNG LÀM THÊM</th>
            <th class="c" rowspan="2">TỔNG GIỜ</th>
            <th class="r" rowspan="2">LƯƠNG TC</th>
            <th class="r" rowspan="2">PHỤ CẤP NĂNG SUẤT</th>
            <th class="r" rowspan="2">TỔNG LƯƠNG</th>
            <th class="c" rowspan="2">K</th>
            <th class="c" rowspan="2">TỶ LỆ HOÀN THÀNH</th>
            <th class="c" rowspan="2">M1</th>
            <th class="c" rowspan="2">M2</th>
            <th class="c" rowspan="2">M3</th>
            <th class="c" colspan="3">LƯƠNG KHOÁN THỰC NHẬN</th>
            <th class="r" rowspan="2">TỔNG THỰC NHẬN</th>
            <th rowspan="2">SỐ TK VIETINBANK</th>
            <th rowspan="2">GHI CHÚ</th>
          </tr>
          <tr>
            <th class="c">Ngày thường</th>
            <th class="c">Ngày nghỉ</th>
            <th class="c">Ngày lễ</th>
            <th class="c">Ngày thường</th>
            <th class="c">Ngày nghỉ</th>
            <th class="c">Ngày lễ</th>
          </tr>
        """

        rows_html = ""
        totals = {
            "ot_nt": 0.0,
            "ot_nn": 0.0,
            "ot_le": 0.0,
            "total_hours": 0.0,
            "salary_ot": 0.0,
            "productivity_allowance": 0.0,
            "total_salary": 0.0,
            "amount_nt_only": 0.0,
            "amount_nn_only": 0.0,
            "amount_le_only": 0.0,
            "total_received": 0.0,
        }

        for idx, row in enumerate(dataset or [], start=1):
            totals["ot_nt"] += row.get("ot_nt", 0.0) or 0.0
            totals["ot_nn"] += row.get("ot_nn", 0.0) or 0.0
            totals["ot_le"] += row.get("ot_le", 0.0) or 0.0
            totals["total_hours"] += row.get("total_hours", 0.0) or 0.0
            totals["salary_ot"] += row.get("salary_ot", 0.0) or 0.0
            totals["productivity_allowance"] += row.get("productivity_allowance", 0.0) or 0.0
            totals["total_salary"] += row.get("total_salary", 0.0) or 0.0
            totals["amount_nt_only"] += row.get("amount_nt_only", 0.0) or 0.0
            totals["amount_nn_only"] += row.get("amount_nn_only", 0.0) or 0.0
            totals["amount_le_only"] += row.get("amount_le_only", 0.0) or 0.0
            totals["total_received"] += row.get("total_received", 0.0) or 0.0

            rows_html += f"""
            <tr>
              <td class="c">{idx}</td>
              <td>{row['employee'].name or ''}</td>
              <td class="c">{row['ot_nt']}</td>
              <td class="c">{row['ot_nn']}</td>
              <td class="c">{row['ot_le']}</td>
              <td class="c">{row['total_hours']}</td>
              <td class="r">{int(row['salary_ot']):,}</td>
              <td class="r">{int(row['productivity_allowance']):,}</td>
              <td class="r">{int(row['total_salary']):,}</td>
              <td class="c">{row['k_factor']}</td>
              <td class="c">{row['completion_rate']}</td>
              <td class="c">{self.M1}</td>
              <td class="c">{self.M2}</td>
              <td class="c">{self.M3}</td>
              <td class="r">{int(row['amount_nt_only']):,}</td>
              <td class="r">{int(row['amount_nn_only']):,}</td>
              <td class="r">{int(row['amount_le_only']):,}</td>
              <td class="r">{int(row['total_received']):,}</td>
              <td>{row.get('bank_acc','') or ''}</td>
              <td></td>
            </tr>
            """

        total_row = f"""
        <tr style="font-weight:bold">
          <td colspan="2" class="c">TỔNG</td>
          <td class="c">{totals['ot_nt']}</td>
          <td class="c">{totals['ot_nn']}</td>
          <td class="c">{totals['ot_le']}</td>
          <td class="c">{totals['total_hours']}</td>
          <td class="r">{int(totals['salary_ot']):,}</td>
          <td class="r">{int(totals['productivity_allowance']):,}</td>
          <td class="r">{int(totals['total_salary']):,}</td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="r">{int(totals['amount_nt_only']):,}</td>
          <td class="r">{int(totals['amount_nn_only']):,}</td>
          <td class="r">{int(totals['amount_le_only']):,}</td>
          <td class="r">{int(totals['total_received']):,}</td>
          <td class="r"></td>
          <td class="r"></td>
        </tr>
        """
        return header + rows_html + total_row + "</table>"

    def _rebuild_preview(self):
        """Rebuild HTML preview on-demand to avoid client-side HtmlViewer race conditions on onchange."""
        self.ensure_one()
        records = self._get_records()
        dataset = self._aggregate(records)
        self.summary_html = self._build_html(dataset)

    @api.model
    def create(self, vals):
        rec = super().create(vals)
        rec._rebuild_preview()
        return rec

    def write(self, vals):
        res = super().write(vals)
        if any(k in vals for k in ("payroll_period", "payroll_year", "department_id")):
            for wiz in self:
                wiz._rebuild_preview()
        return res

    @api.onchange("payroll_period", "payroll_year", "department_id")
    def _onchange_rebuild_preview(self):
        # Update preview automatically (no manual refresh needed)
        for wiz in self:
            wiz._rebuild_preview()

    def action_export_excel(self):
        self.ensure_one()
        # Keep preview up-to-date before export
        self._rebuild_preview()
        records = self._get_records()
        dataset = self._aggregate(records)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = _("OT_M")

        border = Border(
            left=Side(style="thin", color="9E9E9E"),
            right=Side(style="thin", color="9E9E9E"),
            top=Side(style="thin", color="9E9E9E"),
            bottom=Side(style="thin", color="9E9E9E"),
        )
        header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        title_font = Font(name="Times New Roman", size=16, bold=True)
        subtitle_font = Font(name="Times New Roman", size=14, bold=True)
        header_font = Font(name="Times New Roman", bold=True)
        bold_font = Font(name="Times New Roman", bold=True)
        body_font = Font(name="Times New Roman")
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        right = Alignment(horizontal="right", vertical="center")
        left = Alignment(horizontal="left", vertical="center")
        currency_fmt = "#,##0"

        def _set(cell, value=None, font=None, fill=None, align=None, num_format=None, border_on=True):
            if value is not None:
                cell.value = value
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if align:
                cell.alignment = align
            if num_format:
                cell.number_format = num_format
            if border_on:
                cell.border = border

        # Header info (same style as bảng thanh toán)
        company = self.env.company
        ws.merge_cells("A1:T1")
        _set(ws["A1"], company.name or "", font=bold_font, align=left, border_on=False)
        ws.merge_cells("A2:T2")
        _set(ws["A2"], _("Địa chỉ: %s") % (company.street or ""), align=left, border_on=False)
        ws.merge_cells("A4:T4")
        _set(
            ws["A4"],
            _("BẢNG THANH TOÁN LƯƠNG NGOÀI GIỜ (HỆ SỐ M) THÁNG %s NĂM %s") % (self.payroll_period, self.payroll_year),
            font=title_font,
            align=center,
            border_on=False,
        )
        ws.merge_cells("A5:T5")
        _set(ws["A5"], self.department_id.name if self.department_id else "", font=subtitle_font, align=center, border_on=False)

        start_row = 7

        # Main header row
        headers_lvl1 = [
            ("A", "A", _("STT")),
            ("B", "B", _("HỌ VÀ TÊN")),
            ("C", "E", _("CÔNG LÀM THÊM")),
            ("F", "F", _("TỔNG GIỜ")),
            ("G", "G", _("LƯƠNG TC")),
            ("H", "H", _("PHỤ CẤP NĂNG SUẤT")),
            ("I", "I", _("TỔNG LƯƠNG")),
            ("J", "J", "K"),
            ("K", "K", _("TỶ LỆ HOÀN THÀNH")),
            ("L", "L", "M1"),
            ("M", "M", "M2"),
            ("N", "N", "M3"),
            ("O", "Q", _("LƯƠNG KHOÁN THỰC NHẬN")),
            ("R", "R", _("TỔNG THỰC NHẬN")),
            ("S", "S", _("SỐ TK VIETINBANK")),
            ("T", "T", _("GHI CHÚ")),
        ]
        for col_start, col_end, label in headers_lvl1:
            if col_start == col_end:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+2}")
            else:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row}")
            _set(ws[f"{col_start}{start_row}"], label, font=header_font, fill=header_fill, align=center)

        # Subheaders for CÔNG LÀM THÊM
        for col, label in (("C", _("Ngày thường")), ("D", _("Ngày nghỉ")), ("E", _("Ngày lễ"))):
            ws.merge_cells(f"{col}{start_row+1}:{col}{start_row+2}")
            _set(ws[f"{col}{start_row+1}"], label, font=header_font, fill=header_fill, align=center)

        # Subheaders for LƯƠNG KHOÁN THỰC NHẬN
        for col, label in (("O", _("Ngày thường")), ("P", _("Ngày nghỉ")), ("Q", _("Ngày lễ"))):
            ws.merge_cells(f"{col}{start_row+1}:{col}{start_row+2}")
            _set(ws[f"{col}{start_row+1}"], label, font=header_font, fill=header_fill, align=center)

        # Border header area A-U rows 7-9
        for r in range(start_row, start_row + 3):
            for c in range(1, 21):
                ws.cell(row=r, column=c).border = border

        # Body
        row_idx = start_row + 3
        for idx, row in enumerate(dataset, start=1):
            ws.cell(row=row_idx, column=1, value=idx)
            ws.cell(row=row_idx, column=2, value=row["employee"].name or "")
            ws.cell(row=row_idx, column=3, value=row["ot_nt"])
            ws.cell(row=row_idx, column=4, value=row["ot_nn"])
            ws.cell(row=row_idx, column=5, value=row["ot_le"])
            ws.cell(row=row_idx, column=6, value=row["total_hours"])
            ws.cell(row=row_idx, column=7, value=row["salary_ot"])
            ws.cell(row=row_idx, column=8, value=row["productivity_allowance"])
            ws.cell(row=row_idx, column=9, value=row["total_salary"])
            ws.cell(row=row_idx, column=10, value=row["k_factor"])
            ws.cell(row=row_idx, column=11, value=row["completion_rate"])
            ws.cell(row=row_idx, column=12, value=self.M1)
            ws.cell(row=row_idx, column=13, value=self.M2)
            ws.cell(row=row_idx, column=14, value=self.M3)
            ws.cell(row=row_idx, column=15, value=row["amount_nt_only"])
            ws.cell(row=row_idx, column=16, value=row["amount_nn_only"])
            ws.cell(row=row_idx, column=17, value=row["amount_le_only"])
            ws.cell(row=row_idx, column=18, value=row["total_received"])
            ws.cell(row=row_idx, column=19, value=row["bank_acc"])
            ws.cell(row=row_idx, column=20, value="")

            for col in range(1, 21):
                cell = ws.cell(row=row_idx, column=col)
                cell.font = body_font
                cell.border = border
                if col in (1, 3, 4, 5, 6, 10, 11, 12, 13, 14):
                    cell.alignment = center
                elif col in (7, 8, 9, 15, 16, 17, 18):
                    cell.alignment = right
                    cell.number_format = currency_fmt
                elif col == 2:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
            row_idx += 1

        # Totals row
        _set(ws.cell(row=row_idx, column=1), _("TỔNG CỘNG"), font=bold_font, align=center)
        ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=2)
        # Sum numeric columns excluding K/Tỷ lệ/M and M1-3
        sum_cols = [3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 18]
        for col in sum_cols:
            if row_idx - 1 < start_row + 3:
                _set(
                    ws.cell(row=row_idx, column=col),
                    0,
                    font=bold_font,
                    align=right if col in (7, 8, 9, 15, 16, 17, 18) else center,
                    num_format=currency_fmt if col in (7, 8, 9, 15, 16, 17, 18) else None,
                )
            else:
                col_letter = get_column_letter(col)
                formula = f"=SUM({col_letter}{start_row+3}:{col_letter}{row_idx-1})"
                _set(
                    ws.cell(row=row_idx, column=col),
                    formula,
                    font=bold_font,
                    align=right if col in (7, 8, 9, 15, 16, 17, 18) else center,
                    num_format=currency_fmt if col in (7, 8, 9, 15, 16, 17, 18) else None,
                )
        # Keep borders on other columns
        for col in [10, 11, 12, 13, 14, 19, 20]:
            _set(ws.cell(row=row_idx, column=col), border_on=True)

        # Column widths A-U
        widths = {
            1: 5,   # STT
            2: 22,  # Name
            3: 10,  # NT
            4: 10,  # NN
            5: 10,  # LE
            6: 10,  # Total hours
            7: 14,  # Salary TC
            8: 16,  # Allowance
            9: 14,  # Total salary
            10: 7,  # K
            11: 12, # Completion
            12: 7,  # M1
            13: 7,  # M2
            14: 7,  # M3
            15: 16, # Amount NT
            16: 16, # Amount NN
            17: 16, # Amount LE
            18: 16, # Total received
            19: 18, # Bank
            20: 14, # Note
        }
        for col_idx, w in widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = w

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f"Bang_thanh_toan_OT_he_so_M_{self.payroll_period}_{self.payroll_year}.xlsx"
        self.write({"file": base64.b64encode(output.read()), "filename": filename})

        return {
            "type": "ir.actions.act_window",
            "name": _("Bảng thanh toán (Hệ số M)"),
            "res_model": "ot.summary.m.wizard",
            "views": [(self.env.ref("xxbrc_hr_overtime_custom.view_ot_summary_m_wizard_form").id, "form")],
            "res_id": self.id,
            "target": "current",
        }


