# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrStaffingPlan(models.Model):
    """Kế hoạch định biên nhân sự"""
    _name = 'hr.staffing.plan'
    _description = 'Kế hoạch định biên'
    _order = 'year desc, id desc'
    _rec_name = 'code'

    code = fields.Char(
        string='Mã kế hoạch',
        readonly=True,
        copy=False,
        default='Mới',
        help='Mã kế hoạch tự sinh'
    )
    
    decision_number = fields.Char(
        string='Số quyết định',
        required=True,
        help='Số hiệu quyết định định biên'
    )
    
    decision_date = fields.Date(
        string='Ngày ký',
        required=True,
        help='Ngày ký quyết định định biên'
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company,
        help='Công ty áp dụng kế hoạch định biên'
    )
    
    year = fields.Integer(
        string='Năm',
        required=True,
        default=lambda self: fields.Date.today().year,
        help='Năm áp dụng kế hoạch định biên'
    )
    
    line_ids = fields.One2many(
        'hr.staffing.plan.line',
        'plan_id',
        string='Danh sách định biên',
        help='Chi tiết định biên theo từng phòng ban'
    )
    
    total_staffing = fields.Integer(
        string='Tổng số định biên',
        compute='_compute_totals',
        store=True,
        help='Tổng số định biên của tất cả phòng ban'
    )
    
    total_actual = fields.Integer(
        string='Tổng số thực tế',
        compute='_compute_totals',
        store=True,
        help='Tổng số nhân sự thực tế của tất cả phòng ban'
    )
    
    status = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã duyệt'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái', default='draft', required=True)
    
    description = fields.Text(
        string='Ghi chú',
        help='Ghi chú thêm về kế hoạch định biên'
    )
    
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_staffing_plan_attachment_rel',
        'plan_id',
        'attachment_id',
        string='File đính kèm',
        help='Tệp đính kèm quyết định'
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', 'Mới') == 'Mới':
                vals['code'] = self.env['ir.sequence'].next_by_code('hr.staffing.plan') or 'Mới'
        return super().create(vals_list)
    
    @api.depends('line_ids', 'line_ids.staffing_count', 'line_ids.actual_count')
    def _compute_totals(self):
        for record in self:
            record.total_staffing = sum(record.line_ids.mapped('staffing_count'))
            record.total_actual = sum(record.line_ids.mapped('actual_count'))
    
    def action_confirm(self):
        """Xác nhận kế hoạch định biên"""
        self.write({'status': 'confirmed'})
    
    def action_cancel(self):
        """Hủy kế hoạch định biên"""
        self.write({'status': 'cancelled'})
    
    def action_draft(self):
        """Đưa về nháp"""
        self.write({'status': 'draft'})
    
    def action_download_attachment(self):
        """Tải file đính kèm"""
        self.ensure_one()
        if self.attachment_ids:
            # Nếu có nhiều file, tải file đầu tiên
            attachment = self.attachment_ids[0]
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'self',
            }
        return False    
    def action_export_template(self):
        """Xuất template Excel với danh sách phòng ban để nhập định biên"""
        self.ensure_one()
        
        import io
        import base64
        
        try:
            import xlsxwriter
        except ImportError:
            raise ValidationError("Vui lòng cài đặt thư viện xlsxwriter: pip install xlsxwriter")
        
        # Tạo file Excel
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Định biên')
        
        # Định dạng
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        cell_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter',
        })
        number_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        
        # Header
        worksheet.write(0, 0, 'STT', header_format)
        worksheet.write(0, 1, 'Mã phòng ban', header_format)
        worksheet.write(0, 2, 'Tên phòng ban', header_format)
        worksheet.write(0, 3, 'Định biên', header_format)
        worksheet.write(0, 4, 'Nhân sự hiện tại', header_format)
        
        # Cột width
        worksheet.set_column(0, 0, 8)   # STT
        worksheet.set_column(1, 1, 15)  # Mã PB
        worksheet.set_column(2, 2, 40)  # Tên PB
        worksheet.set_column(3, 3, 12)  # Định biên
        worksheet.set_column(4, 4, 18)  # Nhân sự hiện tại
        
        # Lấy danh sách phòng ban theo công ty
        departments = self.env['hr.department'].search([
            '|',
            ('company_id', '=', self.company_id.id),
            ('company_id', '=', False),
        ], order='complete_name')
        
        from datetime import date
        year = self.year
        year_end = date(year, 12, 31)
        year_start = date(year, 1, 1)
        
        row = 1
        for idx, dept in enumerate(departments, 1):
            # Đếm nhân sự hiện tại của phòng ban
            employees = self.env['hr.employee'].with_context(active_test=False).search([
                ('department_id', '=', dept.id),
            ])
            
            actual_count = 0
            for emp in employees:
                join_date = emp.joining_date or (emp.create_date.date() if emp.create_date else None)
                resign_date = emp.resign_date if hasattr(emp, 'resign_date') else None
                
                if join_date and join_date <= year_end:
                    if not resign_date or resign_date >= year_start:
                        actual_count += 1
            
            worksheet.write(row, 0, idx, number_format)
            worksheet.write(row, 1, dept.id, number_format)  # Mã PB (ID) để import
            worksheet.write(row, 2, dept.name, cell_format)  # Chỉ tên phòng ban
            worksheet.write(row, 3, 0, number_format)  # Định biên - để người dùng nhập
            worksheet.write(row, 4, actual_count, number_format)
            row += 1
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        filename = f'Template_Dinh_Bien_{self.code}_{self.year}.xlsx'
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
    
    def action_import_wizard(self):
        """Mở wizard import dữ liệu định biên"""
        self.ensure_one()
        return {
            'name': 'Import Định biên',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.staffing.plan.import.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_plan_id': self.id,
            }
        }


