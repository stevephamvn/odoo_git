# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime
from calendar import monthrange
import xlsxwriter
import io
import base64
import logging

_logger = logging.getLogger(__name__)

class BhxhReportWizard(models.TransientModel):
    _name = 'xxbrc.bhxh.report.wizard'
    _description = 'Wizard xuất báo cáo BHXH'

    month = fields.Selection([
        ('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
        ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
        ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
        ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12'),
    ], string='Tháng', required=True, default=lambda self: str(fields.Date.today().month))
    
    year = fields.Selection([
        (str(y), str(y)) for y in range(2020, 2031)
    ], string='Năm', required=True, default=lambda self: str(fields.Date.today().year))
    
    company_id = fields.Many2one('res.company', string='Công ty', required=True, default=lambda self: self.env.company)

    def action_print_excel(self):
        self.ensure_one()
        
        # Tạo file Excel trong bộ nhớ
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        try:
            self._generate_xlsx_report(workbook)
            workbook.close()
            
            # Lấy dữ liệu file
            output.seek(0)
            file_data = output.read()
            output.close()
            
            # Tạo tên file
            filename = f'BaoCaoBHXH_T{self.month.zfill(2)}_{self.year}.xlsx'
            
            # Tạo attachment
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(file_data),
                'res_model': self._name,
                'res_id': self.id,
                'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            })
            
            # Trả về action download
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'self',
            }
            
        except Exception as e:
            _logger.error(f"Error generating BHXH report: {str(e)}")
            raise UserError(_("Lỗi khi tạo báo cáo: %s") % str(e))

    def _generate_xlsx_report(self, workbook):
        """Generate BHXH Excel report"""
        # Tính toán date_from và date_to
        month_int = int(self.month)
        year_int = int(self.year)
        date_from = date(year_int, month_int, 1)
        last_day = monthrange(year_int, month_int)[1]
        date_to = date(year_int, month_int, last_day)
        
        # 1. Chuẩn bị định dạng (Styles)
        # Tạo tên sheet từ công ty + tháng
        company_short = self.company_id.name[:20] if len(self.company_id.name) > 20 else self.company_id.name
        sheet_name = f"{company_short} - T{self.month.zfill(2)}.{self.year}"
        # Loại bỏ ký tự không hợp lệ trong tên sheet
        invalid_chars = [':', '\\', '/', '?', '*', '[', ']']
        for char in invalid_chars:
            sheet_name = sheet_name.replace(char, '')
        
        sheet = workbook.add_worksheet(sheet_name[:31])  # Excel giới hạn 31 ký tự
        
        # Thiết lập in ấn chuyên nghiệp
        sheet.set_landscape()
        sheet.set_paper(9)  # A4
        sheet.fit_to_pages(1, 0)  # Fit chiều rộng vào 1 trang
        sheet.set_margins(left=0.5, right=0.5, top=0.75, bottom=0.75)
        sheet.center_horizontally()
        sheet.repeat_rows(0, 7)  # Lặp lại header trên mỗi trang
        sheet.print_area(0, 0, 100, 23)  # Vùng in
        
        # === ĐỊNH DẠNG - Font Calibri chuyên nghiệp ===
        # Header công ty và tiêu đề
        f_company = workbook.add_format({
            'bold': True, 'align': 'left', 'valign': 'top',
            'font_size': 11, 'text_wrap': True,
            'font_name': 'Arial'
        })
        f_company_right = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'font_size': 11, 'text_wrap': True,
            'font_name': 'Arial'
        })
        f_title_main = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'font_size': 14, 'text_wrap': True,
            'font_name': 'Arial', 'font_color': '#1F4E78'
        })
        f_title_sub = workbook.add_format({
            'align': 'center', 'valign': 'vcenter',
            'font_size': 12, 'text_wrap': True,
            'font_name': 'Arial', 'font_color': '#44546A'
        })
        
        # Header bảng - Màu xanh nhạt cho thông tin cơ bản
        f_header_info = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#B4C7E7', 'text_wrap': True,
            'font_size': 10, 'font_name': 'Arial'
        })
        
        # Header bảng - Màu vàng nhạt cho các cột bảo hiểm
        f_header_insurance = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#FFF2CC', 'text_wrap': True,
            'font_size': 10, 'font_name': 'Arial'
        })
        
        # Header bảng - Màu trắng
        f_header_white = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'text_wrap': True, 'font_size': 10,
            'font_name': 'Arial', 'bg_color': '#FFFFFF'
        })
        
        # Dòng phòng ban
        f_dept = workbook.add_format({
            'bold': True, 'align': 'left', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#F4B084', 'text_wrap': True,
            'font_size': 10, 'font_name': 'Arial'
        })
        
        # Dữ liệu
        f_data_center = workbook.add_format({
            'align': 'center', 'border': 1, 'valign': 'vcenter', 
            'font_size': 10, 'font_name': 'Arial',
            'border_color': '#BFBFBF'
        })
        f_data_left = workbook.add_format({
            'align': 'left', 'border': 1, 'valign': 'vcenter', 
            'font_size': 10, 'font_name': 'Arial',
            'border_color': '#BFBFBF'
        })
        f_number = workbook.add_format({
            'num_format': '#,##0', 'border': 1, 
            'align': 'right', 'valign': 'vcenter', 
            'font_size': 10, 'font_name': 'Arial',
            'border_color': '#BFBFBF'
        })
        f_date = workbook.add_format({
            'num_format': 'dd/mm/yyyy', 'border': 1,
            'align': 'center', 'valign': 'vcenter', 
            'font_size': 10, 'font_name': 'Arial',
            'border_color': '#BFBFBF'
        })
        
        # Tổng cộng
        f_sum = workbook.add_format({
            'bold': True, 'num_format': '#,##0', 'border': 1,
            'align': 'right', 'valign': 'vcenter', 'font_size': 10,
            'bg_color': '#DDEBF7', 'font_name': 'Arial'
        })
        f_sum_label = workbook.add_format({
            'bold': True, 'align': 'center', 'border': 1,
            'valign': 'vcenter', 'font_size': 10, 'bg_color': '#DDEBF7',
            'font_name': 'Arial'
        })
        
        # === THIẾT LẬP CỘT ===
        sheet.set_column('A:A', 6)   # STT
        sheet.set_column('B:B', 28)  # Họ tên
        sheet.set_column('C:C', 14)  # Số sổ BHXH
        sheet.set_column('D:D', 6)   # Nữ (X)
        sheet.set_column('E:E', 12)  # Ngày sinh
        sheet.set_column('F:F', 11)  # Từ tháng năm
        sheet.set_column('G:G', 7)   # Số tháng
        sheet.set_column('H:H', 14)  # Tiền lương
        sheet.set_column('I:K', 13)  # BHXH
        sheet.set_column('L:N', 13)  # BHYT
        sheet.set_column('O:Q', 13)  # BHTN
        sheet.set_column('R:T', 13)  # BHTNLD
        sheet.set_column('U:W', 14)  # Tổng
        sheet.set_column('X:X', 15)  # Ghi chú
        
        # === PHẦN TIÊU ĐỀ ===
        row = 0
        
        # Dòng 1: Header trái và phải
        sheet.merge_range(row, 0, row, 11, self.company_id.name.upper(), f_company)
        sheet.merge_range(row, 12, row, 23, 'CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM', f_company_right)
        row += 1
        
        # Dòng 2: Chi nhánh và quốc hiệu
        branch = self.company_id.street or ''
        sheet.merge_range(row, 0, row, 11, branch if branch else '', f_company)
        sheet.merge_range(row, 12, row, 23, 'Độc lập - Tự do - Hạnh phúc', f_company_right)
        row += 1
        
        # Đường gạch ngang
        row += 1
        
        # Tiêu đề chính
        sheet.merge_range(row, 0, row, 23, 
            f'BẢNG CHI TIẾT TRÍCH NỘP BHXH, BHYT, BHTN',
            f_title_main)
        row += 1
        
        # Tiêu đề phụ
        sheet.merge_range(row, 0, row, 23, 
            f'Tháng {self.month.zfill(2)} năm {self.year}',
            f_title_sub)
        row += 1
        
        # Tên đơn vị
        sheet.merge_range(row, 0, row, 23, 
            f'Đơn vị: {self.company_id.name.upper()}',
            f_title_sub)
        row += 2  # Dòng trống
        
        # === HEADER BẢNG ===
        header_row = row
        
        # Thiết lập chiều cao dòng header
        sheet.set_row(header_row, 45)
        sheet.set_row(header_row+1, 50)
        
        # Dòng 1: Header chính - Thông tin cơ bản (màu xanh nhạt)
        sheet.merge_range(header_row, 0, header_row+1, 0, 'TT', f_header_info)
        sheet.merge_range(header_row, 1, header_row+1, 1, 'Họ và Tên', f_header_info)
        sheet.merge_range(header_row, 2, header_row+1, 2, 'Số sổ BHXH', f_header_info)
        sheet.merge_range(header_row, 3, header_row+1, 3, 'Nữ\n(X)', f_header_info)
        sheet.merge_range(header_row, 4, header_row+1, 4, 'Ngày Sinh', f_header_info)
        sheet.merge_range(header_row, 5, header_row+1, 5, 'Từ tháng\nnăm', f_header_info)
        sheet.merge_range(header_row, 6, header_row+1, 6, 'Số\ntháng', f_header_info)
        sheet.merge_range(header_row, 7, header_row+1, 7, 'Tiền lương\nđóng BHXH', f_header_info)
        
        # Các phần bảo hiểm (màu vàng nhạt)
        sheet.merge_range(header_row, 8, header_row, 10, 'BHXH', f_header_insurance)
        sheet.write(header_row+1, 8, 'Người sử\ndụng lao\nđộng 17%', f_header_insurance)
        sheet.write(header_row+1, 9, 'Người lao\nđộng\n8%', f_header_insurance)
        sheet.write(header_row+1, 10, 'Cộng\n25%', f_header_insurance)
        
        sheet.merge_range(header_row, 11, header_row, 13, 'BHYT', f_header_insurance)
        sheet.write(header_row+1, 11, 'Người sử dụng\nlao động\n3%', f_header_insurance)
        sheet.write(header_row+1, 12, 'Người lao động\n1,5%', f_header_insurance)
        sheet.write(header_row+1, 13, 'Cộng\n4,5%', f_header_insurance)
        
        sheet.merge_range(header_row, 14, header_row, 16, 'BHTN', f_header_insurance)
        sheet.write(header_row+1, 14, 'Người sử dụng\nlao động\n1%', f_header_insurance)
        sheet.write(header_row+1, 15, 'Người lao động\n1%', f_header_insurance)
        sheet.write(header_row+1, 16, 'Cộng\n2%', f_header_insurance)
        
        sheet.merge_range(header_row, 17, header_row, 19, 'BH TNLĐ-BNN', f_header_insurance)
        sheet.write(header_row+1, 17, 'Người sử dụng\nlao động\n0,5%', f_header_insurance)
        sheet.write(header_row+1, 18, 'Người lao động\nthu trên bảng\nlương', f_header_insurance)
        sheet.write(header_row+1, 19, 'Cộng\n0,5%', f_header_insurance)
        
        sheet.merge_range(header_row, 20, header_row, 22, 'TỔNG CỘNG', f_header_insurance)
        sheet.write(header_row+1, 20, 'Người sử dụng\nlao động', f_header_insurance)
        sheet.write(header_row+1, 21, 'Người lao động\nthu trên bảng\nlương', f_header_insurance)
        sheet.write(header_row+1, 22, 'Cộng', f_header_insurance)
        
        sheet.merge_range(header_row, 23, header_row+1, 23, 'Ghi chú', f_header_info)
        
        row = header_row + 2
        
        # Freeze panes - Đóng băng header
        sheet.freeze_panes(row, 2)  # Đóng băng từ dòng data, 2 cột đầu
        
        # === LẤY DỮ LIỆU ===
        # Log để debug
        _logger.info(f"=== BHXH Report Debug ===")
        _logger.info(f"Company: {self.company_id.name} (ID: {self.company_id.id})")
        _logger.info(f"Period: {date_from} to {date_to}")
        
        # Thử nhiều cách tìm contract
        contracts = self.env['hr.contract']
        
        # Cách 1: Tìm contract đang open và trong khoảng thời gian
        domain1 = [
            ('company_id', '=', self.company_id.id),
            ('state', '=', 'open'),
            ('date_start', '<=', date_to),
            '|', ('date_end', '=', False), ('date_end', '>=', date_from)
        ]
        contracts = self.env['hr.contract'].search(domain1, order='employee_id')
        _logger.info(f"Method 1 (state=open): Found {len(contracts)} contracts")
        
        # Cách 2: Nếu không có, thử tất cả state
        if not contracts:
            domain2 = [
                ('company_id', '=', self.company_id.id),
                ('date_start', '<=', date_to),
                '|', ('date_end', '=', False), ('date_end', '>=', date_from)
            ]
            contracts = self.env['hr.contract'].search(domain2, order='employee_id')
            _logger.info(f"Method 2 (all states): Found {len(contracts)} contracts")
        
        # Cách 3: Nếu vẫn không có, lấy tất cả contract của company
        if not contracts:
            domain3 = [('company_id', '=', self.company_id.id)]
            contracts = self.env['hr.contract'].search(domain3, order='employee_id', limit=100)
            _logger.info(f"Method 3 (all contracts): Found {len(contracts)} contracts")
        
        # Cách 4: Lấy từ employees active
        if not contracts:
            employees = self.env['hr.employee'].search([
                ('company_id', '=', self.company_id.id),
                ('active', '=', True)
            ], limit=100)
            _logger.info(f"Method 4 (active employees): Found {len(employees)} employees")
            
            if employees:
                # Tạo contract ảo từ employee
                contracts = self.env['hr.contract']
                for emp in employees:
                    # Lấy contract hiện tại của employee
                    emp_contracts = self.env['hr.contract'].search([
                        ('employee_id', '=', emp.id)
                    ], limit=1, order='date_start desc')
                    if emp_contracts:
                        contracts |= emp_contracts
            _logger.info(f"Method 4 (from employees): Got {len(contracts)} contracts")
        
        if contracts:
            _logger.info(f"Sample contract info:")
            for i, c in enumerate(contracts[:3]):
                _logger.info(f"  Contract {i+1}: {c.employee_id.name} - State: {c.state} - Wage: {c.wage}")
        
        # Group theo phòng ban
        dept_dict = {}
        for contract in contracts:
            emp = contract.employee_id
            dept = emp.department_id.name if emp.department_id else 'Chưa phân phòng ban'
            if dept not in dept_dict:
                dept_dict[dept] = []
            dept_dict[dept].append(contract)
        
        # Tỷ lệ trích nộp theo đúng quy định
        RATE_BHXH_CTY = 0.17      # 17%
        RATE_BHXH_NV = 0.08       # 8%
        RATE_BHYT_CTY = 0.03      # 3%
        RATE_BHYT_NV = 0.015      # 1.5%
        RATE_BHTN_CTY = 0.01      # 1%
        RATE_BHTN_NV = 0.01       # 1%
        RATE_BHTNLD_CTY = 0.005   # 0.5%
        
        stt_global = 1
        
        # Kiểm tra nếu không có dữ liệu
        if not dept_dict:
            f_no_data = workbook.add_format({
                'align': 'center', 'valign': 'vcenter',
                'font_size': 11, 'font_name': 'Arial',
                'italic': True, 'font_color': '#C00000',
                'text_wrap': True
            })
            sheet.merge_range(row, 0, row, 23, 
                'KHÔNG CÓ DỮ LIỆU\n\n'
                'Vui lòng kiểm tra:\n'
                '• Có nhân viên có hợp đồng trong tháng này không?\n'
                '• Trạng thái hợp đồng phải là "Running" hoặc "Expired"\n'
                '• Công ty đã chọn đúng chưa?',
                f_no_data)
            sheet.set_row(row, 100)
            _logger.warning("No data to export!")
            return
        
        # === GHI DỮ LIỆU THEO PHÒNG BAN ===
        for dept_name in sorted(dept_dict.keys()):
            # Dòng tên phòng ban
            sheet.set_row(row, 22)
            sheet.merge_range(row, 0, row, 23, f'  {dept_name.upper()}', f_dept)
            row += 1
            
            dept_contracts = dept_dict[dept_name]
            dept_start_row = row
            
            for contract in dept_contracts:
                emp = contract.employee_id
                wage = contract.wage or 0
                
                # Thiết lập chiều cao dòng dữ liệu
                sheet.set_row(row, 20)
                
                # STT
                sheet.write(row, 0, stt_global, f_data_center)
                
                # Họ tên
                sheet.write(row, 1, emp.name or '', f_data_left)
                
                # Số sổ BHXH
                sheet.write(row, 2, emp.ssnid or '', f_data_center)
                
                # Giới tính - Nữ (X)
                gender_mark = 'X' if emp.gender == 'female' else ''
                sheet.write(row, 3, gender_mark, f_data_center)
                
                # Ngày sinh
                if emp.birthday:
                    sheet.write(row, 4, emp.birthday, f_date)
                else:
                    sheet.write(row, 4, '', f_data_center)
                
                # Từ tháng năm (ví dụ: 10/2025)
                month_year_str = f"{self.month.zfill(2)}/{self.year}"
                sheet.write(row, 5, month_year_str, f_data_center)
                
                # Số tháng (=1)
                sheet.write(row, 6, 1, f_data_center)
                
                # Tiền lương
                sheet.write(row, 7, wage, f_number)
                
                # BHXH
                bhxh_cty = wage * RATE_BHXH_CTY
                bhxh_nv = wage * RATE_BHXH_NV
                sheet.write(row, 8, bhxh_cty, f_number)
                sheet.write(row, 9, bhxh_nv, f_number)
                sheet.write(row, 10, bhxh_cty + bhxh_nv, f_number)
                
                # BHYT
                bhyt_cty = wage * RATE_BHYT_CTY
                bhyt_nv = wage * RATE_BHYT_NV
                sheet.write(row, 11, bhyt_cty, f_number)
                sheet.write(row, 12, bhyt_nv, f_number)
                sheet.write(row, 13, bhyt_cty + bhyt_nv, f_number)
                
                # BHTN
                bhtn_cty = wage * RATE_BHTN_CTY
                bhtn_nv = wage * RATE_BHTN_NV
                sheet.write(row, 14, bhtn_cty, f_number)
                sheet.write(row, 15, bhtn_nv, f_number)
                sheet.write(row, 16, bhtn_cty + bhtn_nv, f_number)
                
                # BHTNLD-BNN
                bhtnld_cty = wage * RATE_BHTNLD_CTY
                bhtnld_nv = 0  # Người lao động không đóng
                sheet.write(row, 17, bhtnld_cty, f_number)
                sheet.write(row, 18, bhtnld_nv, f_number)
                sheet.write(row, 19, bhtnld_cty + bhtnld_nv, f_number)
                
                # TỔNG CỘNG
                total_cty = bhxh_cty + bhyt_cty + bhtn_cty + bhtnld_cty
                total_nv = bhxh_nv + bhyt_nv + bhtn_nv
                total_all = total_cty + total_nv
                sheet.write(row, 20, total_cty, f_number)
                sheet.write(row, 21, total_nv, f_number)
                sheet.write(row, 22, total_all, f_number)
                
                # Ghi chú
                sheet.write(row, 23, '', f_data_center)
                
                row += 1
                stt_global += 1
            
            # Dòng tổng phòng ban
            if len(dept_contracts) > 0:
                sheet.write(row, 0, '', f_sum_label)
                sheet.write(row, 1, 'TỔNG', f_sum_label)
                for col in range(2, 7):
                    sheet.write(row, col, '', f_sum_label)
                
                # Tổng các cột số
                for col in range(7, 23):
                    col_letter = chr(65 + col)
                    formula = f'=SUM({col_letter}{dept_start_row+1}:{col_letter}{row})'
                    sheet.write_formula(row, col, formula, f_sum)
                
                sheet.write(row, 23, '', f_sum_label)
                row += 1
        
        # === DÒNG TỔNG CỘNG CUỐI ===
        sheet.write(row, 0, '', f_sum_label)
        sheet.write(row, 1, 'TỔNG CỘNG', f_sum_label)
        for col in range(2, 7):
            sheet.write(row, col, '', f_sum_label)
        
        # Tổng tất cả
        for col in range(7, 23):
            col_letter = chr(65 + col)
            formula = f'=SUMIF(B:B,"TỔNG",{col_letter}:{col_letter})'
            sheet.write_formula(row, col, formula, f_sum)
        
        sheet.write(row, 23, '', f_sum_label)
        row += 3  # Dòng trống
        
        # === PHẦN CHỮ KÝ ===
        # Định dạng chữ ký
        f_signature = workbook.add_format({
            'align': 'center', 'valign': 'top',
            'font_size': 11, 'font_name': 'Arial',
            'bold': True
        })
        f_signature_detail = workbook.add_format({
            'align': 'center', 'valign': 'top',
            'font_size': 10, 'font_name': 'Arial',
            'italic': True
        })
        f_date_signature = workbook.add_format({
            'align': 'center', 'valign': 'top',
            'font_size': 11, 'font_name': 'Arial',
            'italic': True
        })
        
        # Ngày tháng
        today = datetime.now()
        date_str = f'Ngày {today.day} tháng {today.month} năm {today.year}'
        sheet.merge_range(row, 15, row, 23, date_str, f_date_signature)
        row += 1
        
        # Các chức danh
        sheet.merge_range(row, 0, row, 5, 'NGƯỜI LẬP BIỂU', f_signature)
        sheet.merge_range(row, 7, row, 11, 'KẾ TOÁN TRƯỞNG', f_signature)
        sheet.merge_range(row, 15, row, 23, 'GIÁM ĐỐC', f_signature)
        row += 1
        
        # Chi tiết
        sheet.merge_range(row, 0, row, 5, '(Ký, họ tên)', f_signature_detail)
        sheet.merge_range(row, 7, row, 11, '(Ký, họ tên)', f_signature_detail)
        sheet.merge_range(row, 15, row, 23, '(Ký, đóng dấu, họ tên)', f_signature_detail)
        row += 5  # Khoảng trống cho chữ ký
