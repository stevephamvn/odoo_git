import base64
import io

import xlrd
import openpyxl
from openpyxl.styles import Alignment, Font

from odoo import models, fields, _
from odoo.exceptions import UserError


class OtImportWizard(models.TransientModel):
    _name = "ot.import.wizard"
    _description = "Import OT Excel"

    file = fields.Binary(required=False)
    filename = fields.Char()
    template_file = fields.Binary(readonly=True)
    template_filename = fields.Char(readonly=True)

    def action_import(self):
        if not self.file:
            raise UserError(_("Vui lòng chọn file cần import."))
        data = base64.b64decode(self.file)
        workbook = xlrd.open_workbook(file_contents=data)
        sheet = workbook.sheet_by_index(0)

        ot_model = self.env["hr.overtime"]
        for row in range(1, sheet.nrows):
            employee_id = int(sheet.cell(row, 0).value) if sheet.cell(row, 0).value else False
            payroll_period = str(sheet.cell(row, 1).value).zfill(2)
            payroll_year = str(int(sheet.cell(row, 2).value))
            hours = float(sheet.cell(row, 3).value or 0.0)
            ot_code = str(sheet.cell(row, 4).value).strip()

            detail = False
            if ot_code:
                detail = self.env["xxbrc.category.detail"].search([("code", "=", ot_code)], limit=1)

            ot_model.create({
                "employee_id": employee_id,
                "payroll_period": payroll_period,
                "payroll_year": payroll_year,
                "hours": hours,
                "ot_category_detail_id": detail.id if detail else False,
            })

    def action_download_template(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Import_OT"

        header_font = Font(bold=True)
        center = Alignment(horizontal="center", vertical="center")

        headers = ["employee_id", "payroll_period", "payroll_year", "hours", "ot_code"]
        descriptions = [
            _("ID nhân viên (numeric)"),
            _("Tháng OT (01-12)"),
            _("Năm (4 số)"),
            _("Số giờ OT"),
            _("Mã loại OT (theo sheet OT_type)"),
        ]

        for col, (head, desc) in enumerate(zip(headers, descriptions), start=1):
            cell_h = ws.cell(row=1, column=col, value=head)
            cell_h.font = header_font
            cell_h.alignment = center
            ws.cell(row=2, column=col, value=desc)

        ws_type = wb.create_sheet("OT_type")
        ws_type.append(["code", "name", "group"])
        for cell in ws_type[1]:
            cell.font = header_font
            cell.alignment = center

        header_codes = ["LIST_LUONG_KHOAN_CA", "LIST_OT_M"]
        header_group = {"LIST_LUONG_KHOAN_CA": "he_so_gio", "LIST_OT_M": "he_so_m"}
        headers_rec = self.env["xxbrc.category.header"].search([("code", "in", header_codes)])
        for h in headers_rec:
            group = header_group.get(h.code, "")
            for d in h.detail_ids:
                ws_type.append([d.code, d.name, group])

        # set widths
        for ws_cur in (ws, ws_type):
            for col_cells in ws_cur.columns:
                length = max(len(str(cell.value or "")) for cell in col_cells) + 2
                ws_cur.column_dimensions[col_cells[0].column_letter].width = length

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        self.template_file = base64.b64encode(output.read())
        self.template_filename = "Import_OT_Template.xlsx"

        return {
            "type": "ir.actions.act_window",
            "name": _("Import OT"),
            "res_model": "ot.import.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "new",
        }
