# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import base64
import io
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class HrLaborReportWizard(models.TransientModel):
    _name = 'hr.labor.report.wizard'
    _description = 'Wizard báo cáo lao động'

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
    
    report_type = fields.Selection([
        ('periodic', 'Báo cáo định kỳ'),
        ('average', 'Lao động bình quân'),
    ], string='Loại báo cáo', required=True, default='periodic')
    
    department_ids = fields.Many2many(
        'hr.department',
        string='Phòng ban'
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

    def _get_periodic_data(self):
        """Lấy dữ liệu báo cáo định kỳ"""
        domain = [('active', '=', True)]
        
        if self.department_ids:
            domain.append(('department_id', 'in', self.department_ids.ids))
        
        domain.append(('first_contract_date', '<=', self.date_to))
        
        employees = self.env['hr.employee'].search(domain)
        
        # Phân loại theo loại hợp đồng
        data = {
            'total': len(employees),
            'permanent': len(employees.filtered(lambda e: e.employee_type == 'employee')),
            'contract': len(employees.filtered(lambda e: e.employee_type == 'contractor')),
            'freelance': len(employees.filtered(lambda e: e.employee_type == 'freelance')),
            'male': len(employees.filtered(lambda e: e.gender == 'male')),
            'female': len(employees.filtered(lambda e: e.gender == 'female')),
        }
        
        return data

    def _calculate_average_labor(self):
        """Tính lao động bình quân"""
        from datetime import timedelta
        
        # Lấy số ngày trong kỳ
        delta = (self.date_to - self.date_from).days + 1
        
        # Tính tổng số ngày công
        total_days = 0
        employees = self.env['hr.employee'].search([])
        
        for employee in employees:
            # Ngày bắt đầu tính
            start = max(employee.first_contract_date or self.date_from, self.date_from)
            # Ngày kết thúc tính
            end = min(employee.departure_date or self.date_to, self.date_to)
            
            if start <= end:
                working_days = (end - start).days + 1
                total_days += working_days
        
        # Lao động bình quân
        average = total_days / delta if delta > 0 else 0
        
        return {
            'total_days': total_days,
            'period_days': delta,
            'average': round(average, 2),
        }

    def action_print_report(self):
        """In báo cáo"""
        self.ensure_one()
        
        if self.export_format == 'excel':
            return self.action_export_excel()
        
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'report_type': self.report_type,
        }
        
        return self.env.ref('my_custom_hr.action_report_labor').report_action(self, data=data)

    def action_export_excel(self):
        """Xuất báo cáo Excel theo mẫu Sở LĐTBXH"""
        self.ensure_one()
        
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
        number_format = workbook.add_format({
            'border': 1,
            'align': 'right',
            'valign': 'vcenter',
            'num_format': '#,##0'
        })
        
        if self.report_type == 'periodic':
            worksheet = workbook.add_worksheet('Báo cáo định kỳ')
            
            # Tiêu đề
            worksheet.merge_range('A1:F1', 'BÁO CÁO LAO ĐỘNG ĐỊNH KỲ', title_format)
            worksheet.merge_range('A2:F2', 'Theo mẫu Sở Lao động - Thương binh và Xã hội', cell_center_format)
            worksheet.set_row(0, 25)
            
            worksheet.merge_range('A3:F3',
                f'Từ ngày {self.date_from.strftime("%d/%m/%Y")} đến ngày {self.date_to.strftime("%d/%m/%Y")}',
                cell_center_format)
            
            # Lấy dữ liệu
            data = self._get_periodic_data()
            
            row = 5
            worksheet.merge_range(row, 0, row, 1, 'CHỈ TIÊU', header_format)
            worksheet.merge_range(row, 2, row, 3, 'SỐ LƯỢNG', header_format)
            worksheet.merge_range(row, 4, row, 5, 'GHI CHÚ', header_format)
            
            row += 1
            worksheet.merge_range(row, 0, row, 1, 'I. TỔNG SỐ LAO ĐỘNG', header_format)
            worksheet.merge_range(row, 2, row, 3, data['total'], cell_center_format)
            worksheet.merge_range(row, 4, row, 5, '', cell_format)
            
            row += 1
            worksheet.merge_range(row, 0, row, 1, '1. Lao động chính thức', cell_format)
            worksheet.merge_range(row, 2, row, 3, data['permanent'], cell_center_format)
            worksheet.merge_range(row, 4, row, 5, 'Hợp đồng không xác định thời hạn', cell_format)
            
            row += 1
            worksheet.merge_range(row, 0, row, 1, '2. Lao động hợp đồng có thời hạn', cell_format)
            worksheet.merge_range(row, 2, row, 3, data['contract'], cell_center_format)
            worksheet.merge_range(row, 4, row, 5, 'Hợp đồng xác định thời hạn', cell_format)
            
            row += 1
            worksheet.merge_range(row, 0, row, 1, '3. Lao động thời vụ', cell_format)
            worksheet.merge_range(row, 2, row, 3, data['freelance'], cell_center_format)
            worksheet.merge_range(row, 4, row, 5, 'Hợp đồng theo mùa vụ/công việc', cell_format)
            
            row += 2
            worksheet.merge_range(row, 0, row, 1, 'II. PHÂN LOẠI THEO GIỚI TÍNH', header_format)
            worksheet.merge_range(row, 2, row, 3, '', header_format)
            worksheet.merge_range(row, 4, row, 5, '', header_format)
            
            row += 1
            worksheet.merge_range(row, 0, row, 1, '1. Nam', cell_format)
            worksheet.merge_range(row, 2, row, 3, data['male'], cell_center_format)
            worksheet.merge_range(row, 4, row, 5, f"{data['male']/data['total']*100:.1f}%" if data['total'] > 0 else '0%', cell_center_format)
            
            row += 1
            worksheet.merge_range(row, 0, row, 1, '2. Nữ', cell_format)
            worksheet.merge_range(row, 2, row, 3, data['female'], cell_center_format)
            worksheet.merge_range(row, 4, row, 5, f"{data['female']/data['total']*100:.1f}%" if data['total'] > 0 else '0%', cell_center_format)
            
            # Độ rộng cột
            worksheet.set_column('A:B', 15)
            worksheet.set_column('C:D', 15)
            worksheet.set_column('E:F', 25)
            
        else:  # average
            worksheet = workbook.add_worksheet('Lao động bình quân')
            
            # Tiêu đề
            worksheet.merge_range('A1:E1', 'BÁO CÁO LAO ĐỘNG BÌNH QUÂN', title_format)
            worksheet.merge_range('A2:E2', 'Theo mẫu Sở Lao động - Thương binh và Xã hội', cell_center_format)
            worksheet.set_row(0, 25)
            
            worksheet.merge_range('A3:E3',
                f'Từ ngày {self.date_from.strftime("%d/%m/%Y")} đến ngày {self.date_to.strftime("%d/%m/%Y")}',
                cell_center_format)
            
            # Lấy dữ liệu
            avg_data = self._calculate_average_labor()
            
            row = 5
            worksheet.write(row, 0, 'CHỈ TIÊU', header_format)
            worksheet.write(row, 1, 'GIÁ TRỊ', header_format)
            worksheet.write(row, 2, 'ĐƠN VỊ', header_format)
            worksheet.merge_range(row, 3, row, 4, 'CÁCH TÍNH', header_format)
            
            row += 1
            worksheet.write(row, 0, 'Tổng số ngày công', cell_format)
            worksheet.write(row, 1, avg_data['total_days'], number_format)
            worksheet.write(row, 2, 'Ngày', cell_center_format)
            worksheet.merge_range(row, 3, row, 4, 'Tổng số ngày làm việc của tất cả nhân viên', cell_format)
            
            row += 1
            worksheet.write(row, 0, 'Số ngày trong kỳ', cell_format)
            worksheet.write(row, 1, avg_data['period_days'], number_format)
            worksheet.write(row, 2, 'Ngày', cell_center_format)
            worksheet.merge_range(row, 3, row, 4, 'Số ngày từ ngày bắt đầu đến ngày kết thúc', cell_format)
            
            row += 1
            worksheet.write(row, 0, 'Lao động bình quân', cell_format)
            worksheet.write(row, 1, avg_data['average'], number_format)
            worksheet.write(row, 2, 'Người', cell_center_format)
            worksheet.merge_range(row, 3, row, 4, 'Tổng số ngày công / Số ngày trong kỳ', cell_format)
            
            row += 2
            worksheet.merge_range(row, 0, row, 4, 
                f'Công thức: Lao động bình quân = {avg_data["total_days"]} / {avg_data["period_days"]} = {avg_data["average"]} người',
                cell_format)
            
            # Độ rộng cột
            worksheet.set_column('A:A', 25)
            worksheet.set_column('B:B', 15)
            worksheet.set_column('C:C', 10)
            worksheet.set_column('D:E', 25)
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        excel_file = base64.b64encode(output.read())
        output.close()
        
        report_name = 'Bao_cao_dinh_ky' if self.report_type == 'periodic' else 'Lao_dong_binh_quan'
        filename = f'{report_name}_{self.date_from.strftime("%Y%m%d")}_{self.date_to.strftime("%Y%m%d")}.xlsx'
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
