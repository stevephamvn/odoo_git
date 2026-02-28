import base64
import io

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from odoo import _, fields, models
from odoo.exceptions import UserError


class ExportOtMWizard(models.TransientModel):
    _name = "export.ot.m.wizard"
    _description = "Export ngoài giờ to Excel"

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

        emp_map = {}
        for rec in records:
            emp = rec.employee_id
            if not emp:
                continue
            if emp.id not in emp_map:
                k_factor = (emp.contract_id and getattr(emp.contract_id, "he_so_k", False)) or 1.0
                emp_map[emp.id] = {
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
                emp_map[emp.id]["ot_nt"] += rec.hours or 0.0
            elif grp == "nn":
                emp_map[emp.id]["ot_nn"] += rec.hours or 0.0
            elif grp == "le":
                emp_map[emp.id]["ot_le"] += rec.hours or 0.0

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
                    "amount_ot": amount_ot,
                    "bank_acc": getattr(emp.bank_account_id, "acc_number", "") or "",
                }
            )
            rows.append(d)
        rows.sort(key=lambda r: r["employee"].name or "")
        return rows

    def action_export(self):
        self.ensure_one()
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

        company = self.env.company
        ws.merge_cells("A1:T1")
        _set(ws["A1"], company.name or "", font=bold_font, align=left, border_on=False)
        ws.merge_cells("A2:T2")
        _set(ws["A2"], _("Địa chỉ: %s") % (company.street or ""), align=left, border_on=False)
        ws.merge_cells("A4:T4")
        _set(
            ws["A4"],
            _("BẢNG THANH TOÁN LƯƠNG NGOÀI GIỜ THÁNG %s NĂM %s") % (self.payroll_period, self.payroll_year),
            font=title_font,
            align=center,
            border_on=False,
        )
        ws.merge_cells("A5:T5")
        _set(ws["A5"], self.department_id.name if self.department_id else "", font=subtitle_font, align=center, border_on=False)

        start_row = 7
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
            ("O", "Q", _("LƯƠNG NGOÀI GIỜ")),
            ("R", "R", _("TỔNG THỰC NHẬN")),
            ("S", "S", _("SỐ TK VIETIN BANK")),
            ("T", "T", _("GHI CHÚ")),
        ]
        for col_start, col_end, label in headers_lvl1:
            if col_start == col_end:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+2}")
            else:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row}")
            _set(ws[f"{col_start}{start_row}"], label, font=header_font, fill=header_fill, align=center)

        for col, label in (("C", _("Ngày thường")), ("D", _("Ngày nghỉ")), ("E", _("Ngày lễ"))):
            ws.merge_cells(f"{col}{start_row+1}:{col}{start_row+2}")
            _set(ws[f"{col}{start_row+1}"], label, font=header_font, fill=header_fill, align=center)

        for col, label in (("O", _("Ngày thường")), ("P", _("Ngày nghỉ")), ("Q", _("Ngày lễ"))):
            ws.merge_cells(f"{col}{start_row+1}:{col}{start_row+2}")
            _set(ws[f"{col}{start_row+1}"], label, font=header_font, fill=header_fill, align=center)

        for r in range(start_row, start_row + 3):
            for c in range(1, 21):
                ws.cell(row=r, column=c).border = border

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

        _set(ws.cell(row=row_idx, column=1), _("TỔNG CỘNG"), font=bold_font, align=center)
        ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=2)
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
        for col in [10, 11, 12, 13, 14, 19, 20]:
            _set(ws.cell(row=row_idx, column=col), border_on=True)

        widths = {
            1: 5,
            2: 22,
            3: 10,
            4: 10,
            5: 10,
            6: 10,
            7: 14,
            8: 16,
            9: 14,
            10: 7,
            11: 12,
            12: 7,   # M1
            13: 7,   # M2
            14: 7,   # M3
            15: 16,  # Amount NT
            16: 16,  # Amount NN
            17: 16,  # Amount LE
            18: 16,  # Total received
            19: 18,  # Bank
            20: 14,  # Note
        }
        for col_idx, w in widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = w

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f"Bang_thanh_toan_ngoai_gio_{self.payroll_period}_{self.payroll_year}.xlsx"
        self.write({"file": base64.b64encode(output.read()), "filename": filename})

        return {
            "type": "ir.actions.act_window",
            "name": _("Xuất Excel ngoài giờ"),
            "res_model": "export.ot.m.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "new",
        }


