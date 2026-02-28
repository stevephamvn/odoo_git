# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import openpyxl
from io import BytesIO

class ImportMaintenanceFundWizard(models.TransientModel):
    _name = 'import.maintenance.fund.wizard'
    _description = 'Wizard Import Quỹ lương Bảo trì'

    file_data = fields.Binary(
        string='File Excel', 
        required=True
    )
    file_name = fields.Char(
        string='Tên file'
    )
    sheet_id = fields.Many2one(
        'maintenance.fund.sheet', 
        string='Bảng tính quỹ lương',
        default=lambda self: self.env.context.get('active_id'),
        readonly=True
    )

    def action_import_file(self):
        self.ensure_one()
        if not self.file_data:
            raise UserError("Bạn chưa tải file lên!")
        if not self.sheet_id:
            raise UserError("Không tìm thấy Bảng tính quỹ lương.")

        # Xóa các dòng cũ trước khi import
        self.sheet_id.line_ids.unlink()
        
        try:
            workbook = openpyxl.load_workbook(BytesIO(base64.b64decode(self.file_data)), read_only=True)
            sheet = workbook.active
            
            line_vals_list = []
            row_count = 1 
            
            # Template 4 cột:
            # A (row[0]): Dịch vụ
            # B (row[1]): Đơn giá khoán
            # C (row[2]): Số lượng Q1
            # D (row[3]): Số lượng CC-KS
            
            for row in sheet.iter_rows(min_row=2, values_only=True):
                row_count += 1
                if not row or not row[0]: # Cột A (Dịch vụ) trống
                    if not any(row): continue # Bỏ qua dòng trống
                    raise UserError(f"Dòng {row_count}: Tên Dịch vụ không được để trống.")

                line_vals = {
                    'sheet_id': self.sheet_id.id,
                    'service_name': row[0],
                    'fixed_price': row[1] or 0.0,
                    'qty_q1': row[2] or 0,
                    'qty_cc_ks': row[3] or 0,
                }
                line_vals_list.append(line_vals)

            if line_vals_list:
                self.env['maintenance.fund.line'].create(line_vals_list)

        except Exception as e:
            raise UserError(f"Đã xảy ra lỗi khi đọc file (Dòng {row_count}): {str(e)}")
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Import Thành Công',
                'message': 'Đã import thành công %s dòng dịch vụ.' % len(line_vals_list),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }