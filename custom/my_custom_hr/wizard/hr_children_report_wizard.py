# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import xlsxwriter
import io
import base64
from datetime import date


class HrChildrenReportWizard(models.TransientModel):
    """Wizard để xuất báo cáo số lượng trẻ em"""
    _name = 'hr.children.report.wizard'
    _description = 'Báo cáo Số lượng Trẻ em'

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
    max_age = fields.Integer(
        string='Tuổi tối đa',
        default=16,
        help='Chỉ lấy trẻ em có tuổi nhỏ hơn hoặc bằng giá trị này'
    )
    report_date = fields.Date(
        string='Ngày báo cáo',
        default=fields.Date.today,
    )
    
    # Output file
    report_file = fields.Binary(string='File báo cáo', readonly=True)
    report_filename = fields.Char(string='Tên file', readonly=True)

    def action_export_report(self):
        """Xuất báo cáo Excel"""
        self.ensure_one()
        
        # Tìm các nhân viên theo bộ lọc
        domain = [('active', '=', True)]
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        if self.department_id:
            domain.append(('department_id', '=', self.department_id.id))
        
        employees = self.env['hr.employee'].search(domain)
        
        # Lọc thành viên gia đình là con (con trai, con gái)
        child_relations = ['con_trai', 'con_gai']
        
        # Tạo Excel
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Báo cáo trẻ em')
        
        # Định dạng
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1,
        })
        title_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 14,
        })
        cell_format = workbook.add_format({
            'align': 'left',
            'valign': 'vcenter',
            'border': 1,
        })
        date_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'num_format': 'dd/mm/yyyy',
        })
        number_format = workbook.add_format({
            'align': 'right',
            'valign': 'vcenter',
            'border': 1,
            'num_format': '#,##0',
        })
        
        # Thiết lập độ rộng cột
        worksheet.set_column('A:A', 5)   # STT
        worksheet.set_column('B:B', 25)  # Công ty
        worksheet.set_column('C:C', 25)  # Phòng ban
        worksheet.set_column('D:D', 25)  # Họ tên nhân viên
        worksheet.set_column('E:E', 25)  # Họ tên con
        worksheet.set_column('F:F', 15)  # Ngày sinh
        worksheet.set_column('G:G', 15)  # Số tiền
        worksheet.set_column('H:H', 30)  # Ghi chú
        
        # Tiêu đề báo cáo
        worksheet.merge_range('A1:H1', 'BÁO CÁO SỐ LƯỢNG TRẺ EM', title_format)
        worksheet.merge_range('A2:H2', f'Ngày báo cáo: {self.report_date.strftime("%d/%m/%Y")}', 
                              workbook.add_format({'align': 'center'}))
        
        # Header
        headers = ['STT', 'Công ty', 'Phòng ban', 'Họ tên nhân viên', 
                   'Họ tên con', 'Ngày sinh', 'Số tiền', 'Ghi chú']
        for col, header in enumerate(headers):
            worksheet.write(3, col, header, header_format)
        
        # Dữ liệu
        row = 4
        stt = 1
        today = self.report_date or date.today()
        
        for emp in employees:
            for family in emp.family_info_ids:
                # Chỉ lấy con
                if family.relation not in child_relations:
                    continue
                
                # Tính tuổi
                if family.birth_date:
                    age = today.year - family.birth_date.year
                    if (today.month, today.day) < (family.birth_date.month, family.birth_date.day):
                        age -= 1
                    
                    # Bỏ qua nếu quá tuổi
                    if self.max_age and age > self.max_age:
                        continue
                else:
                    age = 0
                
                worksheet.write(row, 0, stt, cell_format)
                worksheet.write(row, 1, emp.company_id.name or '', cell_format)
                worksheet.write(row, 2, emp.department_id.name or '', cell_format)
                worksheet.write(row, 3, emp.name or '', cell_format)
                worksheet.write(row, 4, family.member_name or '', cell_format)
                if family.birth_date:
                    worksheet.write(row, 5, family.birth_date, date_format)
                else:
                    worksheet.write(row, 5, '', cell_format)
                worksheet.write(row, 6, '', number_format)  # Số tiền - để trống
                worksheet.write(row, 7, '', cell_format)    # Ghi chú - để trống
                
                row += 1
                stt += 1
        
        # Tổng kết
        worksheet.write(row + 1, 0, f'Tổng số trẻ em: {stt - 1}', 
                        workbook.add_format({'bold': True}))
        
        workbook.close()
        output.seek(0)
        
        # Lưu file
        self.report_file = base64.b64encode(output.read())
        self.report_filename = f'bao_cao_tre_em_{self.report_date.strftime("%Y%m%d")}.xlsx'
        
        # Trả về action download
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self._name}/{self.id}/report_file/{self.report_filename}?download=true',
            'target': 'self',
        }
