from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import openpyxl
from io import BytesIO

class ImportInstallationSalaryWizard(models.TransientModel):
    _name = 'import.installation.salary.wizard'
    _description = 'Wizard Import Lương Lắp Đặt'

    file_data = fields.Binary(string='File Excel', required=True)
    file_name = fields.Char(string='Tên file')
    sheet_id = fields.Many2one(
        'installation.salary.sheet', 
        string='Bảng tính lương',
        default=lambda self: self.env.context.get('active_id'),
        readonly=True
    )

    def action_import_file(self):
        self.ensure_one()
        if not self.file_data:
            raise UserError("Bạn chưa tải file lên!")
        if not self.sheet_id:
            raise UserError("Không tìm thấy Bảng tính lương.")

        # Xóa dòng cũ
        self.sheet_id.line_ids.unlink()
        
        try:
            workbook = openpyxl.load_workbook(BytesIO(base64.b64decode(self.file_data)), read_only=True)
            sheet = workbook.active
            
            line_vals_list = []
            row_count = 0
            errors = []
            
            for row in sheet.iter_rows(min_row=2, values_only=True):
                row_count += 1
                
                # Bỏ qua dòng trống
                if all(cell is None or str(cell).strip() == '' for cell in row):
                    continue
                
                # Validate Mã NV (Cột A)
                if not row[0] or str(row[0]).strip() == '':
                    errors.append(f"Dòng {row_count + 1}: Mã nhân viên (Cột A) không được để trống!")
                    continue
                
                employee_code = str(row[0]).strip()
                
                if len(employee_code) > 50:
                    errors.append(f"Dòng {row_count + 1}: Mã NV '{employee_code}' quá dài!")
                    continue
                
                # Tìm nhân viên
                employee = self.env['hr.employee'].search([
                    ('x_manhanvien', '=', employee_code),
                    ('company_id', '=', self.sheet_id.company_id.id)
                ], limit=1)
                
                if not employee:
                    errors.append(
                        f"Dòng {row_count + 1}: Không tìm thấy NV '{employee_code}' "
                        f"trong công ty {self.sheet_id.company_id.name}."
                    )
                    continue
                
                # Mapping 23 cột (C-Y) vào fields với tên gốc
                line_vals = {
                    'sheet_id': self.sheet_id.id,
                    'employee_id': employee.id,
                    
                    # Tab 1: TRUYỀN HÌNH CÁP (C-F)
                    'sl_lap_dat_thc_analog': row[2] or 0,     # C
                    'sl_diem_phu_analog': row[3] or 0,        # D
                    'sl_diem_chinh_kts': row[4] or 0,         # E
                    'sl_diem_phu_kts': row[5] or 0,           # F
                    
                    # Tab 2: INTERNET (G-R)
                    'sl_lap_dat_internet': row[6] or 0,       # G
                    'sl_lap_dau_kts': row[7] or 0,            # H
                    'sl_lap_dat_vod_android': row[8] or 0,    # I
                    'sl_lap_dat_kts_dvbt': row[9] or 0,       # J
                    'sl_lap_dat_phong_ks': row[10] or 0,      # K
                    'sl_di_doi_trong_db': row[11] or 0,       # L
                    'sl_di_doi_ngoai_db': row[12] or 0,       # M
                    'sl_thao_day_di_doi': row[13] or 0,       # N
                    'sl_di_doi_internet': row[14] or 0,       # O
                    'sl_di_doi_kts_vod': row[15] or 0,        # P
                    'sl_cai_dat_noi_mang': row[16] or 0,      # Q
                    'sl_cai_dat_ngoai_mang': row[17] or 0,    # R
                    
                    # Tab 3: GPON (S-Y)
                    'sl_thi_cong_cap_quang': row[18] or 0,    # S
                    'sl_he_thong_truyen_hinh': row[19] or 0,  # T
                    'sl_he_thong_internet': row[20] or 0,     # U
                    'sl_di_doi_trong_db_gpon': row[21] or 0,  # V
                    'sl_di_doi_ngoai_db_gpon': row[22] or 0,  # W
                    'sl_thao_day_di_doi_gpon': row[23] or 0,  # X
                    'sl_di_doi_internet_gpon': row[24] or 0,  # Y
                }
                line_vals_list.append(line_vals)
            
            # Hiển thị lỗi nếu có
            if errors:
                error_message = "⚠️ Phát hiện lỗi trong file Excel:\n\n" + "\n".join(errors)
                error_message += f"\n\n📊 Tổng lỗi: {len(errors)}"
                error_message += f"\n✅ Hợp lệ: {len(line_vals_list)}"
                error_message += "\n\n❌ Vui lòng sửa lỗi và import lại!"
                raise UserError(error_message)
            
            if not line_vals_list:
                raise UserError(
                    "⚠️ Không tìm thấy dữ liệu hợp lệ!\n\n"
                    "Kiểm tra:\n"
                    "• File Excel đúng định dạng?\n"
                    "• Dòng đầu là tiêu đề?\n"
                    "• Cột A (Mã NV) có đầy đủ?"
                )
            
            # Tạo dòng lương
            self.env['installation.salary.line'].create(line_vals_list)

        except UserError:
            raise
        except Exception as e:
            raise UserError(
                f"❌ Lỗi đọc file Excel:\n\n{str(e)}\n\n"
                f"Kiểm tra:\n"
                f"• File .xlsx?\n"
                f"• File không bị hỏng?\n"
                f"• Cấu trúc đúng?"
            )
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '✅ Import Thành Công!',
                'message': f'Đã import {len(line_vals_list)} dòng.',
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
