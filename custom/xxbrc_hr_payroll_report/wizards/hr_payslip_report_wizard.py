# -*- coding: utf-8 -*-
# Create by : Linh Hoang Kim 10-11-2025
import base64
import json
import pytz 
from io import BytesIO
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from itertools import groupby #! <<< ĐÃ THÊM IMPORT GROUPBY >>>

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side, GradientFill, Color
    from openpyxl.styles.numbers import FORMAT_NUMBER_COMMA_SEPARATED1
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import BarChart, Reference, Series
    from openpyxl.chart.label import DataLabelList
except ImportError:
    raise ImportError('Vui lòng cài đặt openpyxl: pip install openpyxl')


class HrPayslipReportWizard(models.TransientModel):
    _name = 'hr.payslip.report.wizard'
    _description = 'Payroll Report Wizard'

    # Required
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company
    )
    
    struct_id = fields.Many2one(
        'hr.payroll.structure',
        string='Cấu trúc lương',
        required=True,
    )
    
    payroll_period = fields.Date(
        string='Kỳ lương',
        required=True,
        default=fields.Date.context_today,
        help="Chọn một ngày bất kỳ trong tháng muốn báo cáo."
    )
    
    # Optional filters
    employee_ids = fields.Many2many(
        'hr.employee',
        string='Nhân viên',
        domain="[('company_id', '=', company_id)]",
        help='Để trống = tất cả nhân viên'
    )
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('verify', 'Chờ xác nhận'),
        ('done', 'Đã xác nhận'),
        ('cancel', 'Hủy'),
    ], string='Trạng thái phiếu lương', help='Để trống = tất cả trạng thái')
    
    # Output
    excel_file = fields.Binary(string='File Excel', readonly=True)
    excel_filename = fields.Char(string='Tên file', readonly=True)
    
    # Stats
    payslip_count = fields.Integer(string='Số phiếu lương', compute='_compute_stats')
    employee_count = fields.Integer(string='Số nhân viên', compute='_compute_stats')

    @api.depends('company_id', 'struct_id', 'payroll_period', 'employee_ids', 'state')
    def _compute_stats(self):
        """Compute statistics"""
        for wizard in self:
            payslips = wizard._get_payslips()
            wizard.payslip_count = len(payslips)
            wizard.employee_count = len(payslips.mapped('employee_id'))

    def _get_payslips(self):
        """Get payslips based on filters"""
        self.ensure_one()
        
        domain = [
            ('company_id', '=', self.company_id.id),
            ('struct_id', '=', self.struct_id.id),
        ]
        
        if self.payroll_period:
            date_from = self.payroll_period.replace(day=1)
            date_to = date_from + relativedelta(months=1, days=-1)
            domain.append(('date_from', '>=', date_from))
            domain.append(('date_to', '<=', date_to))
        
        if self.employee_ids:
            domain.append(('employee_id', 'in', self.employee_ids.ids))
        
        if self.state:
            domain.append(('state', '=', self.state))
        
        payslips = self.env['hr.payslip'].search(domain, order='employee_id, date_from')
        return payslips

    def _get_all_salary_rules(self, payslips):
        """Get all unique salary rules from payslips, sorted by sequence"""
        all_rules = {}
        for payslip in payslips:
            for line in payslip.line_ids:
                if line.salary_rule_id and line.salary_rule_id.id not in all_rules:
                    all_rules[line.salary_rule_id.id] = {
                        'id': line.salary_rule_id.id,
                        'code': line.code,
                        'name': line.name,
                        'sequence': line.sequence,
                        'appears_on_payslip': line.appears_on_payslip,
                        'is_percentage': self._is_percentage_rule(line.code, line.name),
                    }
        
        sorted_rules = sorted(all_rules.values(), key=lambda x: x['sequence'])
        visible_rules = [r for r in sorted_rules if r['appears_on_payslip']]
        return visible_rules

    def _is_percentage_rule(self, code, name):
        """Check if rule should be displayed as percentage"""
        #! <<< SỬA LỖI 1: Thêm các mã % vào đây >>>
        percentage_codes = [
            'WSR_DIRECT', # Tỷ lệ HTCV
            'WSR_LEAVE',  # Tỷ lệ HTCV
            'HTCV_LD',    # Điểm HTCV Lắp đặt
            'HTCV_BT',    # Điểm HTCV Bảo trì
            'HTCV_TTB',   # Điểm HTCV Thu thuê bao
        ]
        if code in percentage_codes:
            return True
        percentage_keywords = ['%'] 
        name_str = str(name).upper()
        return any(keyword.upper() in name_str for keyword in percentage_keywords)

    def _get_payslip_data(self, payslip, salary_rules):
        """Extract payslip data for report with dynamic columns"""
        worked_days_lines = payslip.worked_days_line_ids
        
        worked_days = sum(l.number_of_days for l in worked_days_lines if l.code == 'ATTENDANCE')
        leave_days = sum(l.number_of_days for l in worked_days_lines if l.code == 'LEAVE')
        
        # Lấy số TK và tên ngân hàng từ res.partner.bank / res.bank (work_contact_id = res_partner_bank.partner_id)
        partner = payslip.employee_id.work_contact_id
        bank_account = ''
        bank_name = ''
        if partner and partner.bank_ids:
            first_bank = partner.bank_ids[0]
            bank_account = first_bank.acc_number or ''
            bank_name = first_bank.bank_id.name if first_bank.bank_id else ''

        data = {
            'employee_code': payslip.employee_id.x_manhanvien or '', 
            'employee_name': payslip.employee_id.name,
            'department': payslip.employee_id.department_id.name or '',
            'job': payslip.employee_id.job_id.name or '',
            'basic_salary': payslip.contract_id.wage if payslip.contract_id else 0, 
            'worked_days': worked_days,
            'leave_days': leave_days,
            'bank_account': bank_account,
            'bank_name': bank_name,
            'state': dict(payslip._fields['state'].selection).get(payslip.state),
        }
        
        lines = payslip.line_ids
        for rule in salary_rules:
            line = lines.filtered(lambda l: l.code == rule['code'])
            data[f"rule_{rule['code']}"] = sum(line.mapped('amount')) if line else 0
        return data

    def _create_excel_header(self, ws, row, last_col_letter):
        """Create Excel header with professional styling and typography"""
        
        # Title - Professional header with Segoe UI
        title_str = 'BÁO CÁO TỔNG HỢP LƯƠNG NHÂN VIÊN'
        if self.payroll_period:
            title_str += f' THÁNG {self.payroll_period.strftime("%m/%Y")}'
        
        ws.merge_cells(f'A{row}:{last_col_letter}{row}')
        title_cell = ws[f'A{row}']
        title_cell.value = title_str
        title_cell.font = Font(name='Segoe UI', size=20, bold=True, color='FFFFFF')
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        title_cell.fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
        ws.row_dimensions[row].height = 40
        row += 1
        
        # Company info section with professional font
        ws.merge_cells(f'A{row}:C{row}')
        company_cell = ws[f'A{row}']
        company_cell.value = f'🏢 Công ty: {self.company_id.name}'
        company_cell.font = Font(name='Segoe UI', size=12, bold=True, color='1F4E78')
        company_cell.fill = PatternFill(start_color='E7F3FF', end_color='E7F3FF', fill_type='solid')
        company_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        ws.row_dimensions[row].height = 24
        
        # Period info
        ws.merge_cells(f'D{row}:F{row}')
        period_cell = ws[f'D{row}']
        if self.payroll_period:
            period_cell.value = f'📅 Kỳ lương: {self.payroll_period.strftime("%m/%Y")}'
        else:
            period_cell.value = '📅 Kỳ lương: Tất cả'
        period_cell.font = Font(name='Segoe UI', size=12, bold=True, color='1F4E78')
        period_cell.fill = PatternFill(start_color='E7F3FF', end_color='E7F3FF', fill_type='solid')
        period_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        row += 1
        
        # Structure info
        ws.merge_cells(f'A{row}:C{row}')
        struct_cell = ws[f'A{row}']
        if self.struct_id:
            struct_cell.value = f'💼 Cấu trúc lương: {self.struct_id.name}'
        else:
            struct_cell.value = '💼 Cấu trúc lương: Tất cả'
        struct_cell.font = Font(name='Segoe UI', size=12, bold=True, color='1F4E78')
        struct_cell.fill = PatternFill(start_color='E7F3FF', end_color='E7F3FF', fill_type='solid')
        struct_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        ws.row_dimensions[row].height = 24
        
        # Stats info
        payslips = self._get_payslips()
        ws.merge_cells(f'D{row}:F{row}')
        stats_cell = ws[f'D{row}']
        stats_cell.value = f'📊 Số phiếu lương: {len(payslips)} | Nhân viên: {len(payslips.mapped("employee_id"))}'
        stats_cell.font = Font(name='Segoe UI', size=12, bold=True, color='1F4E78')
        stats_cell.fill = PatternFill(start_color='E7F3FF', end_color='E7F3FF', fill_type='solid')
        stats_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        row += 1
        
        # Lấy múi giờ của user
        user_tz_str = self.env.user.tz or 'UTC'
        user_tz = pytz.timezone(user_tz_str)
        now_local = datetime.now(pytz.utc).astimezone(user_tz)
        
        # Report metadata with subtle styling
        ws.merge_cells(f'A{row}:C{row}')
        date_cell = ws[f'A{row}']
        date_cell.value = f'🕒 Ngày xuất: {now_local.strftime("%d/%m/%Y %H:%M:%S")}'
        date_cell.font = Font(name='Segoe UI', size=10, italic=True, color='666666')
        date_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        
        ws.merge_cells(f'D{row}:F{row}')
        user_cell = ws[f'D{row}']
        user_cell.value = f'👤 Người xuất: {self.env.user.name}'
        user_cell.font = Font(name='Segoe UI', size=10, italic=True, color='666666')
        user_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        ws.row_dimensions[row].height = 22
        row += 1
        
        # Empty row for spacing
        ws.row_dimensions[row].height = 8
        row += 1
        
        return row

    def _create_excel_table_header(self, ws, row, salary_rules):
        """Create table header with dynamic salary rule columns"""
        # Fixed columns
        fixed_headers = [
            ('A', 'STT', 5),
            ('B', 'Mã NV', 12),
            ('C', 'Họ tên', 25),
            ('D', 'Phòng ban', 20),
            ('E', 'Chức vụ', 20),
            ('F', 'Lương cơ bản', 15),
            ('G', 'Ngày công', 10),
            ('H', 'Ngày phép', 10),
            ('I', 'Số TK NH', 18),
            ('J', 'Tên ngân hàng', 22),
        ]
        
        # Dynamic salary rule columns (sau 2 cột ngân hàng)
        col_index = 10
        all_headers = list(fixed_headers)
        
        for rule in salary_rules:
            col_letter = get_column_letter(col_index + 1)
            name = rule['name']
            if isinstance(name, str) and name.startswith('{'):
                try:
                    import json
                    name_dict = json.loads(name)
                    name = name_dict.get('vi_VN') or name_dict.get('en_US') or rule['code']
                except:
                    name = rule['code']
            
            all_headers.append((col_letter, name, 15))
            col_index += 1
        
        # Add state column at the end
        state_col = get_column_letter(col_index + 1)
        all_headers.append((state_col, 'Trạng thái', 15))
        
        # Professional header style with Segoe UI font
        header_fill = PatternFill(start_color='2E5C8A', end_color='2E5C8A', fill_type='solid')
        header_font = Font(name='Segoe UI', size=12, bold=True, color='FFFFFF')
        header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        border_thick = Border(
            left=Side(style='medium', color='FFFFFF'),
            right=Side(style='medium', color='FFFFFF'),
            top=Side(style='medium', color='1F4E78'),
            bottom=Side(style='medium', color='1F4E78')
        )
        
        for col, header, width in all_headers:
            cell = ws[f'{col}{row}']
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment
            cell.border = border_thick
            ws.column_dimensions[col].width = width
        
        ws.row_dimensions[row].height = 38
        
        # Enable autofilter for professional look
        last_col = all_headers[-1][0]
        ws.auto_filter.ref = f'A{row}:{last_col}{row}'
        
        return row + 1, len(all_headers) - 1
    
    def _format_currency(self, value):
        """Format number as currency"""
        return f"{value:,.0f}"

    def action_generate_report(self):
        """Generate Excel report with dynamic columns"""
        self.ensure_one()
        
        # Get payslips
        payslips = self._get_payslips()
        
        if not payslips:
            raise UserError('Không tìm thấy phiếu lương nào với điều kiện đã chọn!')
        
        # Get all salary rules from payslips
        salary_rules = self._get_all_salary_rules(payslips)
        
        # Danh sách MÃ (CODE) quy tắc lương bạn muốn hiển thị số chính xác
        #! <<< SỬA LỖI 1: Dọn dẹp danh sách này >>>
        EXACT_FORMAT_CODES = [
            'HSK', # Chỉ giữ lại HSK (Hệ số K) vì đây là số thập phân, không phải %
        ]
        
        # Create workbook
        wb = Workbook()
        ws = wb.active
        
        # Đặt tên sheet theo Cấu trúc lương
        sheet_title = self.struct_id.name
        invalid_chars = ['*', ':', '/', '\\', '?', '[', ']']
        for char in invalid_chars:
            sheet_title = sheet_title.replace(char, '')
        ws.title = sheet_title[:31]
        
        # Calculate last column first for header
        temp_last_col_index = 10 + len(salary_rules) + 1  # Fixed cols (10) + rules + state
        last_col_letter = get_column_letter(temp_last_col_index)
        
        # Header with proper column span
        row = 1
        row = self._create_excel_header(ws, row, last_col_letter)
        
        # Table header with dynamic columns
        row, last_col_index = self._create_excel_table_header(ws, row, salary_rules)
        
        last_col_letter = get_column_letter(last_col_index + 1)
        
        # Freeze panes - better position for viewing
        freeze_row = row
        ws.freeze_panes = f'C{freeze_row}'
        
        # Border style
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Initialize GRAND totals
        grand_totals = {f"rule_{rule['code']}": 0 for rule in salary_rules}
        grand_totals['basic_salary'] = 0 
        grand_totals['worked_days'] = 0
        grand_totals['leave_days'] = 0
        grand_percentage_counts = {f"rule_{rule['code']}": 0 for rule in salary_rules if rule.get('is_percentage')}
        
        # Professional data styling with Segoe UI
        data_font = Font(name='Segoe UI', size=11, color='2C3E50')
        data_font_bold = Font(name='Segoe UI', size=11, bold=True, color='1F4E78')
        
        # Alternating row colors for better readability
        row_color_1 = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
        row_color_2 = PatternFill(start_color='F8F9FA', end_color='F8F9FA', fill_type='solid')
        
        # Professional group and subtotal styling
        group_fill = PatternFill(start_color='B4C7E7', end_color='B4C7E7', fill_type='solid')
        group_font = Font(name='Segoe UI', size=12, bold=True, color='1F4E78')
        subtotal_fill = PatternFill(start_color='D9E2F3', end_color='D9E2F3', fill_type='solid')
        subtotal_font = Font(name='Segoe UI', size=11, bold=True, color='1F4E78')
        
        # Sắp xếp payslips trước khi lặp
        payslips_sorted = sorted(payslips, key=lambda p: (p.employee_id.department_id.name or 'z_Không có phòng ban', p.employee_id.name or ''))

        # Data rows
        start_data_row = row
        idx = 1 # Khởi tạo STT ở ngoài
        
        # Dùng vòng lặp GROUPBY
        for department, group in groupby(payslips_sorted, key=lambda p: p.employee_id.department_id):
            
            # Khởi tạo TỔNG PHỤ (Subtotal) cho nhóm này
            subtotals = {f"rule_{rule['code']}": 0 for rule in salary_rules}
            subtotals['basic_salary'] = 0 
            subtotals['worked_days'] = 0
            subtotals['leave_days'] = 0
            sub_percentage_counts = {f"rule_{rule['code']}": 0 for rule in salary_rules if rule.get('is_percentage')}
            
            department_name = department.name if department else 'Không có phòng ban'
            payslips_in_group = list(group) # Phải list() hóa group

            # --- IN DÒNG TIÊU ĐỀ PHÒNG BAN ---
            ws.merge_cells(f'A{row}:{last_col_letter}{row}')
            cell_group = ws[f'A{row}']
            cell_group.value = f'📁 {department_name.upper()}'
            cell_group.fill = group_fill
            cell_group.font = group_font
            cell_group.alignment = Alignment(horizontal='left', vertical='center', indent=2)
            
            # Thêm border chuyên nghiệp cho dòng group
            border_group = Border(
                top=Side(style='medium', color='1F4E78'),
                bottom=Side(style='thin', color='2E5C8A'),
                left=Side(style='thin'),
                right=Side(style='thin')
            )
            for col_idx in range(1, last_col_index + 2):
                cell = ws.cell(row=row, column=col_idx)
                cell.border = border_group
                if col_idx > 1:
                    cell.fill = group_fill
            
            ws.row_dimensions[row].height = 28
            row += 1
            
            # --- LẶP QUA CÁC PHIẾU LƯƠNG TRONG NHÓM (PHÒNG BAN) ---
            for payslip in payslips_in_group:
                data = self._get_payslip_data(payslip, salary_rules)
                
                # Alternating row colors for better readability
                row_fill = row_color_1 if idx % 2 == 0 else row_color_2
                
                # STT
                cell_a = ws[f'A{row}']
                cell_a.value = idx
                cell_a.alignment = Alignment(horizontal='center')
                cell_a.border = border
                cell_a.font = data_font
                cell_a.fill = row_fill
                
                # Employee info
                cell_b = ws[f'B{row}']
                cell_b.value = data['employee_code']
                cell_b.border = border
                cell_b.font = data_font
                cell_b.fill = row_fill
                
                cell_c = ws[f'C{row}']
                cell_c.value = data['employee_name']
                cell_c.border = border
                cell_c.font = data_font_bold
                cell_c.fill = row_fill
                
                cell_d = ws[f'D{row}']
                cell_d.value = data['department']
                cell_d.border = border
                cell_d.font = data_font
                cell_d.fill = row_fill
                
                cell_e = ws[f'E{row}']
                cell_e.value = data['job']
                cell_e.border = border
                cell_e.font = data_font
                cell_e.fill = row_fill
                
                # Ghi cột Lương cơ bản (F)
                cell_f = ws[f'F{row}']
                cell_f.value = data.get('basic_salary', 0)
                cell_f.border = border
                cell_f.number_format = '#,##0'
                cell_f.alignment = Alignment(horizontal='right')
                cell_f.font = data_font
                cell_f.fill = row_fill
                subtotals['basic_salary'] += data.get('basic_salary', 0)
                grand_totals['basic_salary'] += data.get('basic_salary', 0)
                
                # Ghi cột Ngày công (G)
                cell_g = ws[f'G{row}']
                cell_g.value = data.get('worked_days', 0)
                cell_g.border = border
                cell_g.number_format = '0'
                cell_g.alignment = Alignment(horizontal='center')
                cell_g.font = data_font
                cell_g.fill = row_fill
                subtotals['worked_days'] += data.get('worked_days', 0)
                grand_totals['worked_days'] += data.get('worked_days', 0)
                
                # Ghi cột Ngày phép (H)
                cell_h = ws[f'H{row}']
                cell_h.value = data.get('leave_days', 0)
                cell_h.border = border
                cell_h.number_format = '0'
                cell_h.alignment = Alignment(horizontal='center')
                cell_h.font = data_font
                cell_h.fill = row_fill
                subtotals['leave_days'] += data.get('leave_days', 0)
                grand_totals['leave_days'] += data.get('leave_days', 0)

                # Số TK NH (I), Tên ngân hàng (J)
                cell_i = ws[f'I{row}']
                cell_i.value = data.get('bank_account', '')
                cell_i.border = border
                cell_i.font = data_font
                cell_i.fill = row_fill
                cell_j = ws[f'J{row}']
                cell_j.value = data.get('bank_name', '')
                cell_j.border = border
                cell_j.font = data_font
                cell_j.fill = row_fill

                # Dynamic salary rule columns
                col_index = 10
                for rule in salary_rules:
                    col_letter = get_column_letter(col_index + 1)
                    rule_key = f"rule_{rule['code']}"
                    value = data.get(rule_key, 0)
                    
                    cell_dynamic = ws[f'{col_letter}{row}']
                    cell_dynamic.value = value
                    
                    # Format based on rule type
                    if rule.get('is_percentage'):
                        cell_dynamic.number_format = '0.##%' #! <<< SỬA LỖI 2: Bỏ ""
                        cell_dynamic.alignment = Alignment(horizontal='center')
                        if value > 0:
                            subtotals[rule_key] += value
                            sub_percentage_counts[rule_key] += 1
                            grand_totals[rule_key] += value
                            grand_percentage_counts[rule_key] += 1
                    else:
                        if rule['code'] in EXACT_FORMAT_CODES:
                            cell_dynamic.number_format = '#,##0.##;-#,##0.##;0'
                        else:
                            cell_dynamic.number_format = '#,##0' 
                        
                        cell_dynamic.alignment = Alignment(horizontal='right')
                        subtotals[rule_key] += value
                        grand_totals[rule_key] += value
                    
                    cell_dynamic.border = border
                    cell_dynamic.font = data_font
                    cell_dynamic.fill = row_fill
                    col_index += 1
                
                # State column
                state_col = get_column_letter(col_index + 1)
                cell_state = ws[f'{state_col}{row}']
                cell_state.value = data['state']
                cell_state.alignment = Alignment(horizontal='center')
                cell_state.border = border
                cell_state.font = data_font
                cell_state.fill = row_fill
                
                idx += 1
                row += 1
            
            # --- KẾT THÚC LẶP PHIẾU LƯƠNG, IN DÒNG TỔNG PHỤ (SUBTOTAL) ---
            ws.merge_cells(f'A{row}:E{row}')
            cell_sub_total_label = ws[f'A{row}']
            cell_sub_total_label.value = f'Tổng {department_name}'
            cell_sub_total_label.font = subtotal_font
            cell_sub_total_label.alignment = Alignment(horizontal='right', vertical='center')
            cell_sub_total_label.fill = subtotal_fill
            cell_sub_total_label.border = border
            
            # Apply border to merged cells (B to E)
            for col in 'BCDE':
                ws[f'{col}{row}'].border = border
                ws[f'{col}{row}'].fill = subtotal_fill
            
            # Ghi tổng phụ Lương cơ bản (Cột F)
            cell_f_sub_total = ws[f'F{row}']
            cell_f_sub_total.value = subtotals.get('basic_salary', 0)
            cell_f_sub_total.number_format = '#,##0'
            cell_f_sub_total.alignment = Alignment(horizontal='right')
            cell_f_sub_total.font = subtotal_font
            cell_f_sub_total.fill = subtotal_fill
            cell_f_sub_total.border = border
            
            # Ghi tổng phụ Ngày công (Cột G)
            cell_g_sub_total = ws[f'G{row}']
            cell_g_sub_total.value = subtotals.get('worked_days', 0)
            cell_g_sub_total.number_format = '0'
            cell_g_sub_total.alignment = Alignment(horizontal='center')
            cell_g_sub_total.font = subtotal_font
            cell_g_sub_total.fill = subtotal_fill
            cell_g_sub_total.border = border
            
            # Ghi tổng phụ Ngày phép (Cột H)
            cell_h_sub_total = ws[f'H{row}']
            cell_h_sub_total.value = subtotals.get('leave_days', 0)
            cell_h_sub_total.number_format = '0'
            cell_h_sub_total.alignment = Alignment(horizontal='center')
            cell_h_sub_total.font = subtotal_font
            cell_h_sub_total.fill = subtotal_fill
            cell_h_sub_total.border = border

            # Cột I, J (Số TK NH, Tên NH) để trống ở dòng tổng phụ
            for col_letter in ('I', 'J'):
                c = ws[f'{col_letter}{row}']
                c.border = border
                c.fill = subtotal_fill

            # Dynamic subtotals
            col_index = 10
            for rule in salary_rules:
                col_letter = get_column_letter(col_index + 1)
                rule_key = f"rule_{rule['code']}"
                cell_dynamic_sub_total = ws[f'{col_letter}{row}']
                
                if rule.get('is_percentage'):
                    count = sub_percentage_counts.get(rule_key, 0)
                    if count > 0:
                        avg = subtotals.get(rule_key, 0) / count
                        cell_dynamic_sub_total.value = avg
                        cell_dynamic_sub_total.number_format = '0.##%' #! <<< SỬA LỖI 2: Bỏ ""
                        cell_dynamic_sub_total.alignment = Alignment(horizontal='center')
                    else:
                        cell_dynamic_sub_total.value = ''
                    cell_dynamic_sub_total.font = subtotal_font
                    cell_dynamic_sub_total.fill = subtotal_fill
                else:
                    cell_dynamic_sub_total.value = subtotals.get(rule_key, 0)
                    
                    if rule['code'] in EXACT_FORMAT_CODES:
                        cell_dynamic_sub_total.number_format = '#,##0.##;-#,##0.##;0'
                    else:
                        cell_dynamic_sub_total.number_format = '#,##0'
                    
                    cell_dynamic_sub_total.alignment = Alignment(horizontal='right')
                    cell_dynamic_sub_total.font = subtotal_font
                    cell_dynamic_sub_total.fill = subtotal_fill
                
                cell_dynamic_sub_total.border = border
                col_index += 1
            
            # State column in subtotal row (empty)
            state_col = get_column_letter(col_index + 1)
            cell_state_sub_total = ws[f'{state_col}{row}']
            cell_state_sub_total.border = border
            cell_state_sub_total.fill = subtotal_fill
            cell_state_sub_total.font = data_font
            
            row += 1 # Tăng row sau khi in TỔNG PHỤ
        
        # --- KẾT THÚC LẶP PHÒNG BAN, IN DÒNG TỔNG CỘNG (GRAND TOTAL) ---
        
        # Add spacing before grand total
        ws.row_dimensions[row].height = 8
        row += 1
        
        # Grand Total row with professional styling and enhanced font
        total_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        total_font = Font(name='Segoe UI', size=13, bold=True, color='FFFFFF')
        border_total = Border(
            left=Side(style='medium'),
            right=Side(style='medium'),
            top=Side(style='medium'),
            bottom=Side(style='medium')
        )
        
        # Merge cells for label (A to E)
        ws.merge_cells(f'A{row}:E{row}')
        cell_total_label = ws[f'A{row}']
        cell_total_label.value = '💰 TỔNG CỘNG (TOÀN BỘ)'
        cell_total_label.font = total_font
        cell_total_label.alignment = Alignment(horizontal='center', vertical='center')
        cell_total_label.fill = total_fill
        cell_total_label.border = border_total
        ws.row_dimensions[row].height = 35
        
        # Apply border to merged cells (B to E)
        for col in 'BCDE':
            ws[f'{col}{row}'].border = border_total
            ws[f'{col}{row}'].fill = total_fill
        
        # Ghi tổng Lương cơ bản (Cột F)
        cell_f_total = ws[f'F{row}']
        cell_f_total.value = grand_totals.get('basic_salary', 0)
        cell_f_total.number_format = '#,##0'
        cell_f_total.alignment = Alignment(horizontal='right')
        cell_f_total.font = total_font
        cell_f_total.fill = total_fill
        cell_f_total.border = border_total
        
        # Ghi tổng Ngày công (Cột G)
        cell_g_total = ws[f'G{row}']
        cell_g_total.value = grand_totals.get('worked_days', 0)
        cell_g_total.number_format = '0'
        cell_g_total.alignment = Alignment(horizontal='center')
        cell_g_total.font = total_font
        cell_g_total.fill = total_fill
        cell_g_total.border = border_total
        
        # Ghi tổng Ngày phép (Cột H)
        cell_h_total = ws[f'H{row}']
        cell_h_total.value = grand_totals.get('leave_days', 0)
        cell_h_total.number_format = '0'
        cell_h_total.alignment = Alignment(horizontal='center')
        cell_h_total.font = total_font
        cell_h_total.fill = total_fill
        cell_h_total.border = border_total

        # Cột I, J (Số TK NH, Tên NH) để trống ở dòng tổng cộng
        for col_letter in ('I', 'J'):
            c = ws[f'{col_letter}{row}']
            c.border = border_total
            c.fill = total_fill

        # Dynamic totals
        col_index = 10
        for rule in salary_rules:
            col_letter = get_column_letter(col_index + 1)
            rule_key = f"rule_{rule['code']}"
            cell_dynamic_total = ws[f'{col_letter}{row}']
            
            if rule.get('is_percentage'):
                count = grand_percentage_counts.get(rule_key, 0)
                if count > 0:
                    avg = grand_totals.get(rule_key, 0) / count
                    cell_dynamic_total.value = avg
                    cell_dynamic_total.number_format = '0.##%'
                    cell_dynamic_total.alignment = Alignment(horizontal='center')
                else:
                    cell_dynamic_total.value = ''
                cell_dynamic_total.font = total_font
                cell_dynamic_total.fill = total_fill
            else:
                cell_dynamic_total.value = grand_totals.get(rule_key, 0)
                
                if rule['code'] in EXACT_FORMAT_CODES:
                    cell_dynamic_total.number_format = '#,##0.##;-#,##0.##;0'
                else:
                    cell_dynamic_total.number_format = '#,##0'
                
                cell_dynamic_total.alignment = Alignment(horizontal='right')
                cell_dynamic_total.font = total_font
                cell_dynamic_total.fill = total_fill
            
            cell_dynamic_total.border = border_total
            col_index += 1
        
        # State column in total row (empty)
        state_col = get_column_letter(col_index + 1)
        cell_state_total = ws[f'{state_col}{row}']
        cell_state_total.border = border_total
        cell_state_total.fill = total_fill
        
        
        # Gọi hàm tạo biểu đồ
        self._create_chart_sheet(wb, salary_rules, grand_totals)
        
        # === THIẾT LẬP IN ẤN CHUYÊN NGHIỆP ===
        # Page setup for main sheet
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0  # Allow multiple pages vertically
        
        # Print options
        ws.print_options.horizontalCentered = True
        ws.print_options.gridLines = False
        
        # Margins (in inches)
        ws.page_margins.left = 0.5
        ws.page_margins.right = 0.5
        ws.page_margins.top = 0.75
        ws.page_margins.bottom = 0.75
        ws.page_margins.header = 0.3
        ws.page_margins.footer = 0.3
        
        # Header and Footer
        ws.oddHeader.center.text = f"&B&16{self.company_id.name}"
        ws.oddFooter.left.text = f"&B{self.struct_id.name}"
        ws.oddFooter.center.text = "&BPage &P of &N"
        ws.oddFooter.right.text = f"&B{datetime.now().strftime('%d/%m/%Y')}"
        
        # Save to bytes
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Generate filename
        date_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'BangLuong_{self.company_id.name}_{date_str}.xlsx'
        
        # Update wizard
        self.write({
            'excel_file': base64.b64encode(output.read()),
            'excel_filename': filename,
        })
        
        # Return download action
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/hr.payslip.report.wizard/{self.id}/excel_file/{filename}?download=true',
            'target': 'self',
        }

    #! <<< HÀM TẠO BIỂU ĐỒ CHUYÊN NGHIỆP >>>
    def _create_chart_sheet(self, wb, salary_rules, totals):
        """
        Tạo một sheet mới với biểu đồ chuyên nghiệp và tổng hợp dữ liệu
        """
        ws_chart = wb.create_sheet("📊 Biểu đồ & Thống kê")
        
        #! <<< DANH SÁCH LOẠI TRỪ THEO MÃ (CODE) >>>
        CHART_EXCLUDE_CODES = [
            'HSK',        # Hệ số K
            'HTCV_LD',    # Điểm HTCV Lắp đặt
            'HTCV_BT',    # Điểm HTCV Bảo trì
            'HTCV_TTB',   # Điểm HTCV Thu thuê bao
            'WSR_DIRECT', # Tỷ lệ HTCV
            'WSR_LEAVE',  # Tỷ lệ HTCV
            'NPT',
        ]
        
        #! <<< DANH SÁCH LOẠI TRỪ THEO TÊN (NAME) >>>
        CHART_EXCLUDE_NAMES = [
            'Số người phụ thuộc',
        ]
        
        # === PHẦN 1: TIÊU ĐỀ VÀ THÔNG TIN TỔNG QUAN ===
        row = 1
        
        # Title with professional font
        ws_chart.merge_cells(f'A{row}:E{row}')
        title_cell = ws_chart[f'A{row}']
        title_cell.value = f'📊 PHÂN TÍCH CHI PHÍ LƯƠNG THÁNG {self.payroll_period.strftime("%m/%Y")}'
        title_cell.font = Font(name='Segoe UI', size=18, bold=True, color='FFFFFF')
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        title_cell.fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
        ws_chart.row_dimensions[row].height = 40
        row += 2
        
        # Summary cards with enhanced typography
        payslips = self._get_payslips()
        total_salary = sum(totals.get(f"rule_{rule['code']}", 0) for rule in salary_rules if not rule.get('is_percentage'))
        total_salary += totals.get('basic_salary', 0)
        
        summary_data = [
            ('👥 Tổng nhân viên', len(payslips.mapped('employee_id'))),
            ('📄 Tổng phiếu lương', len(payslips)),
            ('💰 Tổng chi phí', total_salary),
            ('💵 Trung bình/người', total_salary / len(payslips.mapped('employee_id')) if payslips else 0),
        ]
        
        for i, (label, value) in enumerate(summary_data):
            cell = ws_chart.cell(row=row, column=i+1)
            cell.value = label
            cell.font = Font(name='Segoe UI', size=11, bold=True, color='1F4E78')
            cell.fill = PatternFill(start_color='E7F3FF', end_color='E7F3FF', fill_type='solid')
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = Border(
                left=Side(style='thin'), right=Side(style='thin'),
                top=Side(style='thin'), bottom=Side(style='thin')
            )
            
            cell_val = ws_chart.cell(row=row+1, column=i+1)
            cell_val.value = value
            cell_val.font = Font(name='Segoe UI', size=16, bold=True, color='1F4E78')
            cell_val.fill = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
            cell_val.alignment = Alignment(horizontal='center', vertical='center')
            if i >= 2:  # Currency columns
                cell_val.number_format = '#,##0'
            cell_val.border = Border(
                left=Side(style='thin'), right=Side(style='thin'),
                top=Side(style='thin'), bottom=Side(style='thin')
            )
        
        ws_chart.row_dimensions[row].height = 20
        ws_chart.row_dimensions[row+1].height = 25
        row += 3
        
        # === PHẦN 2: DỮ LIỆU CHO BIỂU ĐỒ ===
        chart_start_row = row
        
        # 1. Định nghĩa dữ liệu cho biểu đồ
        chart_data = []
        
        # Thêm Lương cơ bản
        chart_data.append(('Lương cơ bản', totals.get('basic_salary', 0)))
        
        # Thêm các quy tắc lương động
        for rule in salary_rules:
            name = rule['name']
            if isinstance(name, str) and name.startswith('{'):
                try:
                    name_dict = json.loads(name)
                    name = name_dict.get('vi_VN') or name_dict.get('en_US') or rule['code']
                except:
                    name = rule['code']

            is_excluded = False
            if rule['code'] in CHART_EXCLUDE_CODES:
                is_excluded = True
            
            if not is_excluded:
                normalized_name = name.strip().lower()
                for exclude_name in CHART_EXCLUDE_NAMES:
                    if normalized_name == exclude_name.lower():
                        is_excluded = True
                        break
            
            if not rule.get('is_percentage') and not is_excluded:
                rule_key = f"rule_{rule['code']}"
                chart_data.append((name, totals.get(rule_key, 0)))

        # 2. Ghi dữ liệu nguồn với professional typography
        header_row = row
        ws_chart[f'A{row}'] = 'Hạng mục'
        ws_chart[f'B{row}'] = 'Tổng cộng (VNĐ)'
        ws_chart[f'C{row}'] = 'Tỷ trọng (%)'
        
        for col in ['A', 'B', 'C']:
            cell = ws_chart[f'{col}{row}']
            cell.font = Font(name='Segoe UI', size=12, bold=True, color='FFFFFF')
            cell.fill = PatternFill(start_color='2E5C8A', end_color='2E5C8A', fill_type='solid')
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = Border(
                left=Side(style='thin'), right=Side(style='thin'),
                top=Side(style='thin'), bottom=Side(style='thin')
            )
        
        ws_chart.column_dimensions['A'].width = 38
        ws_chart.column_dimensions['B'].width = 22
        ws_chart.column_dimensions['C'].width = 16
        ws_chart.row_dimensions[row].height = 28
        row += 1
        
        data_start_row = row
        total_amount = sum(v for _, v in chart_data)
        
        for idx, (name, value) in enumerate(chart_data):
            ws_chart[f'A{row}'] = name
            ws_chart[f'B{row}'] = value
            ws_chart[f'C{row}'] = value / total_amount if total_amount > 0 else 0
            
            # Alternating colors
            fill_color = 'FFFFFF' if idx % 2 == 0 else 'F8F9FA'
            
            for col in ['A', 'B', 'C']:
                cell = ws_chart[f'{col}{row}']
                cell.font = Font(name='Segoe UI', size=11, color='2C3E50')
                cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type='solid')
                cell.border = Border(
                    left=Side(style='thin'), right=Side(style='thin'),
                    top=Side(style='thin'), bottom=Side(style='thin')
                )
            
            ws_chart[f'A{row}'].alignment = Alignment(horizontal='left', indent=1)
            ws_chart[f'B{row}'].number_format = '#,##0'
            ws_chart[f'B{row}'].alignment = Alignment(horizontal='right')
            ws_chart[f'C{row}'].number_format = '0.0%'
            ws_chart[f'C{row}'].alignment = Alignment(horizontal='center')
            ws_chart.row_dimensions[row].height = 22
            
            row += 1
        
        # Total row with enhanced typography
        ws_chart[f'A{row}'] = 'TỔNG CỘNG'
        ws_chart[f'B{row}'] = total_amount
        ws_chart[f'C{row}'] = 1.0
        
        for col in ['A', 'B', 'C']:
            cell = ws_chart[f'{col}{row}']
            cell.font = Font(name='Segoe UI', size=12, bold=True, color='1F4E78')
            cell.fill = PatternFill(start_color='D9E2F3', end_color='D9E2F3', fill_type='solid')
            cell.border = Border(
                left=Side(style='medium'), right=Side(style='medium'),
                top=Side(style='medium'), bottom=Side(style='medium')
            )
        
        ws_chart[f'A{row}'].alignment = Alignment(horizontal='center')
        ws_chart[f'B{row}'].number_format = '#,##0'
        ws_chart[f'B{row}'].alignment = Alignment(horizontal='right')
        ws_chart[f'C{row}'].number_format = '0.0%'
        ws_chart[f'C{row}'].alignment = Alignment(horizontal='center')
        ws_chart.row_dimensions[row].height = 28

        # === PHẦN 3: TẠO BIỂU ĐỒ CHUYÊN NGHIỆP ===
        chart = BarChart()
        chart.type = "col"  # Column chart instead of bar
        chart.title = 'Phân bổ chi phí lương'
        chart.style = 11
        
        # Data reference
        data = Reference(ws_chart, min_col=2, min_row=header_row, max_row=row-1, max_col=2)
        cats = Reference(ws_chart, min_col=1, min_row=data_start_row, max_row=row-1)
        
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        
        # Customize chart appearance
        chart.legend = None
        chart.y_axis.title = 'Số tiền (VNĐ)'
        chart.y_axis.number_format = '#,##0'
        chart.y_axis.majorGridlines.spPr = None  # Remove gridlines for cleaner look
        chart.x_axis.tickLblSkip = 1
        
        # Adjust size for better visibility
        chart.width = 20
        chart.height = 12
        
        # Add data labels
        chart.dataLabels = DataLabelList()
        chart.dataLabels.showVal = True
        chart.dataLabels.showCatName = False
        
        # Position chart
        ws_chart.add_chart(chart, "E1")
        
        return True