class HrStaffingPlanImportWizard(models.TransientModel):
    """Wizard import dữ liệu định biên từ Excel"""
    _name = 'hr.staffing.plan.import.wizard'
    _description = 'Import Định biên'

    plan_id = fields.Many2one(
        'hr.staffing.plan',
        string='Kế hoạch định biên',
        required=True
    )
    
    file_data = fields.Binary(
        string='File Excel',
        required=True,
        help='Chọn file Excel template đã điền định biên'
    )
    
    file_name = fields.Char(string='Tên file')

    def action_import(self):
        """Import dữ liệu từ file Excel"""
        self.ensure_one()
        
        import base64
        import io
        
        try:
            import openpyxl
        except ImportError:
            raise ValidationError("Vui lòng cài đặt thư viện openpyxl: pip install openpyxl")
        
        if not self.file_data:
            raise ValidationError("Vui lòng chọn file Excel!")
        
        # Đọc file Excel
        file_content = base64.b64decode(self.file_data)
        workbook = openpyxl.load_workbook(io.BytesIO(file_content))
        worksheet = workbook.active
        
        # Xóa các line cũ
        self.plan_id.line_ids.unlink()
        
        # Đọc dữ liệu từ row 2 (row 1 là header)
        lines_to_create = []
        sequence = 0
        
        for row in worksheet.iter_rows(min_row=2, values_only=True):
            if not row or not row[1]:  # Bỏ qua dòng trống
                continue
            
            stt = row[0]
            dept_id = row[1]  # Mã phòng ban (ID)
            staffing_count = row[3] if len(row) > 3 and row[3] else 0
            
            # Kiểm tra phòng ban tồn tại
            department = self.env['hr.department'].browse(int(dept_id))
            if not department.exists():
                continue
            
            # Bỏ qua nếu định biên = 0
            if not staffing_count or staffing_count <= 0:
                continue
            
            sequence += 10
            lines_to_create.append({
                'plan_id': self.plan_id.id,
                'sequence': sequence,
                'department_id': department.id,
                'staffing_count': int(staffing_count),
            })
        
        # Tạo các line
        if lines_to_create:
            self.env['hr.staffing.plan.line'].create(lines_to_create)
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công',
                'message': f'Đã import {len(lines_to_create)} phòng ban vào kế hoạch định biên.',
                'type': 'success',
                'sticky': False,
            }
        }

