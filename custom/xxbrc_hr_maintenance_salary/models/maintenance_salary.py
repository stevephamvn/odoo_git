# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

class MaintenanceSalarySheet(models.Model):
    _name = 'maintenance.salary.sheet'
    _description = 'Bảng tính lương khoán Bảo trì (Phiếu chính)'
    _order = 'year desc, month desc'

    name = fields.Char(
        string='Số phiếu', required=True, copy=False,
        readonly=True, default='New'
    )
    month = fields.Selection(
        [('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
         ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
         ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
         ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')],
        string='Tháng', required=True,
        default=lambda self: str(date.today().month),
        readonly=True, states={'draft': [('readonly', False)]}
    )
    year = fields.Char(
        string='Năm', required=True,
        default=lambda self: str(date.today().year),
        readonly=True, states={'draft': [('readonly', False)]}
    )
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        default=lambda self: self.env.company, required=True,
        readonly=True, states={'draft': [('readonly', False)]}
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='company_id.currency_id', store=True
    )
    state = fields.Selection(
        [('draft', 'Nháp'),
         ('confirmed', 'Xác nhận'),
         ('done', 'Hoàn thành')],
        string='Trạng thái', default='draft', required=True, copy=False
    )
    line_ids = fields.One2many(
        'maintenance.salary.line', 'sheet_id',
        string='Chi tiết lương',
        readonly=True, states={'draft': [('readonly', False)]}
    )
    
    maintenance_fund_id = fields.Many2one(
        'maintenance.fund.sheet', string='Quỹ lương (BT)',
        compute='_compute_maintenance_fund',
        store=True
    )
    total_fund_amount = fields.Monetary(
        string='Tổng Quỹ lương',
        related='maintenance_fund_id.total_monthly_salary_fund',
        readonly=True
    )
    
    total_luong_hh_ngay_cong_tt = fields.Monetary(
        string='Tổng Lương HH ngày công TT',
        compute='_compute_totals',
        store=True
    )
    
    total_diem_htcv_decimal = fields.Float(
        string='Tổng Điểm HTCV (Thập phân)',
        compute='_compute_totals',
        store=True,
        digits=(16, 2),
        help="Tổng của các điểm HTCV đã chia 100"
    )
    
    total_luong_khoan_nhom = fields.Monetary(
        string='Tổng Lương khoán (đã chia)',
        compute='_compute_totals',
        store=True
    )

    @api.depends('line_ids.luong_hh_ngay_cong_tt', 'line_ids.luong_khoan_nhom', 'line_ids.diem_htcv')
    def _compute_totals(self):
        """
        Hàm này tính tổng để hiển thị trên Header.
        """
        for record in self:
            record.total_luong_hh_ngay_cong_tt = sum(record.line_ids.mapped('luong_hh_ngay_cong_tt'))
            record.total_luong_khoan_nhom = sum(record.line_ids.mapped('luong_khoan_nhom'))
            record.total_diem_htcv_decimal = sum(line.diem_htcv / 100.0 for line in record.line_ids)

    @api.depends('month', 'year', 'company_id', 'state')
    def _compute_maintenance_fund(self):
        for record in self:
            found_fund = self.env['maintenance.fund.sheet'].search([
                ('company_id', '=', record.company_id.id),
                ('month', '=', record.month),
                ('year', '=', record.year),
                ('state', '=', 'confirmed'),
            ], limit=1)
            record.maintenance_fund_id = found_fund or False

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            month = vals.get('month', '1')
            year = vals.get('year', str(date.today().year))
            vals['name'] = f"LUONG-BT/{year}/{month.zfill(2)}/{self.env['ir.sequence'].next_by_code('maintenance.salary.sheet') or '001'}"
        return super().create(vals)

    def action_confirm(self):
        if not self.maintenance_fund_id:
            raise ValidationError("Không tìm thấy Quỹ lương Bảo trì (Trạng thái: Xác nhận) cho tháng này. Vui lòng kiểm tra lại.")
        
        # Trigger tính toán lại cho tất cả các dòng
        self.line_ids._compute_work_leave_days()
        self.line_ids._compute_luong_hh()
        # Tính lại tổng (quan trọng)
        self._compute_totals() 
        # Tính lương khoán sau khi đã có tổng
        self.line_ids._compute_luong_khoan_nhom()
        self.write({'state': 'confirmed'})
    
    def action_done(self):
        self.write({'state': 'done'})
    
    def action_draft(self):
        self.write({'state': 'draft'})


class MaintenanceSalaryLine(models.Model):
    _name = 'maintenance.salary.line'
    _description = 'Chi tiết lương khoán Bảo trì'
    _order = 'employee_id'

    sheet_id = fields.Many2one(
        'maintenance.salary.sheet', string='Bảng tính',
        required=True, ondelete='cascade'
    )
    company_id = fields.Many2one(
        'res.company', string='Công ty',
        related='sheet_id.company_id', store=True
    )
    currency_id = fields.Many2one(
        'res.currency', string='Tiền tệ',
        related='sheet_id.currency_id', store=True
    )

    employee_id = fields.Many2one('hr.employee', string='Họ và tên', required=True)
    x_manhanvien = fields.Char(related='employee_id.x_manhanvien', string="Mã số nhân viên", readonly=True, store=True)
    contract_id = fields.Many2one(related='employee_id.contract_id', string="Hợp đồng")
    
    ngay_cong = fields.Float(
        string='Ngày công', 
        compute='_compute_work_leave_days', 
        store=True,
    )
    nghi_phep = fields.Float(
        string='Nghỉ phép', 
        compute='_compute_work_leave_days', 
        store=True,
    )
    
    diem_htcv = fields.Float(string='Điểm HTCV', default=0.0, digits=(16, 2), help="Điểm Hoàn thành công việc (dạng %)")

    luong_hien_huong = fields.Monetary(
        string='Mức lương hiện hưởng (BHXH)',
        related='contract_id.wage',
        readonly=True
    )
    he_so_k = fields.Float(
        string='Hệ số K (NS)',
        related='contract_id.he_so_k', # Sửa lỗi trỏ sai trường
        readonly=True
    )

    luong_hh_ngay_cong_tt = fields.Monetary(
        string='Lương HH ngày công TT',
        compute='_compute_luong_hh',
        store=True,
    )
    luong_khoan_nhom = fields.Monetary(
        string='Lương khoán nhóm BHBT',
        compute='_compute_luong_khoan_nhom',
        store=True,
    )

    @api.depends('employee_id', 'sheet_id.month', 'sheet_id.year')
    def _compute_work_leave_days(self):
        for line in self:
            if not line.employee_id or not line.sheet_id.month or not line.sheet_id.year:
                line.ngay_cong = 0.0
                line.nghi_phep = 0.0
                continue
            
            month = int(line.sheet_id.month)
            year = int(line.sheet_id.year)
            date_from = date(year, month, 1)
            date_to = date_from + relativedelta(months=1, days=-1)
            
            domain_attendances = [
                ('employee_id', '=', line.employee_id.id),
                ('check_in', '>=', datetime.combine(date_from, datetime.min.time())),
                ('check_in', '<=', datetime.combine(date_to, datetime.max.time())),
            ]
            attendances = self.env['hr.attendance'].search(domain_attendances)
            worked_days = set(att.check_in.date() for att in attendances)
            line.ngay_cong = len(worked_days)
            
            domain_leaves = [
                ('employee_id', '=', line.employee_id.id),
                ('state', '=', 'validate'), 
                ('holiday_status_id.unpaid', '=', False), 
                ('date_from', '<=', datetime.combine(date_to, datetime.max.time())),
                ('date_to', '>=', datetime.combine(date_from, datetime.min.time())),
            ]
            leaves = self.env['hr.leave'].search(domain_leaves)
            total_leave_days = 0
            for leave in leaves:
                dt_from = leave.date_from.date()
                dt_to = leave.date_to.date()
                overlap_start = max(date_from, dt_from)
                overlap_end = min(date_to, dt_to)
                if overlap_start <= overlap_end:
                    total_leave_days += (overlap_end - overlap_start).days + 1
                    
            line.nghi_phep = total_leave_days

    @api.depends('luong_hien_huong', 'ngay_cong', 'he_so_k', 'diem_htcv')
    def _compute_luong_hh(self):
        """
        Tính Lương HH ngày công TT (theo PCNS) - CÔNG THỨC EXCEL
        =ROUND((E18*(C18)/22)+(E18*(F18-1)*(C18/22*H18/100)),0)
        """
        standard_days = 22
        for record in self:
            if standard_days == 0:
                record.luong_hh_ngay_cong_tt = 0.0
                continue
            
            luong_hien_huong = record.luong_hien_huong or 0.0
            ngay_cong = record.ngay_cong or 0.0
            he_so_k = record.he_so_k or 0.0
            diem_htcv = record.diem_htcv or 0.0 # Nhập 98
            
            part1 = (luong_hien_huong * ngay_cong) / standard_days
            
            part2 = 0.0
            if diem_htcv != 0 and he_so_k > 1: 
                part2 = (luong_hien_huong * (he_so_k - 1) * (ngay_cong / standard_days * diem_htcv / 100))
            
            total = part1 + part2
            record.luong_hh_ngay_cong_tt = round(total)

    # --- SỬA LỖI LOGIC TÍNH TOÁN ---
    @api.depends(
        'luong_hh_ngay_cong_tt', 'diem_htcv',
        'sheet_id.total_fund_amount',
        'sheet_id.line_ids.luong_hh_ngay_cong_tt', # Phụ thuộc vào TẤT CẢ các dòng
        'sheet_id.line_ids.diem_htcv' # Phụ thuộc vào TẤT CẢ các dòng
    )
    def _compute_luong_khoan_nhom(self):
        """
        Tính Lương khoán nhóm (Phân bổ từ Quỹ lương) - CÔNG THỨC MỚI
        =ROUND(((PartA + PartB) / 3), 0)
        """
        
        # Lấy phiếu chính (sheet) từ dòng đầu tiên
        # Phải dùng mapped() để đảm bảo hàm này chạy lại khi CÓ BẤT KỲ DÒNG NÀO thay đổi
        sheets = self.mapped('sheet_id')
        
        # Tính toán trước tổng cho mỗi sheet
        sheet_data = {}
        for sheet in sheets:
            total_fund = sheet.total_fund_amount or 0.0
            total_luong_hh_tt = sum(sheet.line_ids.mapped('luong_hh_ngay_cong_tt'))
            total_diem_htcv_decimal = sum(line.diem_htcv / 100.0 for line in sheet.line_ids)

            ratio_a = 0.0
            if total_luong_hh_tt > 0:
                ratio_a = total_fund / total_luong_hh_tt # ($R$24 / $G$20)
                
            ratio_b = 0.0
            if total_diem_htcv_decimal > 0:
                ratio_b = total_fund / total_diem_htcv_decimal # ($R$24 / $H$20)
                
            sheet_data[sheet.id] = {'ratio_a': ratio_a, 'ratio_b': ratio_b, 'total_fund': total_fund}

        # 3. Lặp qua từng dòng để tính lương
        for record in self:
            if not record.sheet_id or record.sheet_id.id not in sheet_data:
                record.luong_khoan_nhom = 0.0
                continue
                
            data = sheet_data[record.sheet_id.id]
            
            if data['total_fund'] == 0:
                record.luong_khoan_nhom = 0.0
                continue

            luong_hh_ca_nhan = record.luong_hh_ngay_cong_tt or 0.0
            diem_htcv_ca_nhan_decimal = (record.diem_htcv or 0.0) / 100.0
            
            # Part A = ratio_a * G14
            part_a = data['ratio_a'] * luong_hh_ca_nhan
            
            # Part B = ratio_b * (H14 * 2)
            part_b = data['ratio_b'] * (diem_htcv_ca_nhan_decimal * 2)
                
            # (A + B) / 3
            final_salary = (part_a + part_b) / 3
            record.luong_khoan_nhom = round(final_salary)