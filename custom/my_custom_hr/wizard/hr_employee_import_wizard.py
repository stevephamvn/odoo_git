# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import base64
import io
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)

try:
    import openpyxl
except ImportError:
    _logger.warning("openpyxl not installed. Please install it: pip install openpyxl")
    openpyxl = None


class HrEmployeeImportWizard(models.TransientModel):
    _name = 'hr.employee.import.wizard'
    _description = 'Wizard nhập thông tin nhân viên từ Excel'

    file_data = fields.Binary(
        string='File Excel',
        required=True,
        help='Chọn file Excel theo mẫu đã tải'
    )
    file_name = fields.Char(string='Tên file')
    
    update_existing = fields.Boolean(
        string='Cập nhật nhân viên đã tồn tại',
        default=True,
        help='Nếu tìm thấy nhân viên theo Mã NV hoặc CCCD, sẽ cập nhật thông tin thay vì tạo mới'
    )
    
    skip_errors = fields.Boolean(
        string='Bỏ qua dòng lỗi',
        default=False,
        help='Tiếp tục import các dòng khác nếu có dòng bị lỗi'
    )
    
    import_result = fields.Text(
        string='Kết quả import',
        readonly=True
    )
    
    state = fields.Selection([
        ('upload', 'Tải file'),
        ('preview', 'Xem trước'),
        ('done', 'Hoàn thành'),
    ], string='Trạng thái', default='upload')
    
    preview_line_ids = fields.One2many(
        'hr.employee.import.wizard.line',
        'wizard_id',
        string='Dữ liệu xem trước'
    )
    
    total_rows = fields.Integer(string='Tổng số dòng', readonly=True)
    success_count = fields.Integer(string='Thành công', readonly=True)
    error_count = fields.Integer(string='Lỗi', readonly=True)
    update_count = fields.Integer(string='Cập nhật', readonly=True)
    create_count = fields.Integer(string='Tạo mới', readonly=True)

    def _get_field_mapping(self):
        """Map tên cột Excel với tên field trong model"""
        return {
            # Header fields
            'Họ và tên (*)': ('name', 'text', True),
            'Mã nhân viên': ('x_manhanvien', 'text', False),
            'Công ty': ('company_id', 'many2one', False),
            'Phòng ban': ('department_id', 'many2one', False),
            'Chức vụ chính quyền': ('job_id', 'many2one', False),
            'Ngày vào làm': ('joining_date', 'date', False),
            'Trạng thái': ('x_trang_thai_id', 'many2one', False),
            'Vị trí hồ sơ tài liệu': ('x_vi_tri_ho_so_id', 'many2one', False),
            'Mã lưu hồ sơ nhân viên': ('x_ma_luu_ho_so', 'text', False),
            'Email công việc': ('work_email', 'text', False),
            'Điện thoại di động': ('mobile_phone', 'text', False),
            'Điện thoại công việc': ('work_phone', 'text', False),
            
            # General info fields
            'Số CCCD (*)': ('identification_id', 'text', True),
            'Ngày cấp CCCD': ('x_identification_issue_date', 'date', False),
            'Nơi cấp CCCD': ('x_identification_issue_place', 'text', False),
            'Ngày sinh': ('birthday', 'date', False),
            'Nơi sinh': ('place_of_birth', 'text', False),
            'Giới tính': ('gender', 'selection', False),
            'Quốc tịch': ('country_id', 'many2one', False),
            'Quê quán': ('x_nguyen_quan', 'text', False),
            'Dân tộc': ('x_dan_toc', 'text', False),
            'Tôn giáo': ('x_ton_giao', 'text', False),
            'Địa chỉ thường trú': ('private_street', 'text', False),
            'Địa chỉ tạm trú': ('x_tt_street', 'text', False),
            'Thành phần gia đình': ('x_thanhphangiadinh', 'selection', False),
            'Nghề nghiệp trước khi tuyển dụng': ('x_nghenghieptruoc', 'selection', False),
            'Trình độ văn hóa': ('x_trinh_do_van_hoa', 'selection', False),
            'Học hàm, học vị cao nhất': ('certificate', 'selection', False),
            'Chuyên ngành chính': ('x_chuyen_nganh', 'text', False),
            'Trình độ ngoại ngữ': ('x_trinh_do_ngoai_ngu', 'text', False),
            
            # Work info fields
            'Chức vụ Đảng': ('x_chuc_vu_dang_id', 'many2one', False),
            'Ngày vào Đảng': ('x_ngay_vao_dang', 'date', False),
            'Ngày chính thức (Đảng)': ('x_ngay_chinh_thuc', 'date', False),
            'Trình độ chính trị': ('x_trinh_do_chinh_tri', 'selection', False),
            'Chức vụ Công đoàn': ('x_chuc_vu_cong_doan_id', 'many2one', False),
            'Ngày vào Công đoàn': ('x_ngay_vao_cong_doan', 'date', False),
            'Chức vụ Đoàn TNCS HCM': ('x_chuc_vu_doan_tncs_hcm', 'selection', False),
            'Ngày vào Đoàn': ('x_ngay_vao_doan', 'date', False),
            'Chức vụ Hội CCB': ('x_chuc_vu_hoi_ccb', 'selection', False),
            'Ngày nhập ngũ': ('x_ngay_nhap_ngu', 'date', False),
            'Ngày xuất ngũ (lý do)': ('x_ngay_xuat_ngu_ly_do', 'text', False),
            'Số sổ BHXH': ('ssnid', 'text', False),
            'Ngày cấp BHXH': ('x_ssnid_issue_date', 'date', False),
            'Nơi cấp BHXH': ('x_ssnid_issue_place', 'text', False),
            'Số tài khoản ngân hàng': ('bank_acc_number', 'text', False),
            'Tên ngân hàng': ('bank_name', 'text', False),
            'Chi nhánh ngân hàng': ('bank_branch', 'text', False),
            'Chủ tài khoản': ('bank_acc_holder_name', 'text', False),
        }

    def _get_selection_mapping(self):
        """Map giá trị hiển thị với mã selection"""
        Employee = self.env['hr.employee']
        mappings = {}
        
        # Gender
        mappings['gender'] = {
            'Nam': 'male',
            'Nữ': 'female',
            'Khác': 'other',
            'male': 'male',
            'female': 'female',
            'other': 'other',
        }
        
        # Các selection field khác
        selection_fields = [
            'x_trinh_do_van_hoa',
            'x_thanhphangiadinh',
            'x_nghenghieptruoc',
            'x_trinh_do_chinh_tri',
            'x_chuc_vu_doan_tncs_hcm',
            'x_chuc_vu_hoi_ccb',
            'certificate',
        ]
        
        for field_name in selection_fields:
            field = Employee._fields.get(field_name)
            if field and field.selection:
                selection = field.selection
                if callable(selection):
                    selection = selection(Employee)
                mappings[field_name] = {}
                for code, display in selection:
                    mappings[field_name][display] = code
                    mappings[field_name][code] = code  # Cho phép nhập cả mã
        
        return mappings

    def _parse_date(self, value):
        """Chuyển đổi giá trị ngày từ Excel"""
        if not value:
            return False
        
        if isinstance(value, datetime):
            return value.date()
        
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return False
            
            # Thử các định dạng ngày phổ biến
            date_formats = [
                '%d/%m/%Y',
                '%d-%m-%Y',
                '%Y-%m-%d',
                '%d/%m/%y',
                '%d-%m-%y',
            ]
            
            for fmt in date_formats:
                try:
                    return datetime.strptime(value, fmt).date()
                except ValueError:
                    continue
            
            raise ValueError(f"Không thể chuyển đổi ngày: {value}")
        
        return False

    def _find_many2one_record(self, field_name, value):
        """Tìm bản ghi Many2one theo tên"""
        if not value or (isinstance(value, str) and not value.strip()):
            return False
        
        value = str(value).strip()
        
        # Mapping field -> model
        field_model_mapping = {
            'company_id': 'res.company',
            'department_id': 'hr.department',
            'job_id': 'hr.job',
            'country_id': 'res.country',
            'x_trang_thai_id': 'xxbrc.category.detail',
            'x_vi_tri_ho_so_id': 'xxbrc.category.detail',
            'x_chuc_vu_dang_id': 'xxbrc.category.detail',
            'x_chuc_vu_cong_doan_id': 'xxbrc.category.detail',
        }
        
        model_name = field_model_mapping.get(field_name)
        if not model_name:
            return False
        
        Model = self.env[model_name]
        
        # Tìm theo tên
        record = Model.search([('name', '=ilike', value)], limit=1)
        if record:
            return record.id
        
        # Tìm gần đúng
        record = Model.search([('name', 'ilike', value)], limit=1)
        if record:
            return record.id
        
        # Đặc biệt cho quốc gia Việt Nam
        if field_name == 'country_id' and value.lower() in ['việt nam', 'vietnam', 'vn']:
            record = self.env.ref('base.vn', raise_if_not_found=False)
            if record:
                return record.id
        
        return False

    def _find_existing_employee(self, vals):
        """Tìm nhân viên đã tồn tại theo Mã NV hoặc CCCD"""
        Employee = self.env['hr.employee']
        
        # Tìm theo mã nhân viên
        if vals.get('x_manhanvien'):
            employee = Employee.search([
                ('x_manhanvien', '=', vals['x_manhanvien'])
            ], limit=1)
            if employee:
                return employee
        
        # Tìm theo CCCD
        if vals.get('identification_id'):
            employee = Employee.search([
                ('identification_id', '=', vals['identification_id'])
            ], limit=1)
            if employee:
                return employee
        
        return False

    def action_preview(self):
        """Xem trước dữ liệu từ file Excel"""
        self.ensure_one()
        
        if not openpyxl:
            raise UserError(_('Thư viện openpyxl chưa được cài đặt. Vui lòng cài đặt: pip install openpyxl'))
        
        if not self.file_data:
            raise UserError(_('Vui lòng chọn file Excel!'))
        
        # Đọc file Excel
        try:
            file_content = base64.b64decode(self.file_data)
            workbook = openpyxl.load_workbook(io.BytesIO(file_content), data_only=True)
            sheet = workbook.active
        except Exception as e:
            raise UserError(_('Không thể đọc file Excel: %s') % str(e))
        
        # Tìm dòng header (dòng 4 theo mẫu, index 3)
        header_row = 4
        headers = []
        for col in range(1, sheet.max_column + 1):
            cell_value = sheet.cell(row=header_row, column=col).value
            if cell_value:
                headers.append(str(cell_value).strip())
            else:
                headers.append('')
        
        field_mapping = self._get_field_mapping()
        selection_mapping = self._get_selection_mapping()
        
        # Xóa preview lines cũ
        self.preview_line_ids.unlink()
        
        preview_lines = []
        data_start_row = 5  # Dữ liệu bắt đầu từ dòng 5
        
        for row_idx in range(data_start_row, sheet.max_row + 1):
            # Kiểm tra dòng trống
            row_data = [sheet.cell(row=row_idx, column=col).value for col in range(1, len(headers) + 1)]
            if all(cell is None or (isinstance(cell, str) and not cell.strip()) for cell in row_data):
                continue
            
            vals = {}
            errors = []
            row_num = row_idx
            
            for col_idx, header in enumerate(headers):
                if header not in field_mapping:
                    continue
                
                field_name, field_type, required = field_mapping[header]
                cell_value = sheet.cell(row=row_idx, column=col_idx + 1).value
                
                # Xử lý giá trị trống
                if cell_value is None or (isinstance(cell_value, str) and not cell_value.strip()):
                    if required:
                        errors.append(f"Thiếu trường bắt buộc: {header}")
                    continue
                
                try:
                    if field_type == 'text':
                        vals[field_name] = str(cell_value).strip()
                    
                    elif field_type == 'date':
                        vals[field_name] = self._parse_date(cell_value)
                    
                    elif field_type == 'selection':
                        value = str(cell_value).strip()
                        mapping = selection_mapping.get(field_name, {})
                        if value in mapping:
                            vals[field_name] = mapping[value]
                        else:
                            # Thử tìm giá trị gần đúng
                            found = False
                            for display, code in mapping.items():
                                if display.lower() == value.lower():
                                    vals[field_name] = code
                                    found = True
                                    break
                            if not found:
                                errors.append(f"Giá trị không hợp lệ cho {header}: {value}")
                    
                    elif field_type == 'many2one':
                        record_id = self._find_many2one_record(field_name, cell_value)
                        if record_id:
                            vals[field_name] = record_id
                        else:
                            errors.append(f"Không tìm thấy {header}: {cell_value}")
                
                except Exception as e:
                    errors.append(f"Lỗi xử lý {header}: {str(e)}")
            
            # Kiểm tra nhân viên đã tồn tại
            existing_employee = self._find_existing_employee(vals)
            
            preview_lines.append({
                'wizard_id': self.id,
                'row_number': row_num,
                'name': vals.get('name', ''),
                'x_manhanvien': vals.get('x_manhanvien', ''),
                'identification_id': vals.get('identification_id', ''),
                'department_name': self.env['hr.department'].browse(vals.get('department_id')).name if vals.get('department_id') else '',
                'existing_employee_id': existing_employee.id if existing_employee else False,
                'status': 'update' if existing_employee else 'create',
                'error_message': '\n'.join(errors) if errors else '',
                'raw_data': str(vals),
            })
        
        # Tạo preview lines
        self.env['hr.employee.import.wizard.line'].create(preview_lines)
        
        self.total_rows = len(preview_lines)
        self.state = 'preview'
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.employee.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_import(self):
        """Thực hiện import dữ liệu"""
        self.ensure_one()
        
        if not openpyxl:
            raise UserError(_('Thư viện openpyxl chưa được cài đặt!'))
        
        # Đọc file Excel
        file_content = base64.b64decode(self.file_data)
        workbook = openpyxl.load_workbook(io.BytesIO(file_content), data_only=True)
        sheet = workbook.active
        
        # Tìm dòng header
        header_row = 4
        headers = []
        for col in range(1, sheet.max_column + 1):
            cell_value = sheet.cell(row=header_row, column=col).value
            if cell_value:
                headers.append(str(cell_value).strip())
            else:
                headers.append('')
        
        field_mapping = self._get_field_mapping()
        selection_mapping = self._get_selection_mapping()
        
        success_count = 0
        error_count = 0
        update_count = 0
        create_count = 0
        error_messages = []
        
        data_start_row = 5
        Employee = self.env['hr.employee']
        
        for row_idx in range(data_start_row, sheet.max_row + 1):
            # Kiểm tra dòng trống
            row_data = [sheet.cell(row=row_idx, column=col).value for col in range(1, len(headers) + 1)]
            if all(cell is None or (isinstance(cell, str) and not cell.strip()) for cell in row_data):
                continue
            
            vals = {}
            errors = []
            
            for col_idx, header in enumerate(headers):
                if header not in field_mapping:
                    continue
                
                field_name, field_type, required = field_mapping[header]
                cell_value = sheet.cell(row=row_idx, column=col_idx + 1).value
                
                # Xử lý giá trị trống
                if cell_value is None or (isinstance(cell_value, str) and not cell_value.strip()):
                    if required:
                        errors.append(f"Thiếu trường bắt buộc: {header}")
                    continue
                
                try:
                    if field_type == 'text':
                        vals[field_name] = str(cell_value).strip()
                    
                    elif field_type == 'date':
                        parsed_date = self._parse_date(cell_value)
                        if parsed_date:
                            vals[field_name] = parsed_date
                    
                    elif field_type == 'selection':
                        value = str(cell_value).strip()
                        mapping = selection_mapping.get(field_name, {})
                        if value in mapping:
                            vals[field_name] = mapping[value]
                        else:
                            for display, code in mapping.items():
                                if display.lower() == value.lower():
                                    vals[field_name] = code
                                    break
                    
                    elif field_type == 'many2one':
                        record_id = self._find_many2one_record(field_name, cell_value)
                        if record_id:
                            vals[field_name] = record_id
                
                except Exception as e:
                    errors.append(f"Lỗi xử lý {header}: {str(e)}")
            
            # Bỏ qua các trường liên quan đến ngân hàng (cần xử lý riêng)
            bank_fields = ['bank_acc_number', 'bank_name', 'bank_branch', 'bank_acc_holder_name']
            bank_vals = {k: vals.pop(k, None) for k in bank_fields if k in vals}
            
            if errors:
                error_count += 1
                error_messages.append(f"Dòng {row_idx}: {'; '.join(errors)}")
                if not self.skip_errors:
                    continue
            
            try:
                # Tìm nhân viên đã tồn tại
                existing_employee = self._find_existing_employee(vals) if self.update_existing else False
                
                if existing_employee:
                    # Cập nhật
                    # Loại bỏ các trường không thay đổi để tránh lỗi
                    update_vals = {k: v for k, v in vals.items() if v is not None and v != ''}
                    existing_employee.write(update_vals)
                    update_count += 1
                    success_count += 1
                else:
                    # Tạo mới
                    Employee.create(vals)
                    create_count += 1
                    success_count += 1
                    
            except Exception as e:
                error_count += 1
                error_messages.append(f"Dòng {row_idx}: {str(e)}")
                if not self.skip_errors:
                    raise UserError(f"Lỗi tại dòng {row_idx}: {str(e)}")
        
        # Cập nhật kết quả
        self.success_count = success_count
        self.error_count = error_count
        self.update_count = update_count
        self.create_count = create_count
        
        result_message = f"""
=== KẾT QUẢ IMPORT ===
Tổng số dòng xử lý: {self.total_rows}
Thành công: {success_count}
- Tạo mới: {create_count}
- Cập nhật: {update_count}
Lỗi: {error_count}
"""
        
        if error_messages:
            result_message += "\n=== CHI TIẾT LỖI ===\n"
            result_message += "\n".join(error_messages[:50])  # Giới hạn 50 lỗi
            if len(error_messages) > 50:
                result_message += f"\n... và {len(error_messages) - 50} lỗi khác"
        
        self.import_result = result_message
        self.state = 'done'
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.employee.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_back_to_upload(self):
        """Quay lại bước tải file"""
        self.state = 'upload'
        self.preview_line_ids.unlink()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.employee.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }


class HrEmployeeImportWizardLine(models.TransientModel):
    _name = 'hr.employee.import.wizard.line'
    _description = 'Dòng xem trước import nhân viên'

    wizard_id = fields.Many2one(
        'hr.employee.import.wizard',
        string='Wizard',
        ondelete='cascade'
    )
    row_number = fields.Integer(string='Dòng')
    name = fields.Char(string='Họ và tên')
    x_manhanvien = fields.Char(string='Mã NV')
    identification_id = fields.Char(string='CCCD')
    department_name = fields.Char(string='Phòng ban')
    existing_employee_id = fields.Many2one('hr.employee', string='NV đã tồn tại')
    status = fields.Selection([
        ('create', 'Tạo mới'),
        ('update', 'Cập nhật'),
        ('error', 'Lỗi'),
    ], string='Trạng thái')
    error_message = fields.Text(string='Thông báo lỗi')
    raw_data = fields.Text(string='Dữ liệu thô')
