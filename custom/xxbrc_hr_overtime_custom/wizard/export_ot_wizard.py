import base64
import io
import calendar
import logging
from datetime import date

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ExportOtWizard(models.TransientModel):
    _name = "export.ot.wizard"
    _description = "Xuất lương trực sang Excel"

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
        string="Kỳ trực",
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
        domain="[('overtime_calc_type', '=', 'he_so_gio')]",
    )
    file = fields.Binary(string="File Excel", readonly=True)
    filename = fields.Char(string="Tên file", readonly=True)

    # ------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------
    def _get_salary_tc_map(self, employee_ids):
        """Lấy lương TC từ hr.payslip_line của kỳ lương đã chọn."""
        if not employee_ids:
            return {}

        month = int(self.payroll_period)
        year = int(self.payroll_year)
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        # Ưu tiên phiếu lương đã khóa (done); nếu không có thì lấy tất cả trong kỳ.
        # Điều kiện overlap tháng: date_from <= end_date AND date_to >= start_date
        payslip_domain = [
            ("employee_id", "in", employee_ids),
            ("date_from", "<=", end_date),
            ("date_to", ">=", start_date),
        ]
        payslips = self.env["hr.payslip"].search(payslip_domain + [("state", "=", "done")])
        if not payslips:
            payslips = self.env["hr.payslip"].search(payslip_domain)
        if not payslips:
            _logger.info(
                "[OT XLSX] No payslips found. employees=%s, domain=%s, period=%s/%s",
                employee_ids,
                payslip_domain,
                self.payroll_period,
                self.payroll_year,
            )
            return {}

        # Cộng theo từng payslip, tránh phụ thuộc employee_id trên line (có thể không lưu)
        result = {}
        for slip in payslips:
            emp_id = slip.employee_id.id
            # Dòng lương mã LDBHXH, lấy total (đã nhân số lượng/tỷ lệ)
            total = sum(
                slip.line_ids.filtered(lambda l: l.code == "LDBHXH").mapped("total")
            )
            result[emp_id] = result.get(emp_id, 0.0) + total

        _logger.info(
            "[OT XLSX] Payslips found: %s | Salary TC map: %s",
            payslips.ids,
            result,
        )
        return result

    def _get_productivity_allowance_map(self, employee_ids):
        """Lấy map phụ cấp năng suất từ work.support.rate theo employee_id và tháng/năm."""
        if not employee_ids:
            return {}
        month = int(self.payroll_period)
        year = int(self.payroll_year)
        start_date = date(year, month, 1)
        end_date = date(year, month, calendar.monthrange(year, month)[1])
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

    def _aggregate_by_employee(self, records):
        """Group OT theo nhân viên + loại ca để dựng bảng giống file mẫu."""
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
            # Lấy hệ số K từ hợp đồng hiện tại của nhân viên; nếu trống thì mặc định 1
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
            else:
                # Nếu các bản ghi khác có k_factor khác, ưu tiên giá trị khác 0/None
                if k_factor:
                    employees[emp_key]["k_factor"] = k_factor

            code = (rec.ot_category_detail_id and rec.ot_category_detail_id.code) or (rec.ot_type_id and rec.ot_type_id.code) or ""
            if code in code_map:
                hour_key, amount_key = code_map[code]
                employees[emp_key][hour_key] += rec.hours or 0.0
                employees[emp_key][amount_key] += rec.amount or 0.0
            else:
                # Loại khác (nếu có) được gom vào nhóm lễ cho an toàn
                employees[emp_key]["hours_le"] += rec.hours or 0.0
                employees[emp_key]["amount_le"] += rec.amount or 0.0

        # Map lương TC từ bảng lương
        salary_tc_map = self._get_salary_tc_map(list(employees.keys()))
        # Map phụ cấp năng suất từ work.support.rate
        productivity_allowance_map = self._get_productivity_allowance_map(list(employees.keys()))

        # Tính tổng giờ/tiền & các cột phụ
        data = []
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
                    # Lương TC lấy từ payslip_line kỳ tương ứng
                    "salary_ot": salary_tc,
                    # Phụ cấp năng suất từ work.support.rate
                    "productivity_allowance": productivity_allowance,
                    # Tổng lương = lương TC + phụ cấp (theo mẫu)
                    "total_salary": salary_tc + productivity_allowance,
                    # Tỷ lệ hoàn thành, M: mặc định 1 / 100% để bám theo form mẫu
                    "completion_rate": 1.0,
                    "m_factor": 1.0,
                    # Lương khoán thực nhận theo nhóm
                    "amount_nt_only": amount_nt,
                    "amount_nn_only": amount_nn,
                    "amount_le_only": amount_le,
                    "total_received": amount_nt + amount_nn + amount_le,
                }
            )
            data.append(emp_dict)

        # Sắp xếp theo tên nhân viên cho ổn định
        data.sort(key=lambda d: d["employee"].name or "")
        return data

    # ------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------
    def _build_workbook(self, dataset, filename):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = _("OT")

        # Styles
        border = Border(
            left=Side(style="thin", color="9E9E9E"),
            right=Side(style="thin", color="9E9E9E"),
            top=Side(style="thin", color="9E9E9E"),
            bottom=Side(style="thin", color="9E9E9E"),
        )
        header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        title_font = Font(name="Times New Roman", size=16, bold=True)
        subtitle_font = Font(name="Times New Roman", size=14, bold=True)
        bold_font = Font(name="Times New Roman", bold=True)
        normal_font = Font(name="Times New Roman")
        header_font = Font(name="Times New Roman", bold=True)
        body_font = Font(name="Times New Roman")
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        right = Alignment(horizontal="right", vertical="center")
        left = Alignment(horizontal="left", vertical="center")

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

        # ------------------------------------------------------------------
        # Header info
        # ------------------------------------------------------------------
        company = self.env.company
        title = _("BẢNG THANH TOÁN LƯƠNG KHOÁN TRỰC THÁNG %s NĂM %s") % (
            self.payroll_period,
            self.payroll_year,
        )
        # Điền tên phòng ban đơn vị chọn xuất excel, nếu không có thì để chuỗi rỗng
        subtitle = self.department_id.name if self.department_id else ""

        ws.merge_cells("A1:AB1")
        _set(ws["A1"], company.name or "", font=bold_font, align=left, border_on=False)

        ws.merge_cells("A2:AB2")
        _set(ws["A2"], _("Địa chỉ: %s") % (company.street or ""), font=normal_font, align=left, border_on=False)

        ws.merge_cells("A4:AB4")
        _set(ws["A4"], title, font=title_font, align=center, border_on=False)
        ws.merge_cells("A5:AB5")
        _set(ws["A5"], subtitle, font=subtitle_font, align=center, border_on=False)

        start_row = 7

        # ------------------------------------------------------------------
        # Table header with merged cells (3 header rows)
        # ------------------------------------------------------------------
        # Main level
        headers_lvl1 = [
            ("A", "A", "STT"),
            ("B", "B", _("HỌ VÀ TÊN")),
            ("C", "I", _("CÔNG LÀM THÊM")),
            ("J", "J", _("TỔNG GIỜ")),
            ("K", "K", _("LƯƠNG TC")),
            ("L", "L", _("PHỤ CẤP NĂNG SUẤT")),
            ("M", "M", _("TỔNG LƯƠNG")),
            ("N", "N", "K"),
            ("O", "O", _("TỶ LỆ HOÀN THÀNH")),
            ("P", "P", "M"),
            # Cột Q đến V: show luôn 6 loại như hình
            ("Q", "Q", _("Ca 1  Mức khoán ngày thường (5 giờ/ buổi)")),
            ("R", "R", _("Ca 1  Mức khoán ngày nghỉ (5 giờ/ buổi)")),
            ("S", "S", _("Ca 2  Mức khoán ngày thường (9,5 giờ/ buổi)")),
            ("T", "T", _("Ca 2  Mức khoán ngày thường (14,5 giờ/ buổi)")),
            ("U", "U", _("Ca 2  Mức khoán ngày nghỉ (9,5 giờ/ buổi)")),
            ("V", "V", _("Ca 2  Mức khoán ngày nghỉ (14,5 giờ/ buổi)")),
            ("W", "Y", _("LƯƠNG KHOÁN THỰC NHẬN")),
            ("Z", "Z", _("TỔNG THỰC NHẬN")),
            ("AA", "AA", _("SỐ TK VIETINBANK")),
            ("AB", "AB", _("GHI CHÚ")),
        ]
        for col_start, col_end, label in headers_lvl1:
            ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+2}" if col_start == col_end else f"{col_start}{start_row}:{col_end}{start_row}")
            cell = ws[f"{col_start}{start_row}"]
            _set(cell, label, font=header_font, fill=header_fill, align=center)

        # Level 2 for OT hours
        ws.merge_cells(f"C{start_row+1}:E{start_row+1}")
        ws.merge_cells(f"F{start_row+1}:H{start_row+1}")
        ws.merge_cells(f"I{start_row+1}:I{start_row+2}")
        _set(ws[f"C{start_row+1}"], _("Ngày thường"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"F{start_row+1}"], _("Ngày nghỉ"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"I{start_row+1}"], _("Ngày lễ"), font=header_font, fill=header_fill, align=center)

        # Level 3 for OT hours detail
        hour_headers = [
            ("C", _("Ca 1 (5g)")),
            ("D", _("Ca 2 (9,5g)")),
            ("E", _("Ca 2 (14,5g)")),
            ("F", _("Ca 1 (5g)")),
            ("G", _("Ca 2 (9,5g)")),
            ("H", _("Ca 2 (14,5g)")),
        ]
        for col, label in hour_headers:
            _set(ws[f"{col}{start_row+2}"], label, font=header_font, fill=header_fill, align=center)

        # Level 2 for income (thực nhận)
        ws.merge_cells(f"W{start_row+1}:W{start_row+2}")
        ws.merge_cells(f"X{start_row+1}:X{start_row+2}")
        ws.merge_cells(f"Y{start_row+1}:Y{start_row+2}")
        _set(ws[f"W{start_row+1}"], _("Ngày thường"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"X{start_row+1}"], _("Ngày nghỉ"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"Y{start_row+1}"], _("Ngày lễ"), font=header_font, fill=header_fill, align=center)

        # Level 3 for rate columns (single row)
        # rate_headers = [
        #     ("Q", _("NT Ca1 (5g)")),
        #     ("R", _("NT Ca2 (9,5g)")),
        #     ("S", _("NT Ca2 (14,5g)")),
        #     ("T", _("NN Ca1 (5g)")),
        #     ("U", _("NN Ca2 (9,5g)")),
        #     ("V", _("NN Ca2 (14,5g)")),
        # ]
        # for col, label in rate_headers:
        #     _set(ws[f"{col}{start_row+2}"], label, font=header_font, fill=header_fill, align=center)

        # Bôi border cho toàn bộ vùng header (hàng 7-9, cột A-AB)
        for r in range(start_row, start_row + 3):
            for c in range(1, 29):
                ws.cell(row=r, column=c).border = border

        # ------------------------------------------------------------------
        # Body
        # ------------------------------------------------------------------
        currency_fmt = "#,##0"
        row_idx = start_row + 3
        rate_values = {
            "nt_ca1": 110000,
            "nt_ca2_95": 210000,
            "nt_ca2_145": 210000,
            "nn_ca1": 130000,
            "nn_ca2_95": 260000,
            "nn_ca2_145": 260000,
        }
        for idx, item in enumerate(dataset, start=1):
            emp = item["employee"]
            ws.cell(row=row_idx, column=1, value=idx)
            ws.cell(row=row_idx, column=2, value=emp.name or "")
            ws.cell(row=row_idx, column=3, value=item["hours_nt_ca1"])
            ws.cell(row=row_idx, column=4, value=item["hours_nt_ca2_95"])
            ws.cell(row=row_idx, column=5, value=item["hours_nt_ca2_145"])
            ws.cell(row=row_idx, column=6, value=item["hours_nn_ca1"])
            ws.cell(row=row_idx, column=7, value=item["hours_nn_ca2_95"])
            ws.cell(row=row_idx, column=8, value=item["hours_nn_ca2_145"])
            ws.cell(row=row_idx, column=9, value=item["hours_le"])
            ws.cell(row=row_idx, column=10, value=item["total_hours"])
            ws.cell(row=row_idx, column=11, value=item["salary_ot"])
            ws.cell(row=row_idx, column=12, value=item["productivity_allowance"])
            ws.cell(row=row_idx, column=13, value=item["total_salary"])
            ws.cell(row=row_idx, column=14, value=item["k_factor"])
            ws.cell(row=row_idx, column=15, value=item["completion_rate"])
            ws.cell(row=row_idx, column=16, value=item["m_factor"])
            # Định mức tiền/ca
            ws.cell(row=row_idx, column=17, value=rate_values["nt_ca1"])
            ws.cell(row=row_idx, column=18, value=rate_values["nn_ca1"])
            ws.cell(row=row_idx, column=19, value=rate_values["nt_ca2_95"])
            ws.cell(row=row_idx, column=20, value=rate_values["nt_ca2_145"])
            ws.cell(row=row_idx, column=21, value=rate_values["nn_ca2_95"])
            ws.cell(row=row_idx, column=22, value=rate_values["nn_ca2_145"])
            # Lương khoán thực nhận
            ws.cell(row=row_idx, column=23, value=item["amount_nt_only"])
            ws.cell(row=row_idx, column=24, value=item["amount_nn_only"])
            ws.cell(row=row_idx, column=25, value=item["amount_le_only"])
            ws.cell(row=row_idx, column=26, value=item["total_received"])
            ws.cell(row=row_idx, column=27, value=getattr(emp.bank_account_id, "acc_number", "") or "")
            ws.cell(row=row_idx, column=28, value="")

            # Apply styles
            for col in range(1, 29):
                cell = ws.cell(row=row_idx, column=col)
                cell.font = body_font
                cell.alignment = center if col in (1, 3, 4, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 19, 20, 21, 22) else left
                cell.border = border
                if col in (11, 12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26):
                    cell.number_format = currency_fmt
                    cell.alignment = right

            row_idx += 1

        # ------------------------------------------------------------------
        # Totals row
        # ------------------------------------------------------------------
        _set(ws.cell(row=row_idx, column=1), _("TỔNG CỘNG"), font=bold_font, align=center)
        ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=2)
        numeric_cols = [c for c in range(3, 27) if c not in (14, 15, 16,17, 18, 19, 20, 21, 22)]
        for col in numeric_cols:
            col_letter = get_column_letter(col)
            formula = f"=SUM({col_letter}{start_row+3}:{col_letter}{row_idx-1})"
            cell = ws.cell(row=row_idx, column=col)
            _set(
                cell,
                formula,
                font=bold_font,
                align=right if col in ( 23, 24, 25, 26) else center,
                num_format=currency_fmt if col in ( 23, 24, 25, 26) else None,
            )

        # Keep borders for non-numeric summary cols
        for col in (14, 15, 16, 17, 18, 19, 20, 21, 22, 27, 28):
            _set(ws.cell(row=row_idx, column=col), border_on=True)

        # ------------------------------------------------------------------
        # Column widths
        # ------------------------------------------------------------------
        widths = {
            1: 5,
            2: 22,
            3: 10,
            4: 10,
            5: 10,
            6: 10,
            7: 10,
            8: 10,
            9: 10,
            10: 11,
            11: 14,
            12: 16,
            13: 14,
            14: 7,
            15: 12,
            16: 7,
            17: 14,  # Ca 1 - mức khoán ngày thường (5h)
            18: 14,  # Ca 1 - mức khoán ngày nghỉ (5h)
            19: 14,  # Ca 2 - mức khoán ngày thường (9.5h)
            20: 14,  # Ca 2 - mức khoán ngày thường (14.5h)
            21: 14,  # NN Ca2 9.5
            22: 14,  # NN Ca2 14.5
            23: 16,
            24: 16,
            25: 16,
            26: 16,
            27: 18,
            28: 14,
        }
        for col_idx, width in widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = width

        # Save to binary
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        self.write(
            {
                "file": base64.b64encode(output.read()),
                "filename": filename,
            }
        )

        return {
            "type": "ir.actions.act_window",
            "name": f"Bảng thanh toán lương khoán trực - Tháng {self.payroll_period}/{self.payroll_year}",
            "res_model": "export.ot.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "new",
        }

    def action_export(self):
        self.ensure_one()
        domain = [
            ("payroll_period", "=", self.payroll_period),
            ("payroll_year", "=", self.payroll_year),
        ]
        if self.department_id:
            domain.append(("department_id", "=", self.department_id.id))

        records = self.env["hr.overtime"].search(domain)
        if not records:
            raise UserError(_("Không có dữ liệu OT cho kỳ đã chọn."))

        dataset = self._aggregate_by_employee(records)
        filename = f"Bang_luong_khoan_truc_{self.payroll_period}_{self.payroll_year}.xlsx"
        return self._build_workbook(dataset, filename)

    def action_export_template(self):
        """Xuất file mẫu trống để người dùng nắm bố cục."""
        self.ensure_one()
        dataset = []  # không có dữ liệu, chỉ lấy header + dòng tổng cộng
        filename = f"Template_Bang_luong_khoan_truc_{self.payroll_period}_{self.payroll_year}.xlsx"
        return self._build_workbook(dataset, filename)

    def action_download(self):
        # File đã có sẵn trên form -> chỉ đóng wizard
        return {"type": "ir.actions.act_window_close"}

