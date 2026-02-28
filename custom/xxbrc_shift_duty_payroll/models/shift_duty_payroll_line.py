# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ShiftDutyPayrollLine(models.Model):
    _name = 'shift.duty.payroll.line'
    _description = 'Shift Duty Payroll Line'
    _order = 'payroll_id, employee_id'

    # Link to Header
    payroll_id = fields.Many2one(
        'shift.duty.payroll',
        string='Bảng lương',
        required=True,
        ondelete='cascade',
        index=True
    )
    company_id = fields.Many2one(
        'res.company',
        related='payroll_id.company_id',
        string='Công ty',
        store=True,
        index=True
    )
    payroll_period = fields.Date(
        related='payroll_id.payroll_period',
        string='Kỳ lương',
        store=True
    )
    
    # Employee Information
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True,
        index=True
    )
    employee_code = fields.Char(
        string='Mã nhân viên',
        related='employee_id.x_manhanvien',
        store=True
    )
    
    # Shift Quantities (4 shifts)
    shift_evening_4h_qty = fields.Float(
        string='SL Ca 17h-21h',
        digits=(16, 2),
        help='Số lượng ca tối 17h-21h (4 giờ)'
    )
    shift_sunday_qty = fields.Float(
        string='SL Ca CN',
        digits=(16, 2),
        help='Số lượng ca Chủ nhật'
    )
    shift_night_10_5h_qty = fields.Float(
        string='SL Ca 21h-7h30',
        digits=(16, 2),
        help='Số lượng ca tối 21h-7h30 (10.5 giờ)'
    )
    shift_evening_14_5h_qty = fields.Float(
        string='SL Ca 17h-7h',
        digits=(16, 2),
        help='Số lượng ca tối 17h-7h hôm sau (14.5 giờ)'
    )
    
    # Shift Duty Amounts (Auto-calculated)
    shift_evening_4h_amount = fields.Float(
        string='Lương ca 17h-21h',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    shift_sunday_amount = fields.Float(
        string='Lương ca CN',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    shift_night_10_5h_amount = fields.Float(
        string='Lương ca 21h-7h30',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    shift_evening_14_5h_amount = fields.Float(
        string='Lương ca 17h-7h',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    
    # Fuel Allowance Amounts (Auto-calculated)
    fuel_evening_4h_amount = fields.Float(
        string='PC xăng 17h-21h',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    fuel_sunday_amount = fields.Float(
        string='PC xăng CN',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    fuel_night_10_5h_amount = fields.Float(
        string='PC xăng 21h-7h30',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    fuel_evening_14_5h_amount = fields.Float(
        string='PC xăng 17h-7h',
        compute='_compute_amounts',
        store=True,
        digits='Product Price'
    )
    
    # Totals per Employee
    total_shift_amount = fields.Float(
        string='Tổng lương trực',
        compute='_compute_totals',
        store=True,
        digits='Product Price'
    )
    total_fuel_amount = fields.Float(
        string='Tổng PC xăng xe',
        compute='_compute_totals',
        store=True,
        digits='Product Price'
    )
    total_amount = fields.Float(
        string='Tổng cộng',
        compute='_compute_totals',
        store=True,
        digits='Product Price'
    )
    
    # Notes
    note = fields.Text(string='Ghi chú')

    @api.depends(
        'shift_evening_4h_qty', 'shift_sunday_qty', 
        'shift_night_10_5h_qty', 'shift_evening_14_5h_qty',
        'payroll_period', 'company_id'
    )
    def _compute_amounts(self):
        """Calculate shift amounts based on pricing"""
        for line in self:
            # Get pricing for the period
            pricing = self.env['shift.duty.pricing'].search([
                ('company_id', '=', line.company_id.id),
                ('date_from', '<=', line.payroll_period),
                ('date_to', '>=', line.payroll_period),
            ], limit=1)
            
            if pricing:
                # Calculate shift duty amounts
                line.shift_evening_4h_amount = line.shift_evening_4h_qty * pricing.shift_evening_4h_duty
                line.shift_sunday_amount = line.shift_sunday_qty * pricing.shift_sunday_duty
                line.shift_night_10_5h_amount = line.shift_night_10_5h_qty * pricing.shift_night_10_5h_duty
                line.shift_evening_14_5h_amount = line.shift_evening_14_5h_qty * pricing.shift_evening_14_5h_duty
                
                # Calculate fuel allowance amounts
                line.fuel_evening_4h_amount = line.shift_evening_4h_qty * pricing.shift_evening_4h_fuel
                line.fuel_sunday_amount = line.shift_sunday_qty * pricing.shift_sunday_fuel
                line.fuel_night_10_5h_amount = line.shift_night_10_5h_qty * pricing.shift_night_10_5h_fuel
                line.fuel_evening_14_5h_amount = line.shift_evening_14_5h_qty * pricing.shift_evening_14_5h_fuel
            else:
                # No pricing found, set to zero
                line.shift_evening_4h_amount = 0
                line.shift_sunday_amount = 0
                line.shift_night_10_5h_amount = 0
                line.shift_evening_14_5h_amount = 0
                line.fuel_evening_4h_amount = 0
                line.fuel_sunday_amount = 0
                line.fuel_night_10_5h_amount = 0
                line.fuel_evening_14_5h_amount = 0

    @api.depends(
        'shift_evening_4h_amount', 'shift_sunday_amount',
        'shift_night_10_5h_amount', 'shift_evening_14_5h_amount',
        'fuel_evening_4h_amount', 'fuel_sunday_amount',
        'fuel_night_10_5h_amount', 'fuel_evening_14_5h_amount'
    )
    def _compute_totals(self):
        """Calculate total amounts per employee"""
        for line in self:
            line.total_shift_amount = (
                line.shift_evening_4h_amount +
                line.shift_sunday_amount +
                line.shift_night_10_5h_amount +
                line.shift_evening_14_5h_amount
            )
            line.total_fuel_amount = (
                line.fuel_evening_4h_amount +
                line.fuel_sunday_amount +
                line.fuel_night_10_5h_amount +
                line.fuel_evening_14_5h_amount
            )
            line.total_amount = line.total_shift_amount + line.total_fuel_amount
