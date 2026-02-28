# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date
from dateutil.relativedelta import relativedelta
from pytz import timezone

class PayrollWorksheet(models.Model):
    _name = 'payroll.worksheet'
    _description = 'Bảng tính lương theo ngày công'
    _order = 'date_from desc'

    # ... (Các trường từ name đến state giữ nguyên) ...
    name = fields.Char(
        string='Tên bảng tính', 
        required=True, 
        default=lambda self: _('Bảng tính mới')
    )
    company_id = fields.Many2one(
        'res.company', string='Công ty', 
        default=lambda self: self.env.company, required=True
    )
    department_id = fields.Many2one(
        'hr.department', string='Phòng ban', 
        domain="[('company_id', '=', company_id)]", required=True
    )
    date_from = fields.Date(
        string='Kỳ lương từ', 
        default=lambda self: date.today().replace(day=1), 
        required=True
    )
    date_to = fields.Date(
        string='Kỳ lương đến', 
        default=lambda self: date.today().replace(day=1) + relativedelta(months=1, days=-1), 
        required=True
    )
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id'
    )
    line_ids = fields.One2many(
        'payroll.worksheet.line', 'worksheet_id', 
        string='Chi tiết lương'
    )
    total_calculated_salary = fields.Monetary(
        string='Tổng lương đã tính (theo ngày công)',
        compute='_compute_totals',
        store=True
    )
    total_contract_salary = fields.Monetary(
        string='Tổng Lương HĐ (luong_hien_huong)',
        compute='_compute_totals',
        store=True
    )
    state = fields.Selection(
        [('draft', 'Nháp'), ('done', 'Hoàn thành')], 
        string='Trạng thái', default='draft'
    )
    total_employee_count = fields.Integer(
        string='Tổng số nhân viên',
        readonly=True,
        default=0
    )

    # ===== TRƯỜNG MỚI ĐƯỢC ĐỔI TÊN VÀ CẬP NHẬT =====
    total_maintenance_rate = fields.Float(
        string='Tổng Tỷ lệ Bảo trì',
        compute='_compute_totals',
        store=True,
        digits=(16, 2) 
    )
    # ============================================

    @api.model_create_multi
    def create(self, vals_list):
        # (Giữ nguyên code hàm create)
        for vals in vals_list:
            if 'name' not in vals or vals.get('name') == _('Bảng tính mới'):
                dept_id = vals.get('department_id')
                date_to_str = vals.get('date_to')
                
                if not date_to_str:
                    date_to_obj = date.today().replace(day=1) + relativedelta(months=1, days=-1)
                else:
                    date_to_obj = fields.Date.from_string(date_to_str)

                if dept_id and date_to_obj:
                    try:
                        dept = self.env['hr.department'].browse(dept_id)
                        new_name = _('Bảng lương %s - %s/%s') % (
                            dept.name, 
                            str(date_to_obj.month).zfill(2), 
                            date_to_obj.year
                        )
                        vals['name'] = new_name
                    except Exception:
                        pass 
                        
        return super().create(vals_list)

    # ===== HÀM NÀY ĐƯỢC CẬP NHẬT =====
    @api.depends('line_ids.calculated_salary', 'line_ids.contract_salary', 'line_ids.maintenance_support_rate')
    def _compute_totals(self):
        for record in self:
            record.total_calculated_salary = sum(record.line_ids.mapped('calculated_salary'))
            record.total_contract_salary = sum(record.line_ids.mapped('contract_salary'))
            
            # --- Tính TỔNG tỷ lệ ---
            record.total_maintenance_rate = sum(record.line_ids.mapped('maintenance_support_rate'))
            # --------------------------

    def action_calculate_salary(self):
        # (Giữ nguyên code hàm action_calculate_salary)
        self.ensure_one()
        self.line_ids.unlink() 
        
        Payslip = self.env['hr.payslip']
        Line = self.env['payroll.worksheet.line']
        Rate = self.env['work.support.rate']
        lines_to_create = []

        employees = self.env['hr.employee'].search([
            ('department_id', '=', self.department_id.id),
            ('company_id', '=', self.company_id.id)
        ])
        
        emp_count = len(employees)
        
        if not employees:
            raise UserError(_("Không tìm thấy nhân viên nào trong phòng ban và công ty này."))

        rate_records = Rate.search([
            ('employee_id', 'in', employees.ids),
            ('period', '=', self.date_from) 
        ])
        rate_map = {rec.employee_id.id: rec for rec in rate_records}

        for emp in employees:
            contract = self.env['hr.contract'].search([
                ('employee_id', '=', emp.id),
                ('state', '=', 'open'),
                ('date_start', '<=', self.date_to),
                '|',
                ('date_end', '>=', self.date_from),
                ('date_end', '=', False)
            ], limit=1)

            if not contract:
                continue 

            contract_salary = getattr(contract, 'luong_hien_huong', 0.0)
            
            temp_payslip = Payslip.new({
                'employee_id': emp.id,
                'contract_id': contract.id,
                'struct_id': contract.struct_id.id, 
            })
            
            worked_days_data = temp_payslip.get_worked_day_lines(contract, self.date_from, self.date_to)
            
            total_days = 0.0
            for line in worked_days_data:
                if line.get('code') == 'TOTAL_DAYS':
                    total_days = line.get('number_of_days', 0.0)
                    break 
            
            daily_rate = (contract_salary / 22.0) if contract_salary else 0.0
            calculated_salary = daily_rate * total_days
            
            maint_rate = 0.0
            rate_record = rate_map.get(emp.id)
            
            if rate_record:
                maint_rate = rate_record.maintenance_support_rate

            lines_to_create.append({
                'worksheet_id': self.id,
                'employee_id': emp.id,
                'total_worked_days': total_days,
                'contract_salary': contract_salary,
                'calculated_salary': calculated_salary,
                'maintenance_support_rate': maint_rate,
            })

        Line.create(lines_to_create)
        self.write({'state': 'done', 'total_employee_count': emp_count})

    def action_reset_to_draft(self):
        # ===== CẬP NHẬT TRƯỜNG RESET =====
        self.write({'state': 'draft', 'total_employee_count': 0, 'total_maintenance_rate': 0.0})


# ... (Class PayrollWorksheetLine giữ nguyên) ...
class PayrollWorksheetLine(models.Model):
    _name = 'payroll.worksheet.line'
    _description = 'Chi tiết Bảng tính lương'
    _order = 'employee_id'

    worksheet_id = fields.Many2one('payroll.worksheet', ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string='Nhân viên')
    employee_code = fields.Char(string='Mã nhân viên', related='employee_id.x_manhanvien')
    currency_id = fields.Many2one(
        'res.currency', related='worksheet_id.currency_id'
    )
    total_worked_days = fields.Float(
        string='Tổng ngày công (ATT + Leave)', 
        digits=(16, 2)
    )
    contract_salary = fields.Monetary(
        string='Lương HĐ (luong_hien_huong)'
    )
    calculated_salary = fields.Monetary(
        string='Lương đã tính (theo ngày công)'
    )
    maintenance_support_rate = fields.Float(
        string='Tỷ lệ HT CV Bảo trì', 
        digits=(16, 2), 
        readonly=True,
        default=0.0
    )