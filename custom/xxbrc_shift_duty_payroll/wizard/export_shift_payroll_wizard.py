# -*- coding: utf-8 -*-

import base64
import io
from datetime import datetime
from odoo import models, fields, api
from odoo.exceptions import UserError
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from collections import OrderedDict


class ExportShiftPayrollWizard(models.TransientModel):
    _name = 'export.shift.payroll.wizard'
    _description = 'Export Shift Payroll to Excel'

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company
    )
    payroll_period = fields.Date(
        string='Kỳ lương',
        required=True,
        default=fields.Date.today,
        help='Chọn tháng/năm cần xuất'
    )
    file = fields.Binary(
        string='File Excel',
        readonly=True
    )
    filename = fields.Char(
        string='Tên file',
        readonly=True
    )

    def action_export(self):
        """Export payroll data to Excel with 2 sheets"""
        self.ensure_one()
        
        # Search for payroll data
        payroll = self.env['shift.duty.payroll'].search([
            ('company_id', '=', self.company_id.id),
            ('payroll_period', '=', self.payroll_period),
        ], limit=1)
        
        if not payroll:
            raise UserError(
                f'Không tìm thấy bảng lương cho kỳ {self.payroll_period.strftime("%m/%Y")} '
                f'của công ty {self.company_id.name}!'
            )
        
        if not payroll.line_ids:
            raise UserError('Bảng lương không có dữ liệu nhân viên!')
        
        # Get pricing for the period
        pricing = self.env['shift.duty.pricing'].search([
            ('company_id', '=', self.company_id.id),
            ('date_from', '<=', self.payroll_period),
            ('date_to', '>=', self.payroll_period),
        ], limit=1)
        
        if not pricing:
            raise UserError(
                f'Không tìm thấy đơn giá cho kỳ {self.payroll_period.strftime("%m/%Y")}! '
                f'Vui lòng tạo đơn giá trong module Shift Duty Pricing.'
            )
        
        # Create Excel workbook
        workbook = openpyxl.Workbook()
        
        # Remove default sheet
        workbook.remove(workbook.active)
        
        # Create Sheet 1 - Lương trực ca
        self._create_shift_duty_sheet(workbook, payroll, pricing)
        
        # Create Sheet 2 - Phụ cấp xăng xe
        self._create_fuel_allowance_sheet(workbook, payroll, pricing)
        
        # Save to bytes
        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)
        
        # Generate filename
        period_str = self.payroll_period.strftime('%m-%Y')
        filename = f'BangLuong_TrucCa_{self.company_id.name}_{period_str}.xlsx'
        
        # Update wizard with file
        self.write({
            'file': base64.b64encode(output.read()),
            'filename': filename,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'export.shift.payroll.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'views': [(False, 'form')],
            'target': 'new',
        }

    def _get_grouped_lines(self, lines):
        """Group lines by note field"""
        grouped = OrderedDict()
        
        # Group by note, empty notes go to "Không có ghi chú"
        for line in lines.sorted(key=lambda l: (l.note or 'ZZZZ', l.employee_code or '')):
            note_key = line.note or '(Không có ghi chú)'
            if note_key not in grouped:
                grouped[note_key] = []
            grouped[note_key].append(line)
        
        return grouped

    def _create_shift_duty_sheet(self, workbook, payroll, pricing):
        """Create Sheet 1 - Chi tiết lương trực ca"""
        sheet = workbook.create_sheet('Lương trực ca')
        
        # Define styles - ALL CALIBRI
        title_font = Font(name='Calibri', bold=True, size=16, color='1F4E78')
        company_font = Font(name='Calibri', bold=True, size=14, color='1F4E78')
        info_font = Font(name='Calibri', size=11, color='404040')
        info_label_font = Font(name='Calibri', bold=True, size=11, color='404040')
        header_font = Font(name='Calibri', bold=True, size=11, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        group_font = Font(name='Calibri', bold=True, size=11, color='1F4E78')
        group_fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
        subtotal_font = Font(name='Calibri', bold=True, size=11, color='1F4E78')
        subtotal_fill = PatternFill(start_color='E7E6E6', end_color='E7E6E6', fill_type='solid')
        total_font = Font(name='Calibri', bold=True, size=12, color='FFFFFF')
        total_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        data_font = Font(name='Calibri', size=10)
        
        border = Border(
            left=Side(style='thin', color='B4C7E7'),
            right=Side(style='thin', color='B4C7E7'),
            top=Side(style='thin', color='B4C7E7'),
            bottom=Side(style='thin', color='B4C7E7')
        )
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center')
        right_align = Alignment(horizontal='right', vertical='center')
        
        # Company name (Row 1)
        sheet.merge_cells('A1:P1')
        company_cell = sheet['A1']
        company_cell.value = payroll.company_id.name.upper()
        company_cell.font = company_font
        company_cell.alignment = center_align
        sheet.row_dimensions[1].height = 25
        
        # Title (Row 2)
        sheet.merge_cells('A2:P2')
        title_cell = sheet['A2']
        title_cell.value = 'BẢNG LƯƠNG TRỰC CA'
        title_cell.font = title_font
        title_cell.alignment = center_align
        sheet.row_dimensions[2].height = 25
        
        # Period (Row 3)
        sheet.merge_cells('A3:P3')
        period_cell = sheet['A3']
        period_cell.value = f'Kỳ lương: {payroll.payroll_period.strftime("%m/%Y")}'
        period_cell.font = Font(name='Calibri', bold=True, size=12)
        period_cell.alignment = center_align
        sheet.row_dimensions[3].height = 20
        
        # Info section (Row 4)
        current_time = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        current_user = self.env.user.name
        
        sheet.merge_cells('A4:H4')
        info_cell1 = sheet['A4']
        info_cell1.value = f'Người in: {current_user}'
        info_cell1.font = info_label_font
        info_cell1.alignment = left_align
        
        sheet.merge_cells('I4:P4')
        info_cell2 = sheet['I4']
        info_cell2.value = f'Ngày giờ in: {current_time}'
        info_cell2.font = info_font
        info_cell2.alignment = right_align
        sheet.row_dimensions[4].height = 18
        
        # Empty row for spacing
        sheet.row_dimensions[5].height = 5
        
        # Headers (Row 6)
        headers = [
            ('A6', 'STT', 5),
            ('B6', 'Mã NV', 12),
            ('C6', 'Tên nhân viên', 25),
            ('D6', 'SL\nCa 17h-21h', 10),
            ('E6', 'Đơn giá', 12),
            ('F6', 'Thành tiền', 14),
            ('G6', 'SL\nCa CN', 8),
            ('H6', 'Đơn giá', 12),
            ('I6', 'Thành tiền', 14),
            ('J6', 'SL\nCa 21h-7h30', 12),
            ('K6', 'Đơn giá', 12),
            ('L6', 'Thành tiền', 14),
            ('M6', 'SL\nCa 17h-7h', 11),
            ('N6', 'Đơn giá', 12),
            ('O6', 'Thành tiền', 14),
            ('P6', 'Tổng lương\ntrực', 14),
        ]
        
        for cell_ref, header_text, width in headers:
            cell = sheet[cell_ref]
            cell.value = header_text
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = border
            col_letter = cell_ref[0]
            sheet.column_dimensions[col_letter].width = width
        
        sheet.row_dimensions[6].height = 35
        
        # Group data by note
        grouped_lines = self._get_grouped_lines(payroll.line_ids)
        
        row = 7
        overall_stt = 1
        
        # Grand totals initialization
        grand_total_qty = {
            'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0
        }
        grand_total_amount = {
            'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0, 'total': 0
        }
        
        # Process each group
        for note, lines in grouped_lines.items():
            # Group header row
            sheet.merge_cells(f'A{row}:P{row}')
            group_cell = sheet[f'A{row}']
            group_cell.value = f'📋 {note}'
            group_cell.font = group_font
            group_cell.fill = group_fill
            group_cell.alignment = left_align
            group_cell.border = border
            sheet.row_dimensions[row].height = 22
            row += 1
            
            # Group data initialization
            group_total_qty = {
                'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0
            }
            group_total_amount = {
                'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0, 'total': 0
            }
            
            # Data rows for this group
            for line in lines:
                # STT
                cell = sheet[f'A{row}']
                cell.value = overall_stt
                cell.font = data_font
                cell.alignment = center_align
                cell.border = border
                
                # Mã NV
                cell = sheet[f'B{row}']
                cell.value = line.employee_code or ''
                cell.font = data_font
                cell.alignment = left_align
                cell.border = border
                
                # Tên NV
                cell = sheet[f'C{row}']
                cell.value = line.employee_id.name or ''
                cell.font = data_font
                cell.alignment = left_align
                cell.border = border
                
                # Ca 17h-21h
                sheet[f'D{row}'] = line.shift_evening_4h_qty
                sheet[f'E{row}'] = pricing.shift_evening_4h_duty
                sheet[f'F{row}'] = line.shift_evening_4h_amount
                
                # Ca CN
                sheet[f'G{row}'] = line.shift_sunday_qty
                sheet[f'H{row}'] = pricing.shift_sunday_duty
                sheet[f'I{row}'] = line.shift_sunday_amount
                
                # Ca 21h-7h30
                sheet[f'J{row}'] = line.shift_night_10_5h_qty
                sheet[f'K{row}'] = pricing.shift_night_10_5h_duty
                sheet[f'L{row}'] = line.shift_night_10_5h_amount
                
                # Ca 17h-7h
                sheet[f'M{row}'] = line.shift_evening_14_5h_qty
                sheet[f'N{row}'] = pricing.shift_evening_14_5h_duty
                sheet[f'O{row}'] = line.shift_evening_14_5h_amount
                
                # Tổng
                sheet[f'P{row}'] = line.total_shift_amount
                
                # Apply formatting for number columns
                for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']:
                    cell = sheet[f'{col}{row}']
                    cell.font = data_font
                    cell.border = border
                    cell.alignment = right_align
                    if col in ['E', 'F', 'H', 'I', 'K', 'L', 'N', 'O', 'P']:
                        cell.number_format = '#,##0'
                
                # Accumulate group totals
                group_total_qty['evening_4h'] += line.shift_evening_4h_qty
                group_total_qty['sunday'] += line.shift_sunday_qty
                group_total_qty['night_10_5h'] += line.shift_night_10_5h_qty
                group_total_qty['evening_14_5h'] += line.shift_evening_14_5h_qty
                
                group_total_amount['evening_4h'] += line.shift_evening_4h_amount
                group_total_amount['sunday'] += line.shift_sunday_amount
                group_total_amount['night_10_5h'] += line.shift_night_10_5h_amount
                group_total_amount['evening_14_5h'] += line.shift_evening_14_5h_amount
                group_total_amount['total'] += line.total_shift_amount
                
                sheet.row_dimensions[row].height = 18
                row += 1
                overall_stt += 1
            
            # Subtotal row for this group
            sheet.merge_cells(f'A{row}:C{row}')
            subtotal_label = sheet[f'A{row}']
            subtotal_label.value = f'Tổng nhóm ({len(lines)} nhân viên)'
            subtotal_label.font = subtotal_font
            subtotal_label.fill = subtotal_fill
            subtotal_label.alignment = Alignment(horizontal='right', vertical='center')
            subtotal_label.border = border
            
            sheet[f'D{row}'] = group_total_qty['evening_4h']
            sheet[f'E{row}'] = ''
            sheet[f'F{row}'] = group_total_amount['evening_4h']
            sheet[f'G{row}'] = group_total_qty['sunday']
            sheet[f'H{row}'] = ''
            sheet[f'I{row}'] = group_total_amount['sunday']
            sheet[f'J{row}'] = group_total_qty['night_10_5h']
            sheet[f'K{row}'] = ''
            sheet[f'L{row}'] = group_total_amount['night_10_5h']
            sheet[f'M{row}'] = group_total_qty['evening_14_5h']
            sheet[f'N{row}'] = ''
            sheet[f'O{row}'] = group_total_amount['evening_14_5h']
            sheet[f'P{row}'] = group_total_amount['total']
            
            for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']:
                cell = sheet[f'{col}{row}']
                cell.font = subtotal_font
                cell.fill = subtotal_fill
                cell.border = border
                cell.alignment = right_align
                if col in ['F', 'I', 'L', 'O', 'P']:
                    cell.number_format = '#,##0'
            
            sheet.row_dimensions[row].height = 20
            row += 1
            
            # Accumulate grand totals
            for key in grand_total_qty:
                grand_total_qty[key] += group_total_qty[key]
                grand_total_amount[key] += group_total_amount[key]
            grand_total_amount['total'] += group_total_amount['total']
            
            # Empty row between groups
            sheet.row_dimensions[row].height = 8
            row += 1
        
        # Grand total row
        sheet.merge_cells(f'A{row}:C{row}')
        grand_total_label = sheet[f'A{row}']
        grand_total_label.value = f'TỔNG CỘNG ({len(payroll.line_ids)} nhân viên)'
        grand_total_label.font = total_font
        grand_total_label.fill = total_fill
        grand_total_label.alignment = Alignment(horizontal='center', vertical='center')
        grand_total_label.border = border
        
        sheet[f'D{row}'] = grand_total_qty['evening_4h']
        sheet[f'E{row}'] = ''
        sheet[f'F{row}'] = grand_total_amount['evening_4h']
        sheet[f'G{row}'] = grand_total_qty['sunday']
        sheet[f'H{row}'] = ''
        sheet[f'I{row}'] = grand_total_amount['sunday']
        sheet[f'J{row}'] = grand_total_qty['night_10_5h']
        sheet[f'K{row}'] = ''
        sheet[f'L{row}'] = grand_total_amount['night_10_5h']
        sheet[f'M{row}'] = grand_total_qty['evening_14_5h']
        sheet[f'N{row}'] = ''
        sheet[f'O{row}'] = grand_total_amount['evening_14_5h']
        sheet[f'P{row}'] = grand_total_amount['total']
        
        for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']:
            cell = sheet[f'{col}{row}']
            cell.font = total_font
            cell.fill = total_fill
            cell.border = border
            cell.alignment = right_align
            if col in ['F', 'I', 'L', 'O', 'P']:
                cell.number_format = '#,##0'
        
        sheet.row_dimensions[row].height = 25

    def _create_fuel_allowance_sheet(self, workbook, payroll, pricing):
        """Create Sheet 2 - Chi tiết phụ cấp xăng xe"""
        sheet = workbook.create_sheet('Phụ cấp xăng xe')
        
        # Define styles - ALL CALIBRI
        title_font = Font(name='Calibri', bold=True, size=16, color='1F4E78')
        company_font = Font(name='Calibri', bold=True, size=14, color='1F4E78')
        info_font = Font(name='Calibri', size=11, color='404040')
        info_label_font = Font(name='Calibri', bold=True, size=11, color='404040')
        header_font = Font(name='Calibri', bold=True, size=11, color='FFFFFF')
        header_fill = PatternFill(start_color='70AD47', end_color='70AD47', fill_type='solid')
        group_font = Font(name='Calibri', bold=True, size=11, color='375623')
        group_fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')
        subtotal_font = Font(name='Calibri', bold=True, size=11, color='375623')
        subtotal_fill = PatternFill(start_color='E7E6E6', end_color='E7E6E6', fill_type='solid')
        total_font = Font(name='Calibri', bold=True, size=12, color='FFFFFF')
        total_fill = PatternFill(start_color='70AD47', end_color='70AD47', fill_type='solid')
        data_font = Font(name='Calibri', size=10)
        
        border = Border(
            left=Side(style='thin', color='C5E0B4'),
            right=Side(style='thin', color='C5E0B4'),
            top=Side(style='thin', color='C5E0B4'),
            bottom=Side(style='thin', color='C5E0B4')
        )
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center')
        right_align = Alignment(horizontal='right', vertical='center')
        
        # Company name (Row 1)
        sheet.merge_cells('A1:P1')
        company_cell = sheet['A1']
        company_cell.value = payroll.company_id.name.upper()
        company_cell.font = company_font
        company_cell.alignment = center_align
        sheet.row_dimensions[1].height = 25
        
        # Title (Row 2)
        sheet.merge_cells('A2:P2')
        title_cell = sheet['A2']
        title_cell.value = 'BẢNG PHỤ CẤP XĂNG XE'
        title_cell.font = title_font
        title_cell.alignment = center_align
        sheet.row_dimensions[2].height = 25
        
        # Period (Row 3)
        sheet.merge_cells('A3:P3')
        period_cell = sheet['A3']
        period_cell.value = f'Kỳ lương: {payroll.payroll_period.strftime("%m/%Y")}'
        period_cell.font = Font(name='Calibri', bold=True, size=12)
        period_cell.alignment = center_align
        sheet.row_dimensions[3].height = 20
        
        # Info section (Row 4)
        current_time = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        current_user = self.env.user.name
        
        sheet.merge_cells('A4:H4')
        info_cell1 = sheet['A4']
        info_cell1.value = f'Người in: {current_user}'
        info_cell1.font = info_label_font
        info_cell1.alignment = left_align
        
        sheet.merge_cells('I4:P4')
        info_cell2 = sheet['I4']
        info_cell2.value = f'Ngày giờ in: {current_time}'
        info_cell2.font = info_font
        info_cell2.alignment = right_align
        sheet.row_dimensions[4].height = 18
        
        # Empty row for spacing
        sheet.row_dimensions[5].height = 5
        
        # Headers (Row 6)
        headers = [
            ('A6', 'STT', 5),
            ('B6', 'Mã NV', 12),
            ('C6', 'Tên nhân viên', 25),
            ('D6', 'SL\nCa 17h-21h', 10),
            ('E6', 'Đơn giá', 12),
            ('F6', 'Thành tiền', 14),
            ('G6', 'SL\nCa CN', 8),
            ('H6', 'Đơn giá', 12),
            ('I6', 'Thành tiền', 14),
            ('J6', 'SL\nCa 21h-7h30', 12),
            ('K6', 'Đơn giá', 12),
            ('L6', 'Thành tiền', 14),
            ('M6', 'SL\nCa 17h-7h', 11),
            ('N6', 'Đơn giá', 12),
            ('O6', 'Thành tiền', 14),
            ('P6', 'Tổng PC\nxăng xe', 14),
        ]
        
        for cell_ref, header_text, width in headers:
            cell = sheet[cell_ref]
            cell.value = header_text
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = border
            col_letter = cell_ref[0]
            sheet.column_dimensions[col_letter].width = width
        
        sheet.row_dimensions[6].height = 35
        
        # Group data by note
        grouped_lines = self._get_grouped_lines(payroll.line_ids)
        
        row = 7
        overall_stt = 1
        
        # Grand totals initialization
        grand_total_qty = {
            'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0
        }
        grand_total_amount = {
            'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0, 'total': 0
        }
        
        # Process each group
        for note, lines in grouped_lines.items():
            # Group header row
            sheet.merge_cells(f'A{row}:P{row}')
            group_cell = sheet[f'A{row}']
            group_cell.value = f'📋 {note}'
            group_cell.font = group_font
            group_cell.fill = group_fill
            group_cell.alignment = left_align
            group_cell.border = border
            sheet.row_dimensions[row].height = 22
            row += 1
            
            # Group data initialization
            group_total_qty = {
                'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0
            }
            group_total_amount = {
                'evening_4h': 0, 'sunday': 0, 'night_10_5h': 0, 'evening_14_5h': 0, 'total': 0
            }
            
            # Data rows for this group
            for line in lines:
                # STT
                cell = sheet[f'A{row}']
                cell.value = overall_stt
                cell.font = data_font
                cell.alignment = center_align
                cell.border = border
                
                # Mã NV
                cell = sheet[f'B{row}']
                cell.value = line.employee_code or ''
                cell.font = data_font
                cell.alignment = left_align
                cell.border = border
                
                # Tên NV
                cell = sheet[f'C{row}']
                cell.value = line.employee_id.name or ''
                cell.font = data_font
                cell.alignment = left_align
                cell.border = border
                
                # Ca 17h-21h
                sheet[f'D{row}'] = line.shift_evening_4h_qty
                sheet[f'E{row}'] = pricing.shift_evening_4h_fuel
                sheet[f'F{row}'] = line.fuel_evening_4h_amount
                
                # Ca CN
                sheet[f'G{row}'] = line.shift_sunday_qty
                sheet[f'H{row}'] = pricing.shift_sunday_fuel
                sheet[f'I{row}'] = line.fuel_sunday_amount
                
                # Ca 21h-7h30
                sheet[f'J{row}'] = line.shift_night_10_5h_qty
                sheet[f'K{row}'] = pricing.shift_night_10_5h_fuel
                sheet[f'L{row}'] = line.fuel_night_10_5h_amount
                
                # Ca 17h-7h
                sheet[f'M{row}'] = line.shift_evening_14_5h_qty
                sheet[f'N{row}'] = pricing.shift_evening_14_5h_fuel
                sheet[f'O{row}'] = line.fuel_evening_14_5h_amount
                
                # Tổng
                sheet[f'P{row}'] = line.total_fuel_amount
                
                # Apply formatting for number columns
                for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']:
                    cell = sheet[f'{col}{row}']
                    cell.font = data_font
                    cell.border = border
                    cell.alignment = right_align
                    if col in ['E', 'F', 'H', 'I', 'K', 'L', 'N', 'O', 'P']:
                        cell.number_format = '#,##0'
                
                # Accumulate group totals
                group_total_qty['evening_4h'] += line.shift_evening_4h_qty
                group_total_qty['sunday'] += line.shift_sunday_qty
                group_total_qty['night_10_5h'] += line.shift_night_10_5h_qty
                group_total_qty['evening_14_5h'] += line.shift_evening_14_5h_qty
                
                group_total_amount['evening_4h'] += line.fuel_evening_4h_amount
                group_total_amount['sunday'] += line.fuel_sunday_amount
                group_total_amount['night_10_5h'] += line.fuel_night_10_5h_amount
                group_total_amount['evening_14_5h'] += line.fuel_evening_14_5h_amount
                group_total_amount['total'] += line.total_fuel_amount
                
                sheet.row_dimensions[row].height = 18
                row += 1
                overall_stt += 1
            
            # Subtotal row for this group
            sheet.merge_cells(f'A{row}:C{row}')
            subtotal_label = sheet[f'A{row}']
            subtotal_label.value = f'Tổng nhóm ({len(lines)} nhân viên)'
            subtotal_label.font = subtotal_font
            subtotal_label.fill = subtotal_fill
            subtotal_label.alignment = Alignment(horizontal='right', vertical='center')
            subtotal_label.border = border
            
            sheet[f'D{row}'] = group_total_qty['evening_4h']
            sheet[f'E{row}'] = ''
            sheet[f'F{row}'] = group_total_amount['evening_4h']
            sheet[f'G{row}'] = group_total_qty['sunday']
            sheet[f'H{row}'] = ''
            sheet[f'I{row}'] = group_total_amount['sunday']
            sheet[f'J{row}'] = group_total_qty['night_10_5h']
            sheet[f'K{row}'] = ''
            sheet[f'L{row}'] = group_total_amount['night_10_5h']
            sheet[f'M{row}'] = group_total_qty['evening_14_5h']
            sheet[f'N{row}'] = ''
            sheet[f'O{row}'] = group_total_amount['evening_14_5h']
            sheet[f'P{row}'] = group_total_amount['total']
            
            for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']:
                cell = sheet[f'{col}{row}']
                cell.font = subtotal_font
                cell.fill = subtotal_fill
                cell.border = border
                cell.alignment = right_align
                if col in ['F', 'I', 'L', 'O', 'P']:
                    cell.number_format = '#,##0'
            
            sheet.row_dimensions[row].height = 20
            row += 1
            
            # Accumulate grand totals
            for key in grand_total_qty:
                grand_total_qty[key] += group_total_qty[key]
                grand_total_amount[key] += group_total_amount[key]
            grand_total_amount['total'] += group_total_amount['total']
            
            # Empty row between groups
            sheet.row_dimensions[row].height = 8
            row += 1
        
        # Grand total row
        sheet.merge_cells(f'A{row}:C{row}')
        grand_total_label = sheet[f'A{row}']
        grand_total_label.value = f'TỔNG CỘNG ({len(payroll.line_ids)} nhân viên)'
        grand_total_label.font = total_font
        grand_total_label.fill = total_fill
        grand_total_label.alignment = Alignment(horizontal='center', vertical='center')
        grand_total_label.border = border
        
        sheet[f'D{row}'] = grand_total_qty['evening_4h']
        sheet[f'E{row}'] = ''
        sheet[f'F{row}'] = grand_total_amount['evening_4h']
        sheet[f'G{row}'] = grand_total_qty['sunday']
        sheet[f'H{row}'] = ''
        sheet[f'I{row}'] = grand_total_amount['sunday']
        sheet[f'J{row}'] = grand_total_qty['night_10_5h']
        sheet[f'K{row}'] = ''
        sheet[f'L{row}'] = grand_total_amount['night_10_5h']
        sheet[f'M{row}'] = grand_total_qty['evening_14_5h']
        sheet[f'N{row}'] = ''
        sheet[f'O{row}'] = grand_total_amount['evening_14_5h']
        sheet[f'P{row}'] = grand_total_amount['total']
        
        for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']:
            cell = sheet[f'{col}{row}']
            cell.font = total_font
            cell.fill = total_fill
            cell.border = border
            cell.alignment = right_align
            if col in ['F', 'I', 'L', 'O', 'P']:
                cell.number_format = '#,##0'
        
        sheet.row_dimensions[row].height = 25

    def action_download(self):
        """Download the generated Excel file"""
        self.ensure_one()
        
        if not self.file:
            raise UserError('Chưa có file để tải xuống. Vui lòng xuất dữ liệu trước!')
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content?model=export.shift.payroll.wizard&id={self.id}&field=file&download=true&filename={self.filename}',
            'target': 'new',
        }