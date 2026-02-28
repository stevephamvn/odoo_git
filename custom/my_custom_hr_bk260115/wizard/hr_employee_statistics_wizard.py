# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
import base64
import io
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class HrEmployeeStatisticsWizard(models.TransientModel):
    _name = 'hr.employee.statistics.wizard'
    _description = 'Wizard thống kê nhân sự'

    date_from = fields.Date(
        string='Từ ngày',
        required=True,
        default=fields.Date.today
    )
    date_to = fields.Date(
        string='Đến ngày',
        required=True,
        default=fields.Date.today
    )
    
    statistics_type = fields.Selection([
        ('working_time', 'Thời gian làm việc'),
        ('origin', 'Nguyên quán/Nơi sinh'),
        ('religion', 'Tôn giáo'),
        ('ethnicity', 'Dân tộc'),
        ('age', 'Độ tuổi'),
        ('gender', 'Giới tính'),
        ('education', 'Trình độ học vấn'),
    ], string='Loại thống kê', required=True, default='working_time')
    
    department_ids = fields.Many2many(
        'hr.department',
        string='Phòng ban',
        help='Để trống để thống kê tất cả'
    )
    
    export_format = fields.Selection([
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
    ], string='Định dạng xuất', default='excel', required=True)

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from > record.date_to:
                raise UserError(_('Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc!'))

    def _get_employees(self):
        """Lấy danh sách nhân viên"""
        domain = [('active', '=', True)]
        
        if self.department_ids:
            domain.append(('department_id', 'in', self.department_ids.ids))
        
        domain.append(('first_contract_date', '<=', self.date_to))
        
        return self.env['hr.employee'].search(domain)

    def _calculate_working_time(self, employee):
        """Tính thời gian làm việc (số tháng và năm)"""
        if not employee.first_contract_date:
            return 0, 0
        
        start_date = employee.first_contract_date
        end_date = self.date_to
        
        delta = relativedelta(end_date, start_date)
        total_months = delta.years * 12 + delta.months
        years = total_months // 12
        months = total_months % 12
        
        return years, months

    def action_print_report(self):
        """In báo cáo"""
        self.ensure_one()
        
        if self.export_format == 'excel':
            return self.action_export_excel()
        
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'statistics_type': self.statistics_type,
            'employee_ids': self._get_employees().ids,
        }
        
        return self.env.ref('my_custom_hr.action_report_employee_statistics').report_action(self, data=data)

    def action_export_excel(self):
        """Xuất báo cáo Excel"""
        self.ensure_one()
        
        employees = self._get_employees()
        if not employees:
            raise UserError(_('Không tìm thấy nhân viên nào!'))
        
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # Định dạng
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 16,
            'align': 'center',
            'valign': 'vcenter'
        })
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        cell_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter'
        })
        cell_center_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        
        if self.statistics_type == 'working_time':
            worksheet = workbook.add_worksheet('Thời gian làm việc')
            
            # Tiêu đề
            worksheet.merge_range('A1:G1', 'THỐNG KÊ THỜI GIAN LÀM VIỆC CHÍNH THỨC', title_format)
            worksheet.set_row(0, 25)
            
            worksheet.merge_range('A2:G2',
                f'Tính đến ngày {self.date_to.strftime("%d/%m/%Y")}',
                cell_center_format)
            
            # Header
            row = 3
            headers = ['STT', 'Mã NV', 'Họ và tên', 'Phòng ban', 'Ngày vào làm', 'Số năm', 'Số tháng']
            for col, header in enumerate(headers):
                worksheet.write(row, col, header, header_format)
            
            # Dữ liệu
            row = 4
            for idx, employee in enumerate(employees, 1):
                years, months = self._calculate_working_time(employee)
                
                worksheet.write(row, 0, idx, cell_center_format)
                worksheet.write(row, 1, employee.x_manhanvien or '', cell_format)
                worksheet.write(row, 2, employee.name or '', cell_format)
                worksheet.write(row, 3, employee.department_id.name if employee.department_id else '', cell_format)
                worksheet.write(row, 4, employee.first_contract_date.strftime('%d/%m/%Y') if employee.first_contract_date else '', cell_center_format)
                worksheet.write(row, 5, years, cell_center_format)
                worksheet.write(row, 6, months, cell_center_format)
                row += 1
            
            # Tổng cộng
            worksheet.merge_range(row, 0, row, 4, f'TỔNG CỘNG: {len(employees)} nhân viên', header_format)
            
            # Độ rộng cột
            worksheet.set_column('A:A', 5)
            worksheet.set_column('B:B', 12)
            worksheet.set_column('C:C', 25)
            worksheet.set_column('D:D', 25)
            worksheet.set_column('E:E', 15)
            worksheet.set_column('F:F', 10)
            worksheet.set_column('G:G', 10)
            
        elif self.statistics_type in ['origin', 'religion', 'ethnicity']:
            if self.statistics_type == 'origin':
                title = 'THỐNG KÊ THEO NGUYÊN QUÁN/NƠI SINH'
                field_name = 'country_of_birth'
                field_label = 'Nguyên quán'
            elif self.statistics_type == 'religion':
                title = 'THỐNG KÊ THEO TÔN GIÁO'
                field_name = 'religion'
                field_label = 'Tôn giáo'
            else:
                title = 'THỐNG KÊ THEO DÂN TỘC'
                field_name = 'ethnicity'
                field_label = 'Dân tộc'
            
            worksheet = workbook.add_worksheet('Thống kê')
            
            # Tiêu đề
            worksheet.merge_range('A1:E1', title, title_format)
            worksheet.set_row(0, 25)
            
            worksheet.merge_range('A2:E2',
                f'Từ ngày {self.date_from.strftime("%d/%m/%Y")} đến ngày {self.date_to.strftime("%d/%m/%Y")}',
                cell_center_format)
            
            # Header
            row = 3
            headers = ['STT', 'Mã NV', 'Họ và tên', 'Phòng ban', field_label]
            for col, header in enumerate(headers):
                worksheet.write(row, col, header, header_format)
            
            # Dữ liệu
            row = 4
            for idx, employee in enumerate(employees, 1):
                value = ''
                if field_name == 'country_of_birth':
                    value = employee.country_of_birth.name if employee.country_of_birth else ''
                else:
                    value = getattr(employee, field_name, '') or ''
                
                worksheet.write(row, 0, idx, cell_center_format)
                worksheet.write(row, 1, employee.x_manhanvien or '', cell_format)
                worksheet.write(row, 2, employee.name or '', cell_format)
                worksheet.write(row, 3, employee.department_id.name if employee.department_id else '', cell_format)
                worksheet.write(row, 4, value, cell_format)
                row += 1
            
            # Tổng cộng
            worksheet.merge_range(row, 0, row, 4, f'TỔNG CỘNG: {len(employees)} nhân viên', header_format)
            
            # Độ rộng cột
            worksheet.set_column('A:A', 5)
            worksheet.set_column('B:B', 12)
            worksheet.set_column('C:C', 25)
            worksheet.set_column('D:D', 25)
            worksheet.set_column('E:E', 20)
            
        elif self.statistics_type == 'gender':
            worksheet = workbook.add_worksheet('Thống kê giới tính')
            
            # Tiêu đề
            worksheet.merge_range('A1:C1', 'THỐNG KÊ THEO GIỚI TÍNH', title_format)
            worksheet.set_row(0, 25)
            
            # Header
            row = 3
            worksheet.write(row, 0, 'Giới tính', header_format)
            worksheet.write(row, 1, 'Số lượng', header_format)
            worksheet.write(row, 2, 'Tỷ lệ (%)', header_format)
            
            # Thống kê
            male_count = len(employees.filtered(lambda e: e.gender == 'male'))
            female_count = len(employees.filtered(lambda e: e.gender == 'female'))
            other_count = len(employees) - male_count - female_count
            total = len(employees)
            
            row = 4
            worksheet.write(row, 0, 'Nam', cell_format)
            worksheet.write(row, 1, male_count, cell_center_format)
            worksheet.write(row, 2, f'{male_count/total*100:.1f}%' if total > 0 else '0%', cell_center_format)
            
            row += 1
            worksheet.write(row, 0, 'Nữ', cell_format)
            worksheet.write(row, 1, female_count, cell_center_format)
            worksheet.write(row, 2, f'{female_count/total*100:.1f}%' if total > 0 else '0%', cell_center_format)
            
            if other_count > 0:
                row += 1
                worksheet.write(row, 0, 'Khác', cell_format)
                worksheet.write(row, 1, other_count, cell_center_format)
                worksheet.write(row, 2, f'{other_count/total*100:.1f}%' if total > 0 else '0%', cell_center_format)
            
            row += 1
            worksheet.write(row, 0, 'TỔNG CỘNG', header_format)
            worksheet.write(row, 1, total, header_format)
            worksheet.write(row, 2, '100%', header_format)
            
            # Độ rộng cột
            worksheet.set_column('A:A', 20)
            worksheet.set_column('B:B', 15)
            worksheet.set_column('C:C', 15)
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        excel_file = base64.b64encode(output.read())
        output.close()
        
        stats_type_name = dict(self._fields['statistics_type'].selection).get(self.statistics_type, 'thong_ke')
        filename = f'Thong_ke_{stats_type_name}_{self.date_to.strftime("%Y%m%d")}.xlsx'
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': excel_file,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
