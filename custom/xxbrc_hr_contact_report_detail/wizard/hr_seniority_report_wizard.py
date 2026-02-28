# -*- coding: utf-8 -*-
"""
Wizard xuất báo cáo thâm niên công tác ra Excel
"""
from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import io
from dateutil.relativedelta import relativedelta


class HrSeniorityReportWizard(models.TransientModel):
    """Wizard để xuất báo cáo thâm niên công tác"""
    _name = 'hr.seniority.report.wizard'
    _description = 'Wizard Báo cáo Thâm niên Công tác'

    department_ids = fields.Many2many(
        'hr.department',
        string="Bộ phận",
        help="Chọn bộ phận để lọc, để trống sẽ lấy tất cả"
    )
    date_report = fields.Date(
        string="Ngày báo cáo",
        default=fields.Date.today,
        required=True,
    )
    include_inactive = fields.Boolean(
        string="Bao gồm nhân viên nghỉ việc",
        default=False,
    )

    def action_export_excel(self):
        """Xuất báo cáo ra file Excel"""
        self.ensure_one()
        
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
        except ImportError:
            raise UserError("Vui lòng cài đặt thư viện openpyxl: pip install openpyxl")

        domain = []
        if self.department_ids:
            domain.append(('department_id', 'in', self.department_ids.ids))
        if not self.include_inactive:
            domain.append(('active', '=', True))

        employees = self.env['hr.employee'].search(domain, order='department_id, name')

        if not employees:
            raise UserError("Không tìm thấy nhân viên nào phù hợp với điều kiện lọc.")

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Báo cáo Thâm niên"

        header_font = Font(bold=True, size=12)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font_white = Font(bold=True, size=11, color="FFFFFF")
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        ws.merge_cells('A1:L1')
        ws['A1'] = "BÁO CÁO THÂM NIÊN CÔNG TÁC"
        ws['A1'].font = Font(bold=True, size=16)
        ws['A1'].alignment = center_align

        ws.merge_cells('A2:L2')
        ws['A2'] = f"Ngày báo cáo: {self.date_report.strftime('%d/%m/%Y')}"
        ws['A2'].alignment = center_align

        headers = [
            'STT',
            'Mã bộ phận',
            'Tên bộ phận',
            'Mã nhân viên',
            'Họ và tên',
            'Chức danh chuyên môn',
            'Giới tính',
            'Ngày sinh',
            'Thâm niên (Năm)',
            'Thâm niên (Tháng)',
            'Thâm niên (Ngày)',
            'Ghi chú',
        ]

        header_row = 4
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col, value=header)
            cell.font = header_font_white
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = thin_border

        col_widths = [6, 12, 25, 15, 30, 25, 10, 15, 12, 12, 12, 20]
        for i, width in enumerate(col_widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width

        report_date = self.date_report
        row = header_row + 1
        for idx, emp in enumerate(employees, 1):
            start_date = emp.first_contract_date
            if start_date:
                delta = relativedelta(report_date, start_date)
                years = delta.years
                months = delta.months
                days = delta.days
            else:
                years = months = days = 0

            gender_map = {'male': 'Nam', 'female': 'Nữ', 'other': 'Khác'}
            gender_display = gender_map.get(emp.gender, '')

            dept_code = ''
            if emp.department_id:
                dept_code = getattr(emp.department_id, 'code', '') or ''

            emp_code = getattr(emp, 'x_manhanvien', '') or getattr(emp, 'barcode', '') or ''

            data = [
                idx,
                dept_code,
                emp.department_id.name if emp.department_id else '',
                emp_code,
                emp.name,
                emp.job_id.name if emp.job_id else '',
                gender_display,
                emp.birthday.strftime('%d/%m/%Y') if emp.birthday else '',
                years,
                months,
                days,
                '',
            ]

            for col, value in enumerate(data, 1):
                cell = ws.cell(row=row, column=col, value=value)
                cell.border = thin_border
                if col in [1, 7, 9, 10, 11]:
                    cell.alignment = center_align
                else:
                    cell.alignment = left_align

            row += 1

        ws.cell(row=row + 1, column=1, value=f"Tổng số nhân viên: {len(employees)}")
        ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=3)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"Bao_cao_tham_nien_{self.date_report.strftime('%Y%m%d')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
