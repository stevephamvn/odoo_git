# -*- coding: utf-8 -*-
# create by Linh Hoang Kim
from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class HrInstallationBonus(models.Model):
    _name = 'hr.installation.bonus'
    _description = 'Bảng tính chi phí lắp đặt tăng cường'
    _order = 'period_date desc, id desc'

    # Header fields
    name = fields.Char(
        string='Số chứng từ',
        required=True,
        copy=False,
        readonly=True,
        default='/',
    )
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company,
    )
    marketing_area = fields.Char(
        string='Khu vực tiếp thị',
        required=True,
    )
    team_leader_id = fields.Many2one(
        'hr.employee',
        string='Đội tiếp thị',
        required=True,
        domain="[('company_id', '=', company_id)]",
    )
    settlement_employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên quyết toán vật tư',
        required=True,
        domain="[('company_id', '=', company_id)]",
    )
    period_date = fields.Date(
        string='Tháng/Năm',
        required=True,
        default=fields.Date.context_today,
    )
    total_salary_cost = fields.Float(
        string='Tổng chi phí lương',
        digits=(16, 0),
    )
    
    # Line items
    line_ids = fields.One2many(
        'hr.installation.bonus.line',
        'bonus_id',
        string='Chi tiết nhân viên',
    )
    
    # Computed totals
    total_coefficient = fields.Float(
        string='Tổng hệ số thực lĩnh',
        compute='_compute_total_coefficient',
        store=True,
        digits=(16, 2),
    )
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('done', 'Hoàn thành'),
    ], string='Trạng thái', default='draft', required=True)
    
    @api.model
    def create(self, vals):
        if vals.get('name', '/') == '/':
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.installation.bonus') or '/'
        return super(HrInstallationBonus, self).create(vals)
    
    @api.depends('line_ids.total_coefficient')
    def _compute_total_coefficient(self):
        """Tính tổng hệ số thực lĩnh của tất cả lines"""
        for record in self:
            record.total_coefficient = sum(record.line_ids.mapped('total_coefficient'))
    
    @api.onchange('team_leader_id', 'period_date')
    def _onchange_compute_total_salary_cost(self):
        """
        Tự động tính tổng chi phí lương từ phiếu lương của subordinate
        - Tìm nhân viên có parent_id = team_leader_id (theo ID)
        - Lấy payslip trong tháng period_date (CHỈ state = done hoặc paid)
        - Lấy line có code = 'TLCK_TB_LD_CN6'
        """
        if not self.team_leader_id or not self.period_date:
            return
        
        _logger.info("="*80)
        _logger.info("TÍNH TỔNG CHI PHÍ LƯƠNG")
        _logger.info(f"Đội tiếp thị ID: {self.team_leader_id.id}, Tên: {self.team_leader_id.name}")
        _logger.info(f"Tháng/Năm: {self.period_date}")
        
        # Bước 1: Tìm subordinate theo parent_id (search theo ID)
        subordinate = self.env['hr.employee'].search([
            ('parent_id', '=', self.team_leader_id.id)
        ], limit=1)
        
        if not subordinate:
            _logger.warning(f"❌ Không tìm thấy nhân viên có parent_id = {self.team_leader_id.id}")
            return
        
        _logger.info(f"✓ Nhân viên cấp dưới ID: {subordinate.id}, Tên: {subordinate.name}")
        
        # Bước 2: Xác định khoảng thời gian tháng
        from datetime import timedelta
        date_from = self.period_date.replace(day=1)
        
        if self.period_date.month == 12:
            date_to = self.period_date.replace(year=self.period_date.year + 1, month=1, day=1)
        else:
            date_to = self.period_date.replace(month=self.period_date.month + 1, day=1)
        date_to = date_to - timedelta(days=1)
        
        _logger.info(f"Khoảng thời gian: {date_from} đến {date_to}")
        
        # Bước 3: Tìm payslip - CHỈ LẤY ĐÃ XÁC NHẬN (state = done hoặc paid)
        # Tìm theo employee_id (ID)
        payslip = self.env['hr.payslip'].search([
            ('employee_id', '=', subordinate.id),
            ('date_from', '<=', date_to),
            ('date_to', '>=', date_from),
            ('state', 'in', ['done', 'paid'])
        ], limit=1, order='date_from desc')
        
        if not payslip:
            _logger.warning(f"❌ Không tìm thấy phiếu lương ĐÃ XÁC NHẬN của nhân viên ID {subordinate.id} trong tháng {self.period_date.strftime('%m/%Y')}")
            return
        
        _logger.info(f"✓ Phiếu lương: {payslip.number or payslip.name} ({payslip.date_from} - {payslip.date_to}), State: {payslip.state}")
        
        # Bước 4: Tìm payslip line có code = 'TLCK_TB_LD_CN6'
        payslip_line = self.env['hr.payslip.line'].search([
            ('slip_id', '=', payslip.id),
            ('code', '=', 'TLCK_TB_LD_CN6')
        ], limit=1)
        
        if not payslip_line:
            _logger.info("Không tìm thấy theo line.code, thử tìm theo salary_rule_id.code...")
            payslip_line = self.env['hr.payslip.line'].search([
                ('slip_id', '=', payslip.id),
                ('salary_rule_id.code', '=', 'TLCK_TB_LD_CN6')
            ], limit=1)
        
        if not payslip_line:
            # Debug: List các lines có trong payslip
            all_lines = self.env['hr.payslip.line'].search([('slip_id', '=', payslip.id)])
            _logger.warning(f"❌ Không tìm thấy line có code 'TLCK_TB_LD_CN6'. Phiếu có {len(all_lines)} lines:")
            for line in all_lines[:10]:
                rule_code = line.salary_rule_id.code if line.salary_rule_id else 'N/A'
                _logger.info(f"  - Line Code: {line.code}, Rule Code: {rule_code}, Name: {line.name}, Total: {line.total}")
            return
        
        _logger.info(f"✓ Dòng lương: {payslip_line.name}, Total: {payslip_line.total}")
        
        # Bước 5: Gán giá trị
        self.total_salary_cost = payslip_line.total
        _logger.info(f"✓ ĐÃ GÁN total_salary_cost = {payslip_line.total}")
        _logger.info("="*80)
    
    def action_confirm(self):
        self.write({'state': 'confirmed'})
    
    def action_done(self):
        self.write({'state': 'done'})
    
    def action_draft(self):
        self.write({'state': 'draft'})


