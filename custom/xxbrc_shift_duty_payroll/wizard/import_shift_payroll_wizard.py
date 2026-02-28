# -*- coding: utf-8 -*-

import base64
import io
from odoo import models, fields, api
from odoo.exceptions import UserError
import openpyxl


class ImportShiftPayrollWizard(models.TransientModel):
    _name = 'import.shift.payroll.wizard'
    _description = 'Import Shift Payroll from Excel'

    payroll_id = fields.Many2one(
        'shift.duty.payroll',
        string='Bảng lương',
        required=True,
        default=lambda self: self.env.context.get('active_id')
    )
    file = fields.Binary(
        string='File Excel',
        required=True,
        help='Upload file Excel với định dạng mẫu'
    )
    filename = fields.Char(string='Tên file')
    
    import_option = fields.Selection([
        ('append', 'Thêm vào dữ liệu hiện có'),
        ('replace', 'Thay thế toàn bộ dữ liệu'),
    ], string='Tùy chọn import', default='append', required=True)

    def action_import(self):
        """Import data from Excel file"""
        self.ensure_one()
        
        if not self.file:
            raise UserError('Vui lòng chọn file Excel để import!')
        
        try:
            # Decode base64 file
            file_data = base64.b64decode(self.file)
            workbook = openpyxl.load_workbook(io.BytesIO(file_data))
            sheet = workbook.active
            
            # Clear existing lines if replace option
            if self.import_option == 'replace':
                self.payroll_id.line_ids.unlink()
            
            # Process rows (skip header row)
            imported_count = 0
            error_rows = []
            
            for row_index, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
                try:
                    # Skip empty rows
                    if not any(row):
                        continue
                    
                    # Extract data from columns
                    # Column structure: Mã NV | Tên NV | Ca 17h-21h | Ca CN | Ca 21h-7h30 | Ca 17h-7h | Ghi chú
                    employee_code = row[0]
                    shift_evening_4h_qty = float(row[2] or 0)
                    shift_sunday_qty = float(row[3] or 0)
                    shift_night_10_5h_qty = float(row[4] or 0)
                    shift_evening_14_5h_qty = float(row[5] or 0)
                    note = row[6] if len(row) > 6 else ''
                    
                    # Find employee by code
                    employee = self.env['hr.employee'].search([
                        ('x_manhanvien', '=', employee_code)
                    ], limit=1)
                    
                    if not employee:
                        error_rows.append(f"Dòng {row_index}: Không tìm thấy nhân viên với mã '{employee_code}'")
                        continue
                    
                    # Check if employee already exists in this payroll
                    existing_line = self.payroll_id.line_ids.filtered(
                        lambda l: l.employee_id == employee
                    )
                    
                    if existing_line:
                        # Update existing line
                        existing_line.write({
                            'shift_evening_4h_qty': shift_evening_4h_qty,
                            'shift_sunday_qty': shift_sunday_qty,
                            'shift_night_10_5h_qty': shift_night_10_5h_qty,
                            'shift_evening_14_5h_qty': shift_evening_14_5h_qty,
                            'note': note,
                        })
                    else:
                        # Create new line
                        self.env['shift.duty.payroll.line'].create({
                            'payroll_id': self.payroll_id.id,
                            'employee_id': employee.id,
                            'shift_evening_4h_qty': shift_evening_4h_qty,
                            'shift_sunday_qty': shift_sunday_qty,
                            'shift_night_10_5h_qty': shift_night_10_5h_qty,
                            'shift_evening_14_5h_qty': shift_evening_14_5h_qty,
                            'note': note,
                        })
                    
                    imported_count += 1
                    
                except Exception as e:
                    error_rows.append(f"Dòng {row_index}: {str(e)}")
            
            # Show result message
            message = f"Đã import thành công {imported_count} bản ghi."
            if error_rows:
                message += f"\n\nCó {len(error_rows)} lỗi:\n" + "\n".join(error_rows[:10])
                if len(error_rows) > 10:
                    message += f"\n... và {len(error_rows) - 10} lỗi khác"
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Import hoàn tất',
                    'message': message,
                    'type': 'success' if not error_rows else 'warning',
                    'sticky': False,
                }
            }
            
        except Exception as e:
            raise UserError(f'Lỗi khi đọc file Excel: {str(e)}')

    def action_download_template(self):
        """Download Excel template"""
        # Create workbook
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Mẫu import"
        
        # Set headers
        headers = [
            'Mã nhân viên',
            'Tên nhân viên',
            'Ca 17h-21h',
            'Ca CN',
            'Ca 21h-7h30',
            'Ca 17h-7h',
            'Ghi chú'
        ]
        sheet.append(headers)
        
        # Style headers
        for cell in sheet[1]:
            cell.font = openpyxl.styles.Font(bold=True)
            cell.fill = openpyxl.styles.PatternFill(start_color="CCE5FF", end_color="CCE5FF", fill_type="solid")
        
        # Add sample data
        sheet.append(['NV001', 'Nguyễn Văn A', 10, 4, 8, 2, 'Ghi chú mẫu'])
        sheet.append(['NV002', 'Trần Thị B', 8, 4, 6, 0, ''])
        
        # Adjust column widths
        sheet.column_dimensions['A'].width = 15
        sheet.column_dimensions['B'].width = 25
        sheet.column_dimensions['C'].width = 12
        sheet.column_dimensions['D'].width = 12
        sheet.column_dimensions['E'].width = 12
        sheet.column_dimensions['F'].width = 12
        sheet.column_dimensions['G'].width = 25
        
        # Save to bytes
        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)
        
        # Create attachment
        attachment = self.env['ir.attachment'].create({
            'name': 'Mau_import_phu_cap_truc_ca.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
