# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import openpyxl
from io import BytesIO

class ImportMaintenanceSalaryWizard(models.TransientModel):
    _name = 'import.maintenance.salary.wizard'
    _description = 'Wizard Import Lương Khoán Bảo trì'

    file_data = fields.Binary(string='File Excel', required=True)
    file_name = fields.Char(string='Tên file')
    sheet_id = fields.Many2one(
        'maintenance.salary.sheet', 
        string='Bảng tính lương',
        default=lambda self: self.env.context.get('active_id'),
        readonly=True
    )

    def action_import_file(self):
        self.ensure_one()
        if not self.file_data:
            raise UserError("Bạn chưa tải file lên!")
        
        self.sheet_id.line_ids.unlink()
        
        try:
            workbook = openpyxl.load_workbook(BytesIO(base64.b64decode(self.file_data)), read_only=True)
            sheet = workbook.active
            
            line_vals_list = []
            errors_list = []
            row_count = 1
            
            # Template 3 cột:
            # A (row[0]): Mã NV (Custom)
            # B (row[1]): Họ tên (Tham khảo)
            # C (row[2]): Điểm HTCV

            for row in sheet.iter_rows(min_row=2, values_only=True):
                row_count += 1
                if not row or not row[0]:
                    if not any(row): continue
                    errors_list.append(f"Dòng {row_count}: Mã NV (Custom) không được để trống.")
                    continue

                employee_code = str(row[0]).strip()
                
                employee = self.env['hr.employee'].search([
                    ('x_manhanvien', '=', employee_code),
                    ('company_id', '=', self.sheet_id.company_id.id)
                ], limit=1)
                
                if not employee:
                    errors_list.append(
                        f"Dòng {row_count}: Không tìm thấy nhân viên có Mã NV (Custom) '{employee_code}'."
                    )
                    continue
                
                line_vals = {
                    'sheet_id': self.sheet_id.id,
                    'employee_id': employee.id,
                    'diem_htcv': row[2] or 1.0,
                }
                line_vals_list.append(line_vals)

            if errors_list:
                error_log = "\n".join(errors_list)
                results_wizard = self.env['import.maintenance.salary.results.wizard'].create({
                    'sheet_id': self.sheet_id.id,
                    'error_log': error_log
                })
                
                return {
                    'name': 'Kết quả Import (Có lỗi)',
                    'type': 'ir.actions.act_window',
                    'res_model': 'import.maintenance.salary.results.wizard',
                    'view_mode': 'form',
                    'res_id': results_wizard.id,
                    'target': 'new',
                }
            else:
                if line_vals_list:
                    # Tạo và ngay lập tức trigger các hàm compute
                    new_lines = self.env['maintenance.salary.line'].create(line_vals_list)
                    new_lines._compute_work_leave_days() # Trigger tính công/phép
                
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
            raise UserError(f"Đã xảy ra lỗi khi đọc file (Dòng {row_count}): {str(e)}")


class ImportMaintenanceSalaryResultsWizard(models.TransientModel):
    _name = 'import.maintenance.salary.results.wizard'
    _description = 'Wizard Kết quả Import Lương Khoán Bảo trì'

    sheet_id = fields.Many2one('maintenance.salary.sheet', string='Bảng tính lương', readonly=True)
    error_log = fields.Text(string='Chi tiết lỗi', readonly=True)