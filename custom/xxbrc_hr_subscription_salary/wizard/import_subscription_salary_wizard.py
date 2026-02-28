from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import openpyxl
from io import BytesIO

class ImportSubscriptionSalaryWizard(models.TransientModel):
    _name = 'import.subscription.salary.wizard'
    _description = 'Wizard Import Lương Khoán Thuê Bao'

    file_data = fields.Binary(
        string='File Excel', 
        required=True
    )
    file_name = fields.Char(
        string='Tên file'
    )
    sheet_id = fields.Many2one(
        'subscription.salary.sheet', 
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

        # Xóa các dòng cũ trước khi import
        self.sheet_id.line_ids.unlink()
        
        try:
            workbook = openpyxl.load_workbook(BytesIO(base64.b64decode(self.file_data)), read_only=True)
            sheet = workbook.active
            
            line_vals_list = []
            errors_list = [] 
            row_count = 1 
            
            for row in sheet.iter_rows(min_row=2, values_only=True):
                row_count += 1 
                if not row or not row[0]: 
                    if not any(row):
                        continue
                    errors_list.append(f"Dòng {row_count}: Mã NV (Custom) không được để trống.")
                    continue

                employee_code = str(row[0]).strip()
                
                employee = self.env['hr.employee'].search([
                    ('x_manhanvien', '=', employee_code),
                    ('company_id', '=', self.sheet_id.company_id.id)
                ], limit=1)
                
                if not employee:
                    errors_list.append(
                        f"Dòng {row_count}: Không tìm thấy nhân viên có Mã NV (Custom) '{employee_code}' "
                        f"trong công ty {self.sheet_id.company_id.name}."
                    )
                    continue 
                
                # === CẬP NHẬT LOGIC IMPORT THEO THỨ TỰ MỚI ===
                line_vals = {
                    'sheet_id': self.sheet_id.id,
                    'employee_id': employee.id,
                    
                    # Cột A: Mã NV (đã dùng)
                    # Cột B: Họ tên (bỏ qua)
                    
                    # Cột C: Tỷ lệ %
                    'ty_le_so_ho': row[2] if len(row) > 2 else 0,
                    
                    # Cột D -> G: Các cột số lượng
                    'sl_dv_chinh': row[3] if len(row) > 3 else 0,     # Cột D
                    'sl_dv_chinh_inet': row[4] if len(row) > 4 else 0, # Cột E
                    'sl_dv_gtgt': row[5] if len(row) > 5 else 0,     # Cột F
                    'sl_dv_dvb_t2': row[6] if len(row) > 6 else 0,   # Cột G
                    
                    # Cột H -> K: Các cột lương
                    'luong_thc': row[7] if len(row) > 7 else 0,      # Cột H
                    'luong_internet': row[8] if len(row) > 8 else 0, # Cột I
                    'luong_gtgt': row[9] if len(row) > 9 else 0,     # Cột J
                    'luong_dvb_t2': row[10] if len(row) > 10 else 0, # Cột K
                }
                # ===============================================
                line_vals_list.append(line_vals)

            # --- KIỂM TRA SAU KHI DUYỆT HẾT FILE ---

            if errors_list:
                # Nếu có lỗi, tạo wizard kết quả và hiển thị
                error_log = "\n".join(errors_list)
                results_wizard = self.env['import.subscription.salary.results.wizard'].create({
                    'sheet_id': self.sheet_id.id,
                    'error_log': error_log
                })
                
                return {
                    'name': 'Kết quả Import (Có lỗi)',
                    'type': 'ir.actions.act_window',
                    'res_model': 'import.subscription.salary.results.wizard',
                    'view_mode': 'form',
                    'res_id': results_wizard.id,
                    'target': 'new',
                }

            else:
                # Nếu không có lỗi, tiến hành import
                if line_vals_list:
                    self.env['subscription.salary.line'].create(line_vals_list)
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Import Thành Công',
                        'message': 'Đã import thành công %s dòng dữ liệu.' % len(line_vals_list),
                        'type': 'success',
                        'sticky': False,
                        'next': {'type': 'ir.actions.act_window_close'},
                    }
                }

        except Exception as e:
            raise UserError(f"Đã xảy ra lỗi nghiêm trọng khi đọc file: {str(e)}")


# --- WIZARD MỚI ĐỂ HIỂN THỊ KẾT QUẢ/LỖI ---

class ImportSubscriptionSalaryResultsWizard(models.TransientModel):
    _name = 'import.subscription.salary.results.wizard'
    _description = 'Wizard Kết quả Import Lương Khoán'

    sheet_id = fields.Many2one(
        'subscription.salary.sheet', 
        string='Bảng tính lương',
        readonly=True
    )
    error_log = fields.Text(
        string='Chi tiết lỗi',
        readonly=True
    )