class HrStaffingPlanLine(models.Model):
    """Chi tiết định biên theo phòng ban"""
    _name = 'hr.staffing.plan.line'
    _description = 'Chi tiết định biên'
    _order = 'sequence, id'

    sequence = fields.Integer(
        string='STT',
        default=10,
        help='Thứ tự hiển thị'
    )
    
    plan_id = fields.Many2one(
        'hr.staffing.plan',
        string='Kế hoạch',
        required=True,
        ondelete='cascade'
    )
    
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        required=True,
        help='Phòng ban được định biên'
    )
    
    department_name = fields.Char(
        string='Tên phòng ban',
        related='department_id.name',
        help='Chỉ tên phòng ban (không bao gồm parent)'
    )
    
    staffing_count = fields.Integer(
        string='Định biên',
        required=True,
        default=0,
        help='Số lượng nhân sự định biên cho phòng ban'
    )
    
    actual_count = fields.Integer(
        string='Thực tế',
        compute='_compute_actual_count',
        store=True,
        help='Số lượng nhân sự thực tế hiện có trong phòng ban'
    )
    
    difference = fields.Integer(
        string='Chênh lệch',
        compute='_compute_difference',
        store=True,
        help='Chênh lệch giữa định biên và thực tế'
    )
    @api.depends('department_id', 'plan_id', 'plan_id.year')
    def _compute_actual_count(self):
        """
        Đếm số nhân sự thực tế trong phòng ban theo năm định biên.
        - Nhân viên có ngày vào làm <= 31/12 của năm định biên
        - Và chưa nghỉ việc hoặc ngày nghỉ việc >= 01/01 của năm định biên
        """
        from datetime import date
        
        for line in self:
            if line.department_id and line.plan_id and line.plan_id.year:
                year = line.plan_id.year
                # Ngày cuối năm định biên
                year_end = date(year, 12, 31)
                # Ngày đầu năm định biên
                year_start = date(year, 1, 1)
                
                # Đếm nhân viên:
                # 1. Thuộc phòng ban này
                # 2. Ngày vào làm (joining_date) <= 31/12 năm định biên
                # 3. Chưa nghỉ việc (resign_date = False) HOẶC nghỉ việc sau 01/01 năm định biên
                
                # Lấy tất cả nhân viên (kể cả inactive nếu đã nghỉ trong năm)
                employees = self.env['hr.employee'].with_context(active_test=False).search([
                    ('department_id', '=', line.department_id.id),
                ])
                
                count = 0
                for emp in employees:
                    # Lấy ngày vào làm (ưu tiên joining_date, fallback create_date)
                    join_date = emp.joining_date or (emp.create_date.date() if emp.create_date else None)
                    resign_date = emp.resign_date if hasattr(emp, 'resign_date') else None
                    
                    # Kiểm tra nhân viên có làm việc trong năm định biên không
                    if join_date and join_date <= year_end:
                        # Nếu chưa nghỉ việc hoặc nghỉ việc sau ngày đầu năm
                        if not resign_date or resign_date >= year_start:
                            count += 1
                
                line.actual_count = count
            else:
                line.actual_count = 0
    
    @api.depends('staffing_count', 'actual_count')
    def _compute_difference(self):
        """Tính chênh lệch"""
        for line in self:
            line.difference = line.actual_count - line.staffing_count


