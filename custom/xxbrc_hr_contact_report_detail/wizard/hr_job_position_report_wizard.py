# -*- coding: utf-8 -*-
"""
Wizard xuất báo cáo thống kê theo chức danh ra Excel
"""
from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import io


class HrJobPositionReportWizard(models.TransientModel):
    """Wizard để xuất báo cáo thống kê theo chức danh"""
    _name = 'hr.job.position.report.wizard'
    _description = 'Wizard Báo cáo Thống kê theo Chức danh'

    department_ids = fields.Many2many(
        'hr.department',
        string="Bộ phận",
        help="Chọn bộ phận để lọc, để trống sẽ lấy tất cả"
    )
    job_ids = fields.Many2many(
        'hr.job',
        string="Chức danh",
        help="Chọn chức danh để lọc, để trống sẽ lấy tất cả"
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
        if self.job_ids:
            domain.append(('job_id', 'in', self.job_ids.ids))
        if not self.include_inactive:
            domain.append(('active', '=', True))

        employees = self.env['hr.employee'].search(domain, order='department_id, job_id, name')

        if not employees:
            raise UserError("Không tìm thấy nhân viên nào phù hợp với điều kiện lọc.")

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Thống kê Chức danh"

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

        # Tiêu đề công ty
        ws.merge_cells('A1:D1')
        ws['A1'] = "CÔNG TY TNHH TRUYỀN HÌNH CÁP SÀI GÒN TOURIST"
        ws['A1'].font = Font(name=font_name, bold=False, size=11)
        ws['A1'].alignment = left_align

        ws.merge_cells('A2:D2')
        ws['A2'] = "31-33 Đinh Công Tráng, P. Tân Định, Q.1. TP. Hồ Chí Minh"
        ws['A2'].font = Font(name=font_name, bold=False, size=11)
        ws['A2'].alignment = left_align

        # Tiêu đề báo cáo
        ws.merge_cells('A3:J3')
        ws['A3'] = "BÁO CÁO THỐNG KÊ THEO CHỨC DANH"
        ws['A3'].font = Font(name=font_name, bold=True, size=16)
        ws['A3'].alignment = center_align

        ws.merge_cells('A4:J4')
        ws['A4'] = f"Ngày báo cáo: {self.date_report.strftime('%d/%m/%Y')}"
        ws['A4'].font = Font(name=font_name, size=11)
        ws['A4'].alignment = center_align

        # Header
        headers = [
            'STT',
            'Mã bộ phận',
            'Tên bộ phận',
            'Mã nhân viên',
            'Họ và tên',
            'Chức danh chuyên môn',
            'Giới tính',
            'Ngày sinh',
            'Bằng cấp chuyên môn',
            'Ghi chú',
        ]

        header_row = 6
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = thin_border

        # Độ rộng cột
        col_widths = [6, 12, 25, 15, 30, 25, 10, 15, 25, 20]
        for i, width in enumerate(col_widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width

        # Dữ liệu
        row = header_row + 1
        for idx, emp in enumerate(employees, 1):
            gender_map = {'male': 'Nam', 'female': 'Nữ', 'other': 'Khác'}
            gender_display = gender_map.get(emp.gender, '')

            dept_code = ''
            if emp.department_id:
                dept_code = getattr(emp.department_id, 'x_department_code', '') or ''

            emp_code = getattr(emp, 'x_manhanvien', '') or getattr(emp, 'barcode', '') or ''

            # Lấy bằng cấp chuyên môn (certificate)
            certificate_display = ''
            if hasattr(emp, 'certificate') and emp.certificate:
                certificate_selection = emp._fields.get('certificate')
                if certificate_selection:
                    selection_list = certificate_selection.selection
                    if callable(selection_list):
                        selection_list = selection_list(emp)
                    certificate_display = dict(selection_list).get(emp.certificate, '')

            data = [
                idx,
                dept_code,
                emp.department_id.name if emp.department_id else '',
                emp_code,
                emp.name,
                emp.job_id.name if emp.job_id else '',
                gender_display,
                emp.birthday.strftime('%d/%m/%Y') if emp.birthday else '',
                certificate_display,
                '',
            ]

            for col, value in enumerate(data, 1):
                cell = ws.cell(row=row, column=col, value=value)
                cell.font = normal_font
                cell.border = thin_border
                if col in [1, 7]:
                    cell.alignment = center_align
                else:
                    cell.alignment = left_align

            row += 1

        # Tổng số
        total_cell = ws.cell(row=row + 1, column=1, value=f"Tổng số nhân viên: {len(employees)}")
        total_cell.font = Font(name=font_name, bold=True, size=11)
        ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=3)

        # Xuất file
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"Bao_cao_chuc_danh_{self.date_report.strftime('%Y%m%d')}.xlsx"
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
