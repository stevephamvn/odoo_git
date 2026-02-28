# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import xlsxwriter
import io
import base64
from datetime import date


class HrDependentReportWizard(models.TransientModel):
    """Wizard để xuất báo cáo người phụ thuộc"""
    _name = 'hr.dependent.report.wizard'
    _description = 'Báo cáo Người phụ thuộc'

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        domain="[('company_id', '=', company_id)]"
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        domain="[('company_id', '=', company_id), ('department_id', '=', department_id)]"
    )
    report_date = fields.Date(
        string='Ngày báo cáo',
        default=fields.Date.today,
    )
    only_active = fields.Boolean(
        string='Chỉ người phụ thuộc đang giảm trừ',
        default=True,
        help='Chỉ lấy người phụ thuộc có is_active = True'
    )
    
    # Output file
    report_file = fields.Binary(string='File báo cáo', readonly=True)
    report_filename = fields.Char(string='Tên file', readonly=True)

    def action_export_report(self):
        """Xuất báo cáo Excel người phụ thuộc"""
        self.ensure_one()
        
        # Tìm các nhân viên theo bộ lọc
        domain = [('active', '=', True)]
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        if self.department_id:
            domain.append(('department_id', '=', self.department_id.id))
        if self.employee_id:
            domain.append(('id', '=', self.employee_id.id))
        
        employees = self.env['hr.employee'].search(domain, order='department_id, name')
        
        # Tạo Excel
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Người phụ thuộc')
        
        # Định dạng
        title_format = workbook.add_format({
            'bold': True,
            'align': 'left',
            'valign': 'vcenter',
            'font_size': 11,
        })
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D9E1F2',
            'border': 1,
            'text_wrap': True,
        })
        cell_format = workbook.add_format({
            'align': 'left',
            'valign': 'vcenter',
            'border': 1,
        })
        cell_center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
        })
        date_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'num_format': 'dd/mm/yyyy',
        })
        month_year_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'num_format': 'mm/yyyy',
        })
        
        # Thiết lập độ rộng cột
        worksheet.set_column('A:A', 5)   # STT
        worksheet.set_column('B:B', 25)  # Họ và tên người phụ thuộc
        worksheet.set_column('C:C', 12)  # Ngày sinh
        worksheet.set_column('D:D', 15)  # Mã số thuế
        worksheet.set_column('E:E', 12)  # Quốc tịch
        worksheet.set_column('F:F', 18)  # Số CMND/CCCD/Hộ chiếu
        worksheet.set_column('G:G', 18)  # Quan hệ với người nộp thuế
        worksheet.set_column('H:H', 18)  # Thời điểm bắt đầu
        worksheet.set_column('I:I', 18)  # Thời điểm kết thúc
        
        # Tiêu đề
        worksheet.write(0, 0, '6. Thông tin về người phụ thuộc và thông tin đăng ký giảm trừ gia cảnh như sau:', title_format)
        worksheet.write(1, 0, 'I. Người phụ thuộc đã có MST hoặc chưa có mã số thuế nhưng có CMND/CCCD/Hộ chiếu', title_format)
        
        # Header - Row 3
        row = 3
        headers = [
            ('STT', 'STT'),
            ('Họ và tên\nngười phụ\nthuộc', 'Họ và tên người phụ thuộc'),
            ('Ngày\nsinh', 'Ngày sinh'),
            ('Mã số thuế (nếu\ncó)', 'Mã số thuế'),
            ('Quốc tịch', 'Quốc tịch'),
            ('Số\nCMND/CCCD/Hộ\nchiếu', 'Số CMND/CCCD/Hộ chiếu'),
            ('Quan hệ\nvới người\nnộp thuế', 'Quan hệ với người nộp thuế'),
            ('Thời điểm bắt\nđầu tính giảm\ntrừ\n(tháng/năm)', 'Thời điểm bắt đầu'),
            ('Thời điểm\nkết thúc tính\ngiảm trừ\n(tháng/năm)', 'Thời điểm kết thúc'),
        ]
        
        for col, (header_text, _) in enumerate(headers):
            worksheet.write(row, col, header_text, header_format)
        
        # Số thứ tự cột (1), (2), ...
        row = 4
        for col in range(9):
            worksheet.write(row, col, f'({col + 1})', header_format)
        
        # Chiều cao header
        worksheet.set_row(3, 50)
        
        # Dữ liệu
        row = 5
        stt = 1
        
        for emp in employees:
            dependents = emp.dependent_ids
            if self.only_active:
                dependents = dependents.filtered(lambda d: d.is_active)
            
            for dep in dependents:
                worksheet.write(row, 0, stt, cell_center_format)
                worksheet.write(row, 1, dep.name or '', cell_format)
                
                # Ngày sinh
                if dep.birth_date:
                    worksheet.write(row, 2, dep.birth_date, date_format)
                else:
                    worksheet.write(row, 2, '', cell_format)
                
                # Mã số thuế
                worksheet.write(row, 3, getattr(dep, 'tax_code', '') or '', cell_format)
                
                # Quốc tịch - để trống nếu không có field
                worksheet.write(row, 4, getattr(dep, 'nationality', '') or '', cell_format)
                
                # Số CMND/CCCD
                worksheet.write(row, 5, getattr(dep, 'identification_id', '') or '', cell_format)
                
                # Quan hệ - relation là Char field
                relation_display = dep.relation or ''
                worksheet.write(row, 6, relation_display, cell_format)
                
                # Thời điểm bắt đầu - để trống nếu không có field
                start_date = getattr(dep, 'start_date', None) or getattr(dep, 'from_date', None)
                if start_date:
                    worksheet.write(row, 7, start_date, month_year_format)
                else:
                    worksheet.write(row, 7, '', cell_format)
                
                # Thời điểm kết thúc - để trống nếu không có field
                end_date = getattr(dep, 'end_date', None) or getattr(dep, 'to_date', None)
                if end_date:
                    worksheet.write(row, 8, end_date, month_year_format)
                else:
                    worksheet.write(row, 8, '', cell_format)
                
                row += 1
                stt += 1
        
        # Nếu không có dữ liệu
        if stt == 1:
            worksheet.merge_range(row, 0, row, 8, 'Không có dữ liệu người phụ thuộc', cell_center_format)
        
        workbook.close()
        output.seek(0)
        
        # Lưu file
        self.report_file = base64.b64encode(output.read())
        self.report_filename = f'bao_cao_nguoi_phu_thuoc_{self.report_date.strftime("%Y%m%d")}.xlsx'
        
        # Trả về action download
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self._name}/{self.id}/report_file/{self.report_filename}?download=true',
            'target': 'self',
        }
