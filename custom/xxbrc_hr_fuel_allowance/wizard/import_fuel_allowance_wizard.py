import base64
import io
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
import pandas as pd


class ImportFuelAllowanceWizard(models.TransientModel):
    _name = 'import.fuel.allowance.wizard'
    _description = 'Import Excel Fuel Allowance'

    file_data = fields.Binary(
        string='File Excel',
        required=True,
        help='File Excel với các cột: Mã NV, Họ và tên, Số hộ thu được, Số hộ thu trước, Tỷ lệ % thu, Đơn giá thu trước'
    )

    filename = fields.Char(string='Tên file')

    sheet_id = fields.Many2one(
        'fuel.allowance.sheet',
        string='Bảng tính',
        required=True
    )

    mode = fields.Selection(
        [('append', 'Thêm vào dòng hiện tại'),
         ('replace', 'Thay thế tất cả')],
        string='Chế độ import',
        default='append',
        required=True
    )

    def action_import(self):
        """Import data from Excel file"""
        self.ensure_one()

        if not self.file_data:
            raise UserError("Vui lòng chọn file Excel!")

        try:
            # Decode base64 file
            file_content = base64.b64decode(self.file_data)
            
            # Read Excel với pandas
            df = pd.read_excel(
                io.BytesIO(file_content),
                engine='openpyxl'
            )

            # Validate và chuẩn hóa tên cột
            df = self._validate_and_normalize_columns(df)

            # Validate dữ liệu
            self._validate_data(df)

            # Xóa dòng cũ nếu mode = replace
            if self.mode == 'replace':
                self.sheet_id.line_ids.unlink()

            # Tạo lines
            created_lines, errors = self._create_lines(df)

            # === MỞ ERROR REPORT WIZARD ===
            return self._show_import_result(
                total_rows=len(df),
                success_count=created_lines,
                errors=errors
            )

        except ValidationError:
            raise  # Re-raise validation errors
        except Exception as e:
            raise UserError(
                f"❌ Lỗi khi import file Excel:\n\n"
                f"Chi tiết: {str(e)}\n\n"
                f"Vui lòng kiểm tra:\n"
                f"• File có đúng định dạng .xlsx không?\n"
                f"• Các cột có đúng tên như hướng dẫn không?\n"
                f"• Dữ liệu có hợp lệ không?"
            )

    def _show_import_result(self, total_rows, success_count, errors):
        """Hiển thị kết quả import trong wizard mới"""
        
        # Tạo HTML cho error details
        error_html = self._generate_error_html(errors)
        
        # Tạo wizard error report
        error_wizard = self.env['import.fuel.allowance.error.wizard'].create({
            'title': '📊 Kết quả Import Phụ cấp xăng xe',
            'total_rows': total_rows,
            'success_count': success_count,
            'error_count': len(errors),
            'error_details': error_html,
        })
        
        # Mở wizard trong popup
        return {
            'type': 'ir.actions.act_window',
            'name': 'Báo cáo Import',
            'res_model': 'import.fuel.allowance.error.wizard',
            'res_id': error_wizard.id,
            'view_mode': 'form',
            'target': 'new',
            'context': self.env.context,
        }

    def _generate_error_html(self, errors):
        """Tạo HTML đẹp cho danh sách lỗi"""
        if not errors:
            return '<p style="color: green; font-weight: bold;">Không có lỗi!</p>'
        
        html = '''
        <style>
            .error-table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
                font-size: 13px;
            }
            .error-table th {
                background-color: #f8d7da;
                color: #721c24;
                padding: 10px;
                text-align: left;
                border: 1px solid #f5c6cb;
                font-weight: bold;
            }
            .error-table td {
                padding: 8px 10px;
                border: 1px solid #f5c6cb;
                vertical-align: top;
            }
            .error-table tr:nth-child(even) {
                background-color: #fff5f5;
            }
            .error-table tr:hover {
                background-color: #ffe6e6;
            }
            .error-icon {
                color: #dc3545;
                margin-right: 5px;
            }
            .error-type-empty {
                color: #ff6b6b;
                font-weight: bold;
            }
            .error-type-notfound {
                color: #ff8c00;
                font-weight: bold;
            }
            .error-type-duplicate {
                color: #ffa500;
                font-weight: bold;
            }
            .error-type-invalid {
                color: #dc3545;
                font-weight: bold;
            }
        </style>
        
        <table class="error-table">
            <thead>
                <tr>
                    <th style="width: 10%;">STT</th>
                    <th style="width: 15%;">Dòng Excel</th>
                    <th style="width: 20%;">Loại lỗi</th>
                    <th style="width: 55%;">Chi tiết</th>
                </tr>
            </thead>
            <tbody>
        '''
        
        for idx, error in enumerate(errors, 1):
            # Phân loại lỗi để tô màu
            error_class = 'error-type-invalid'
            if 'không được để trống' in error or 'Mã nhân viên trống' in error:
                error_class = 'error-type-empty'
                error_type = '🚫 Trống'
            elif 'Không tìm thấy' in error or 'không tìm thấy' in error:
                error_class = 'error-type-notfound'
                error_type = '❓ Không tồn tại'
            elif 'trùng' in error or 'đã tồn tại' in error:
                error_class = 'error-type-duplicate'
                error_type = '⚠️ Trùng lặp'
            else:
                error_type = '❌ Dữ liệu không hợp lệ'
            
            # Extract dòng số từ error message
            row_num = ''
            if 'Dòng' in error:
                try:
                    row_num = error.split('Dòng')[1].split(':')[0].strip()
                except:
                    row_num = '?'
            
            html += f'''
            <tr>
                <td style="text-align: center; font-weight: bold;">{idx}</td>
                <td style="text-align: center; font-weight: bold; color: #666;">{row_num}</td>
                <td class="{error_class}">{error_type}</td>
                <td>{error}</td>
            </tr>
            '''
        
        html += '''
            </tbody>
        </table>
        '''
        
        # Thêm summary
        error_summary = f'''
        <div style="margin-top: 20px; padding: 15px; background-color: #fff3cd; border-left: 4px solid #ffc107; border-radius: 4px;">
            <p style="margin: 0; font-weight: bold; color: #856404;">
                📋 Tổng kết: {len(errors)} lỗi cần xử lý
            </p>
        </div>
        '''
        
        return html + error_summary

    def _validate_and_normalize_columns(self, df):
        """Validate và chuẩn hóa tên cột"""
        # Mapping tên cột tiếng Việt sang internal field names
        column_mapping = {
            # === MÃ NHÂN VIÊN (THÊM MỚI) ===
            'MÃ NV': 'employee_code',
            'Mã NV': 'employee_code',
            'Mã nhân viên': 'employee_code',
            'ma nv': 'employee_code',
            'ma nhan vien': 'employee_code',
            'Employee Code': 'employee_code',
            
            # === HỌ TÊN ===
            'HỌ VÀ TÊN': 'employee_name',
            'Họ và tên': 'employee_name',
            'Họ Và Tên': 'employee_name',
            'ho va ten': 'employee_name',
            'Nhân viên': 'employee_name',
            'nhan vien': 'employee_name',
            'Employee Name': 'employee_name',
            
            # === SỐ HỘ THU ĐƯỢC ===
            'Số hộ thu được': 'households_collected',
            'Số hộ\nthu được': 'households_collected',
            'so ho thu duoc': 'households_collected',
            'So ho thu duoc': 'households_collected',
            
            # === SỐ HỘ THU TRƯỚC ===
            'Số hộ thu trước': 'households_advance',
            'Số hộ\nthu trước': 'households_advance',
            'so ho thu truoc': 'households_advance',
            'So ho thu truoc': 'households_advance',
            
            # === TỶ LỆ % THU ===
            'Tỷ lệ % thu': 'collection_rate',
            'Tỷ lệ %\nthu': 'collection_rate',
            'ty le % thu': 'collection_rate',
            'Ty le % thu': 'collection_rate',
            '% thu': 'collection_rate',
            
            # === ĐƠN GIÁ THU TRƯỚC ===
            'Đơn giá thu trước': 'price_advance',
            'Đơn giá\nthu trước': 'price_advance',
            'don gia thu truoc': 'price_advance',
            'Don gia thu truoc': 'price_advance',
        }

        # Rename columns
        df_renamed = df.copy()
        for col in df.columns:
            # Chuẩn hóa tên cột (strip whitespace, newlines)
            normalized_col = str(col).strip().replace('\n', ' ')
            
            # Tìm mapping
            if normalized_col in column_mapping:
                new_name = column_mapping[normalized_col]
                df_renamed.rename(columns={col: new_name}, inplace=True)
        
        # === THAY ĐỔI: CÁC CỘT BẮT BUỘC ===
        required_columns = ['employee_code', 'households_collected', 'households_advance', 'price_advance']
        missing_columns = [col for col in required_columns if col not in df_renamed.columns]
        
        if missing_columns:
            missing_vi = []
            if 'employee_code' in missing_columns:
                missing_vi.append('Mã NV')
            if 'households_collected' in missing_columns:
                missing_vi.append('Số hộ thu được')
            if 'households_advance' in missing_columns:
                missing_vi.append('Số hộ thu trước')
            if 'price_advance' in missing_columns:
                missing_vi.append('Đơn giá thu trước')
                
            raise ValidationError(
                f"❌ File Excel thiếu các cột bắt buộc:\n\n"
                f"Thiếu: {', '.join(missing_vi)}\n\n"
                f"Các cột hiện có trong file: {', '.join(df.columns)}\n\n"
                f"📋 Yêu cầu: File phải có các cột sau:\n"
                f"• Mã NV (bắt buộc)\n"
                f"• Số hộ thu được (bắt buộc)\n"
                f"• Số hộ thu trước (bắt buộc)\n"
                f"• Tỷ lệ % thu (tùy chọn)\n"
                f"• Đơn giá thu trước (bắt buộc)\n"
                f"• Họ và tên (tùy chọn, chỉ để tham khảo)"
            )

        return df_renamed

    def _validate_data(self, df):
        """Validate dữ liệu trong DataFrame"""
        errors = []

        for idx, row in df.iterrows():
            row_num = idx + 2  # +2 vì Excel bắt đầu từ 1 và có header

            # === KIỂM TRA MÃ NHÂN VIÊN (BẮT BUỘC) ===
            if pd.isna(row.get('employee_code')) or str(row.get('employee_code')).strip() == '':
                errors.append(f"Dòng {row_num}: ❌ Mã nhân viên (Cột A) không được để trống!")
                continue  # Bỏ qua các kiểm tra khác nếu không có mã NV
            
            # Kiểm tra độ dài mã NV
            employee_code = str(row.get('employee_code')).strip()
            if len(employee_code) > 50:
                errors.append(f"Dòng {row_num}: Mã nhân viên '{employee_code}' quá dài (tối đa 50 ký tự)")

            # === KIỂM TRA SỐ HỘ THU ĐƯỢC ===
            if pd.isna(row.get('households_collected')):
                errors.append(f"Dòng {row_num}: Thiếu số hộ thu được")
            elif not isinstance(row.get('households_collected'), (int, float)) or row.get('households_collected') < 0:
                errors.append(f"Dòng {row_num}: Số hộ thu được không hợp lệ ({row.get('households_collected')})")

            # === KIỂM TRA SỐ HỘ THU TRƯỚC ===
            if pd.isna(row.get('households_advance')):
                errors.append(f"Dòng {row_num}: Thiếu số hộ thu trước")
            elif not isinstance(row.get('households_advance'), (int, float)) or row.get('households_advance') < 0:
                errors.append(f"Dòng {row_num}: Số hộ thu trước không hợp lệ ({row.get('households_advance')})")
            elif row.get('households_advance') > row.get('households_collected', 0):
                errors.append(
                    f"Dòng {row_num}: Số hộ thu trước ({row.get('households_advance')}) "
                    f"không thể lớn hơn số hộ thu được ({row.get('households_collected')})"
                )

            # === KIỂM TRA ĐƠN GIÁ THU TRƯỚC ===
            if pd.isna(row.get('price_advance')):
                errors.append(f"Dòng {row_num}: Thiếu đơn giá thu trước")
            elif not isinstance(row.get('price_advance'), (int, float)) or row.get('price_advance') < 0:
                errors.append(f"Dòng {row_num}: Đơn giá thu trước không hợp lệ ({row.get('price_advance')})")

        if errors:
            error_message = "⚠️ Phát hiện lỗi trong dữ liệu:\n\n" + "\n".join(errors[:20])
            if len(errors) > 20:
                error_message += f"\n... và {len(errors) - 20} lỗi khác"
            error_message += f"\n\n📊 Tổng số lỗi: {len(errors)}"
            raise ValidationError(error_message)

    def _find_employee_by_code(self, employee_code, company_id):
        """Tìm nhân viên theo MÃ NV"""
        employee_code = str(employee_code).strip()
        
        # Tìm nhân viên theo mã chính xác
        employee = self.env['hr.employee'].search([
            ('x_manhanvien', '=', employee_code),
            ('company_id', '=', company_id),
        ], limit=1)
        
        if employee:
            return employee
        
        # Tìm theo mã không phân biệt hoa thường
        employee = self.env['hr.employee'].search([
            ('x_manhanvien', 'ilike', employee_code),
            ('company_id', '=', company_id),
        ], limit=1)
        
        return employee

    def _create_lines(self, df):
        """Tạo các dòng fuel allowance từ DataFrame"""
        Line = self.env['fuel.allowance.line']
        
        sequence = 10
        if self.sheet_id.line_ids:
            sequence = max(self.sheet_id.line_ids.mapped('sequence')) + 10

        created_count = 0
        errors = []
        
        for idx, row in df.iterrows():
            row_num = idx + 2
            
            # Bỏ qua dòng không có mã NV
            if pd.isna(row.get('employee_code')) or str(row.get('employee_code')).strip() == '':
                continue

            try:
                employee_code = str(row.get('employee_code')).strip()
                
                # === TÌM NHÂN VIÊN BẰNG MÃ ===
                employee = self._find_employee_by_code(
                    employee_code,
                    self.sheet_id.company_id.id
                )
                
                if not employee:
                    errors.append(
                        f"Dòng {row_num}: ❌ Không tìm thấy nhân viên có Mã NV '{employee_code}' "
                        f"trong công ty {self.sheet_id.company_id.name}"
                    )
                    continue
                
                # Kiểm tra trùng nhân viên
                existing = Line.search([
                    ('sheet_id', '=', self.sheet_id.id),
                    ('employee_id', '=', employee.id),
                ])
                
                if existing:
                    errors.append(
                        f"Dòng {row_num}: ⚠️ Nhân viên {employee.name} (Mã: {employee_code}) "
                        f"đã tồn tại trong bảng tính"
                    )
                    continue
                
                # Tạo line
                vals = {
                    'sheet_id': self.sheet_id.id,
                    'sequence': sequence,
                    'employee_id': employee.id,
                    'households_collected': int(row.get('households_collected', 0)),
                    'households_advance': int(row.get('households_advance', 0)),
                    'price_advance': float(row.get('price_advance', 0.0)),
                    'collection_rate': float(row.get('collection_rate', 0.0)) if not pd.isna(row.get('collection_rate')) else 0.0,
                }

                Line.create(vals)
                created_count += 1
                sequence += 10
                
            except Exception as e:
                errors.append(f"Dòng {row_num}: ❌ Lỗi khi tạo record - {str(e)}")
        
        return created_count, errors