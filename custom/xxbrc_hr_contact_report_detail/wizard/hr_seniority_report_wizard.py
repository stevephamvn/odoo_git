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

        # Font Times New Roman cho toàn bộ file
        font_name = 'Times New Roman'
        header_font = Font(name=font_name, bold=True, size=12)
        header_fill = PatternFill(start_color="FFFFF0", end_color="FFFFF0", fill_type="solid")
        normal_font = Font(name=font_name, size=11)
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        ws.merge_cells('A1:D1')
        ws['A1'] = "CÔNG TY TNHH TRUYỀN HÌNH CÁP SÀI GÒN TOURIST"
        ws['A1'].font = Font(name=font_name, bold=False, size=11)
        ws['A1'].alignment = left_align

        ws.merge_cells('A2:D2')
        ws['A2'] = "31-33 Đinh Công Tráng, P. Tân Định, Q.1. TP. Hồ Chí Minh"
        ws['A2'].font = Font(name=font_name, bold=False, size=11)
        ws['A2'].alignment = left_align

        ws.merge_cells('A3:L3')
        ws['A3'] = "BÁO CÁO THÂM NIÊN CÔNG TÁC"
        ws['A3'].font = Font(name=font_name, bold=True, size=16)
        ws['A3'].alignment = center_align

        ws.merge_cells('A4:L4')
        ws['A4'] = f"Ngày báo cáo: {self.date_report.strftime('%d/%m/%Y')}"
        ws['A4'].font = Font(name=font_name, size=11)
        ws['A4'].alignment = center_align

        # Header dòng 1 (các cột merge 2 dòng, trừ Thâm niên)
        headers_row1 = [
            'STT',
            'Mã bộ phận',
            'Tên bộ phận',
            'Mã nhân viên',
            'Họ và tên',
            'Chức danh chuyên môn',
            'Giới tính',
            'Ngày sinh',
            'Thâm niên',  # Sẽ merge 3 cột
            'Ghi chú',
        ]
        
        # Header dòng 2 (chỉ có các cột con của Thâm niên)
        headers_row2_seniority = ['Năm', 'Tháng', 'Ngày']

        header_row1 = 6
        header_row2 = 7
        
        # Cột 1-8: STT đến Ngày sinh - merge 2 dòng
        for col in range(1, 9):
            ws.merge_cells(start_row=header_row1, start_column=col, end_row=header_row2, end_column=col)
            cell = ws.cell(row=header_row1, column=col, value=headers_row1[col - 1])
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = thin_border
            # Border cho ô merge phía dưới
            ws.cell(row=header_row2, column=col).border = thin_border
        
        # Cột 9-11: Thâm niên - merge 3 cột trên dòng 1
        ws.merge_cells(start_row=header_row1, start_column=9, end_row=header_row1, end_column=11)
        cell = ws.cell(row=header_row1, column=9, value='Thâm niên')
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        ws.cell(row=header_row1, column=10).border = thin_border
        ws.cell(row=header_row1, column=11).border = thin_border
        
        # Dòng 2: Năm, Tháng, Ngày
        for idx, sub_header in enumerate(headers_row2_seniority):
            cell = ws.cell(row=header_row2, column=9 + idx, value=sub_header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = thin_border
        
        # Cột 12: Ghi chú - merge 2 dòng
        ws.merge_cells(start_row=header_row1, start_column=12, end_row=header_row2, end_column=12)
        cell = ws.cell(row=header_row1, column=12, value='Ghi chú')
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        ws.cell(row=header_row2, column=12).border = thin_border

        col_widths = [6, 12, 25, 15, 30, 25, 10, 15, 8, 8, 8, 20]
        for i, width in enumerate(col_widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width

        report_date = self.date_report
        row = header_row2 + 1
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
                dept_code = getattr(emp.department_id, 'x_department_code', '') or ''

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
                cell.font = normal_font
                cell.border = thin_border
                if col in [1, 7, 9, 10, 11]:
                    cell.alignment = center_align
                else:
                    cell.alignment = left_align

            row += 1

        total_cell = ws.cell(row=row + 1, column=1, value=f"Tổng số nhân viên: {len(employees)}")
        total_cell.font = Font(name=font_name, bold=True, size=11)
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