class HrStaffingPlanExportWizard(models.TransientModel):
    """Wizard xuất báo cáo định biên ra Excel"""
    _name = 'hr.staffing.plan.export.wizard'
    _description = 'Xuất báo cáo Định biên'

    year = fields.Integer(
        string='Năm',
        default=lambda self: fields.Date.today().year,
        help='Lọc theo năm định biên'
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        help='Lọc theo công ty'
    )
    
    status = fields.Selection([
        ('all', 'Tất cả'),
        ('draft', 'Nháp'),
        ('confirmed', 'Đã duyệt'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái', default='confirmed')
    
    date_from = fields.Date(
        string='Từ ngày ký',
        help='Lọc từ ngày ký quyết định'
    )
    
    date_to = fields.Date(
        string='Đến ngày ký',
        help='Lọc đến ngày ký quyết định'
    )

    def _count_employees_by_date(self, department_id, as_of_date):
        """
        Đếm số nhân sự thực tế trong phòng ban tính đến một ngày cụ thể.
        - Nhân viên có ngày vào làm <= as_of_date
        - Và chưa nghỉ việc hoặc ngày nghỉ việc > as_of_date
        """
        if not department_id or not as_of_date:
            return 0
        
        employees = self.env['hr.employee'].with_context(active_test=False).search([
            ('department_id', '=', department_id),
        ])
        
        count = 0
        for emp in employees:
            # Lấy ngày vào làm
            join_date = emp.joining_date or (emp.create_date.date() if emp.create_date else None)
            resign_date = emp.resign_date if hasattr(emp, 'resign_date') else None
            
            # Kiểm tra nhân viên có làm việc tại thời điểm as_of_date không
            if join_date and join_date <= as_of_date:
                # Nếu chưa nghỉ việc hoặc nghỉ việc sau as_of_date
                if not resign_date or resign_date > as_of_date:
                    count += 1
        
        return count

    def action_export(self):
        """Xuất báo cáo định biên ra Excel"""
        self.ensure_one()
        
        import io
        import base64
        from datetime import date
        
        try:
            import xlsxwriter
        except ImportError:
            from odoo.exceptions import ValidationError
            raise ValidationError("Vui lòng cài đặt thư viện xlsxwriter: pip install xlsxwriter")
        
        # Xác định ngày tính nhân sự thực tế
        # Nếu có date_to thì dùng date_to, ngược lại dùng ngày hiện tại
        calculation_date = self.date_to or fields.Date.today()
        
        # Tìm các phiếu định biên theo điều kiện
        domain = []
        
        if self.year:
            domain.append(('year', '=', self.year))
        
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        
        if self.status and self.status != 'all':
            domain.append(('status', '=', self.status))
        
        if self.date_from:
            domain.append(('decision_date', '>=', self.date_from))
        
        if self.date_to:
            domain.append(('decision_date', '<=', self.date_to))
        
        plans = self.env['hr.staffing.plan'].search(domain, order='year desc, code')
        
        if not plans:
            from odoo.exceptions import ValidationError
            raise ValidationError("Không tìm thấy dữ liệu định biên theo điều kiện lọc!")
        
        # Tạo file Excel
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # Định dạng
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'center',
            'valign': 'vcenter',
        })
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        cell_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter',
        })
        number_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        
        # Tạo worksheet
        ws = workbook.add_worksheet('Báo cáo Định biên')
        
        # Title - hiển thị ngày tính nhân sự
        calc_date_str = calculation_date.strftime('%d/%m/%Y')
        ws.merge_range('A1:E1', f'BÁO CÁO ĐỊNH BIÊN NHÂN SỰ (Tính đến: {calc_date_str})', title_format)
        ws.set_row(0, 25)
        
        # Headers: STT - Phòng Ban - Định biên - Nhân sự hiện tại - Chênh lệch
        headers = ['STT', 'Phòng ban', 'Định biên', 'Nhân sự hiện tại', 'Chênh lệch']
        for col, header in enumerate(headers):
            ws.write(2, col, header, header_format)
        
        # Column widths
        ws.set_column(0, 0, 8)   # STT
        ws.set_column(1, 1, 45)  # Phòng ban
        ws.set_column(2, 2, 12)  # Định biên
        ws.set_column(3, 3, 18)  # Nhân sự hiện tại
        ws.set_column(4, 4, 12)  # Chênh lệch
        
        # Data - Gộp tất cả phòng ban từ các phiếu định biên
        # Sử dụng dict để gộp định biên theo phòng ban (lấy giá trị mới nhất)
        dept_data = {}
        
        for plan in plans:
            for line in plan.line_ids:
                dept_id = line.department_id.id
                dept_name = line.department_name or line.department_id.name or ''
                
                # Tính nhân sự thực tế theo calculation_date
                actual = self._count_employees_by_date(dept_id, calculation_date)
                
                # Lưu/Cập nhật dữ liệu (ghi đè nếu đã có - lấy phiếu mới nhất)
                dept_data[dept_id] = {
                    'name': dept_name,
                    'staffing': line.staffing_count,
                    'actual': actual,
                    'difference': actual - line.staffing_count,
                }
        
        # Ghi dữ liệu ra Excel
        row = 3
        for idx, (dept_id, data) in enumerate(dept_data.items(), 1):
            ws.write(row, 0, idx, number_format)
            ws.write(row, 1, data['name'], cell_format)
            ws.write(row, 2, data['staffing'], number_format)
            ws.write(row, 3, data['actual'], number_format)
            ws.write(row, 4, data['difference'], number_format)
            row += 1
        
        # Tổng cộng
        total_row = row
        ws.write(total_row, 0, '', header_format)
        ws.write(total_row, 1, 'TỔNG CỘNG', header_format)
        ws.write(total_row, 2, sum(d['staffing'] for d in dept_data.values()), header_format)
        ws.write(total_row, 3, sum(d['actual'] for d in dept_data.values()), header_format)
        ws.write(total_row, 4, sum(d['difference'] for d in dept_data.values()), header_format)
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        filename = f'Bao_Cao_Dinh_Bien_{calculation_date.strftime("%Y%m%d")}.xlsx'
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