class HrInstallationBonusLine(models.Model):
    _name = 'hr.installation.bonus.line'
    _description = 'Chi tiết chi phí lắp đặt tăng cường'
    _order = 'bonus_id, sequence, id'

    sequence = fields.Integer(string='STT', default=10)
    bonus_id = fields.Many2one(
        'hr.installation.bonus',
        string='Bảng tính',
        required=True,
        ondelete='cascade',
        index=True,
    )
    
    # Employee information
    employee_id = fields.Many2one(
        'hr.employee',
        string='Họ và tên',
        required=True,
        domain="[('company_id', '=', parent.company_id)]",
    )
    employee_code = fields.Char(
        string='Mã nhân viên',
        related='employee_id.x_manhanvien',
        store=True,
        readonly=True,
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        related='employee_id.department_id',
        store=True,
        readonly=True,
    )
    
    # Coefficient fields
    position_coefficient = fields.Float(
        string='Hệ số chức danh',
        required=True,
        digits=(16, 2),
        default=1.0,
    )
    work_coefficient = fields.Float(
        string='Hệ số công việc',
        required=True,
        digits=(16, 2),
        default=1.0,
    )
    participation_days = fields.Integer(
        string='Số ngày tham gia',
        required=True,
        default=1,
    )
    
    # Computed fields
    total_coefficient = fields.Float(
        string='Tổng hệ số thực lĩnh',
        compute='_compute_total_coefficient',
        store=True,
        digits=(16, 2),
    )
    salary_amount = fields.Float(
        string='Tiền lương',
        compute='_compute_salary_amount',
        store=True,
        digits=(16, 0),
    )
    
    note = fields.Text(string='Ghi chú')
    
    @api.constrains('work_coefficient')
    def _check_work_coefficient(self):
        """Validate work coefficient không được lớn hơn 10"""
        for record in self:
            if record.work_coefficient > 10:
                raise ValidationError(
                    'Hệ số công việc không được lớn hơn 10!\n'
                    f'Nhân viên {record.employee_id.name}: Hệ số công việc = {record.work_coefficient}'
                )
    
    @api.depends('position_coefficient', 'work_coefficient', 'participation_days')
    def _compute_total_coefficient(self):
        """Tính tổng hệ số thực lĩnh = hệ số chức danh * hệ số công việc * số ngày tham gia"""
        for record in self:
            record.total_coefficient = (
                record.position_coefficient * 
                record.work_coefficient * 
                record.participation_days
            )
    
    @api.depends(
        'total_coefficient',
        'bonus_id.total_salary_cost',
        'bonus_id.total_coefficient',
    )
    def _compute_salary_amount(self):
        """
        Tính tiền lương = ROUND((Tổng chi phí lương / Tổng hệ số thực lĩnh * Hệ số thực lĩnh), 0)
        """
        for record in self:
            if record.bonus_id.total_coefficient and record.bonus_id.total_coefficient > 0:
                salary = (
                    record.bonus_id.total_salary_cost / 
                    record.bonus_id.total_coefficient * 
                    record.total_coefficient
                )
                record.salary_amount = round(salary, 0)
            else:
                record.salary_amount = 0.0
