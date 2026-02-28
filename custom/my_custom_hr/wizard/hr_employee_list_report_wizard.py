# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import base64
import io
from datetime import datetime
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class HrEmployeeListReportWizard(models.TransientModel):
    _name = 'hr.employee.list.report.wizard'
    _description = 'Wizard báo cáo danh sách nhân viên'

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
    department_ids = fields.Many2many(
        'hr.department',
        string='Phòng ban',
        help='Để trống để lấy tất cả phòng ban'
    )
    employee_state = fields.Selection([
        ('working', 'Đang làm việc'),
        ('resigned', 'Đã nghỉ việc'),
        ('all', 'Tất cả'),
    ], string='Trạng thái', default='working', required=True)
    
    report_type = fields.Selection([
        ('detailed', 'Danh sách chi tiết'),
        ('summary', 'Danh sách tổng hợp'),
    ], string='Loại báo cáo', default='detailed', required=True)
    
    export_format = fields.Selection([
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
    ], string='Định dạng xuất', default='pdf', required=True)
    
    group_by = fields.Selection([
        ('department', 'Phòng ban'),
        ('company', 'Công ty'),
    ], string='Nhóm theo', default='department')

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from > record.date_to:
                raise UserError(_('Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc!'))

    def _get_employees(self):
        """Lấy danh sách nhân viên theo điều kiện lọc"""
        domain = []
        
        # Lọc theo phòng ban
        if self.department_ids:
            domain.append(('department_id', 'in', self.department_ids.ids))
        
        # Lọc theo trạng thái
        if self.employee_state == 'working':
            domain.append(('active', '=', True))
            domain.append('|')
            domain.append(('departure_date', '=', False))
            domain.append(('departure_date', '>', self.date_to))
        elif self.employee_state == 'resigned':
            domain.append(('active', '=', False))
            domain.append(('departure_date', '>=', self.date_from))
            domain.append(('departure_date', '<=', self.date_to))
        
        # Lọc theo ngày vào làm
        domain.append(('first_contract_date', '<=', self.date_to))
        
        return self.env['hr.employee'].search(domain, order='department_id, name')

    def action_print_report(self):
        """In báo cáo"""
        self.ensure_one()
        
        if self.export_format == 'excel':
            return self.action_export_excel()
        
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'employee_state': self.employee_state,
            'report_type': self.report_type,
            'group_by': self.group_by,
            'employee_ids': self._get_employees().ids,
        }
        
        if self.report_type == 'detailed':
            return self.env.ref('my_custom_hr.action_report_employee_list_detailed').report_action(self, data=data)
        else:
            return self.env.ref('my_custom_hr.action_report_employee_list_summary').report_action(self, data=data)

    def action_export_excel(self):
        """Xuất báo cáo Excel"""
        self.ensure_one()
        
        employees = self._get_employees()
        if not employees:
            raise UserError(_('Không tìm thấy nhân viên nào phù hợp với điều kiện!'))
        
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
        
        if self.report_type == 'detailed':
            worksheet = workbook.add_worksheet('Danh sách chi tiết')
            
            # Tiêu đề
            worksheet.merge_range('A1:L1', 'DANH SÁCH NHÂN VIÊN CHI TIẾT', title_format)
            worksheet.set_row(0, 25)
            
            # Thông tin kỳ báo cáo
            worksheet.merge_range('A2:L2', 
                f'Từ ngày {self.date_from.strftime("%d/%m/%Y")} đến ngày {self.date_to.strftime("%d/%m/%Y")}',
                cell_center_format)
            
            # Header
            row = 3
            headers = ['STT', 'Mã NV', 'Họ và tên', 'Ngày sinh', 'Giới tính', 'CMND/CCCD', 
                      'Phòng ban', 'Chức vụ', 'Ngày vào làm', 'Trạng thái', 'Điện thoại', 'Email']
            for col, header in enumerate(headers):
                worksheet.write(row, col, header, header_format)
            
            # Dữ liệu
            row = 4
            for idx, employee in enumerate(employees, 1):
                worksheet.write(row, 0, idx, cell_center_format)
                worksheet.write(row, 1, employee.x_manhanvien or '', cell_format)
                worksheet.write(row, 2, employee.name or '', cell_format)
                worksheet.write(row, 3, employee.birthday.strftime('%d/%m/%Y') if employee.birthday else '', cell_center_format)
                worksheet.write(row, 4, dict(employee._fields['gender'].selection).get(employee.gender, '') if employee.gender else '', cell_center_format)
                worksheet.write(row, 5, employee.identification_id or '', cell_format)
                worksheet.write(row, 6, employee.department_id.name if employee.department_id else '', cell_format)
                worksheet.write(row, 7, employee.job_id.name if employee.job_id else '', cell_format)
                worksheet.write(row, 8, employee.first_contract_date.strftime('%d/%m/%Y') if employee.first_contract_date else '', cell_center_format)
                worksheet.write(row, 9, 'Đang làm việc' if employee.active else 'Đã nghỉ việc', cell_center_format)
                worksheet.write(row, 10, employee.mobile_phone or employee.work_phone or '', cell_format)
                worksheet.write(row, 11, employee.work_email or '', cell_format)
                row += 1
            
            # Tổng cộng
            worksheet.merge_range(row, 0, row, 2, f'TỔNG CỘNG: {len(employees)} nhân viên', header_format)
            
            # Độ rộng cột
            worksheet.set_column('A:A', 5)
            worksheet.set_column('B:B', 12)
            worksheet.set_column('C:C', 25)
            worksheet.set_column('D:D', 12)
            worksheet.set_column('E:E', 10)
            worksheet.set_column('F:F', 15)
            worksheet.set_column('G:G', 20)
            worksheet.set_column('H:H', 20)
            worksheet.set_column('I:I', 12)
            worksheet.set_column('J:J', 15)
            worksheet.set_column('K:K', 15)
            worksheet.set_column('L:L', 25)
            
        else:  # summary
            worksheet = workbook.add_worksheet('Tổng hợp')
            
            # Tiêu đề
            worksheet.merge_range('A1:E1', 'DANH SÁCH TỔNG HỢP NHÂN SỰ', title_format)
            worksheet.set_row(0, 25)
            
            worksheet.merge_range('A2:E2',
                f'Từ ngày {self.date_from.strftime("%d/%m/%Y")} đến ngày {self.date_to.strftime("%d/%m/%Y")}',
                cell_center_format)
            
            # Header
            row = 3
            worksheet.write(row, 0, 'STT', header_format)
            worksheet.write(row, 1, 'Phòng ban', header_format)
            worksheet.write(row, 2, 'Đang làm việc', header_format)
            worksheet.write(row, 3, 'Đã nghỉ việc', header_format)
            worksheet.write(row, 4, 'Tổng cộng', header_format)
            
            # Nhóm theo phòng ban
            departments = employees.mapped('department_id')
            row = 4
            total_working = 0
            total_resigned = 0
            
            for idx, dept in enumerate(departments, 1):
                dept_employees = employees.filtered(lambda e: e.department_id == dept)
                working = len(dept_employees.filtered(lambda e: e.active))
                resigned = len(dept_employees.filtered(lambda e: not e.active))
                
                worksheet.write(row, 0, idx, cell_center_format)
                worksheet.write(row, 1, dept.name or 'Chưa phân công', cell_format)
                worksheet.write(row, 2, working, cell_center_format)
                worksheet.write(row, 3, resigned, cell_center_format)
                worksheet.write(row, 4, working + resigned, cell_center_format)
                
                total_working += working
                total_resigned += resigned
                row += 1
            
            # Tổng cộng
            worksheet.write(row, 0, '', header_format)
            worksheet.write(row, 1, 'TỔNG CỘNG', header_format)
            worksheet.write(row, 2, total_working, header_format)
            worksheet.write(row, 3, total_resigned, header_format)
            worksheet.write(row, 4, total_working + total_resigned, header_format)
            
            # Độ rộng cột
            worksheet.set_column('A:A', 5)
            worksheet.set_column('B:B', 30)
            worksheet.set_column('C:C', 15)
            worksheet.set_column('D:D', 15)
            worksheet.set_column('E:E', 15)
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        excel_file = base64.b64encode(output.read())
        output.close()
        
        filename = f'Danh_sach_nhan_vien_{self.date_from.strftime("%Y%m%d")}_{self.date_to.strftime("%Y%m%d")}.xlsx'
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
