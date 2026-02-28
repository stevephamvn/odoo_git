# -*- coding: utf-8 -*-
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class HrPayslipBatchGenerateResult(models.TransientModel):
    _name = 'hr.payslip.batch.generate.result'
    _description = 'Payslip Batch Generation Result'

    success_count = fields.Integer(string='Thành công', readonly=True)
    failed_count = fields.Integer(string='Thất bại', readonly=True)
    total_count = fields.Integer(string='Tổng số', readonly=True)
    
    success_employees = fields.Text(string='NV thành công', readonly=True)
    failed_employees = fields.Text(string='NV thất bại', readonly=True)
    
    payslip_ids = fields.Many2many('hr.payslip', string='Phiếu lương đã tạo', readonly=True)
    
    def action_view_payslips(self):
        """Open created payslips"""
        self.ensure_one()
        return {
            'name': _('Phiếu lương đã tạo'),
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.payslip_ids.ids)],
            'context': {'create': False},
        }


class HrPayslipBatchGenerate(models.TransientModel):
    _name = 'hr.payslip.batch.generate'
    _description = 'Batch Generate Payslips'

    # Required fields
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        required=True,
        default=lambda self: self.env.company
    )
    
    # Month selection field
    payroll_month = fields.Date(
        string='Tháng lương',
        required=True,
        default=lambda self: fields.Date.to_string(date.today().replace(day=1)),
        help='Chọn tháng lương - hệ thống sẽ tự động tính ngày đầu và cuối tháng'
    )
    
    # Computed date fields
    date_from = fields.Date(
        string='Từ ngày',
        compute='_compute_dates',
        store=True,
        readonly=True,
        help='Tự động tính: Ngày đầu tiên của tháng đã chọn'
    )
    
    date_to = fields.Date(
        string='Đến ngày',
        compute='_compute_dates',
        store=True,
        readonly=True,
        help='Tự động tính: Ngày cuối cùng của tháng đã chọn'
    )
    
    struct_id = fields.Many2one(
        'hr.payroll.structure',
        string='Salary Structure',
        required=False,
        help='Optional: Override salary structure for all payslips. '
             'If empty, each employee will use their contract structure.'
    )
    
    # Optional fields
    employee_ids = fields.Many2many(
        'hr.employee',
        string='Employees',
        domain="[('company_id', '=', company_id)]",
        help='Leave empty to generate for all employees with valid contracts'
    )
    
    auto_compute = fields.Boolean(
        string='Auto Compute',
        default=True,
        help='If checked, payslips will be automatically computed after creation'
    )
    
    auto_confirm = fields.Boolean(
        string='Auto Confirm',
        default=False,
        help='If checked, payslips will be automatically confirmed after computation'
    )
    
    # Statistics (computed)
    employee_count = fields.Integer(
        string='Employees Count',
        compute='_compute_employee_count',
        store=False
    )
    
    # Display field for month/year
    payroll_month_display = fields.Char(
        string='Kỳ lương',
        compute='_compute_month_display',
        store=False
    )

    @api.depends('payroll_month')
    def _compute_dates(self):
        """Auto-calculate date_from and date_to from selected month"""
        for wizard in self:
            if wizard.payroll_month:
                # First day of month
                wizard.date_from = wizard.payroll_month.replace(day=1)
                
                # Last day of month
                next_month = wizard.payroll_month + relativedelta(months=1, day=1)
                wizard.date_to = next_month - relativedelta(days=1)
            else:
                wizard.date_from = False
                wizard.date_to = False
    
    @api.depends('payroll_month')
    def _compute_month_display(self):
        """Display month in MM/YYYY format"""
        for wizard in self:
            if wizard.payroll_month:
                wizard.payroll_month_display = wizard.payroll_month.strftime('%m/%Y')
            else:
                wizard.payroll_month_display = ''

    @api.depends('employee_ids', 'company_id')
    def _compute_employee_count(self):
        """Compute number of employees that will have payslips generated"""
        for wizard in self:
            if wizard.employee_ids:
                wizard.employee_count = len(wizard.employee_ids)
            else:
                employees = wizard._get_employees()
                wizard.employee_count = len(employees)

    def _get_employees(self):
        """
        Get list of employees to generate payslips for
        Returns employees with valid contracts in the period
        """
        self.ensure_one()
        
        if self.employee_ids:
            employees = self.employee_ids
        else:
            employees = self.env['hr.employee'].search([
                ('company_id', '=', self.company_id.id)
            ])
        
        # Filter employees that have valid contracts in the period
        valid_employees = self.env['hr.employee']
        
        for employee in employees:
            contracts = employee.contract_ids.filtered(
                lambda c: c.state == 'open' and 
                c.date_start <= self.date_to and 
                (not c.date_end or c.date_end >= self.date_from)
            )
            if contracts:
                valid_employees |= employee
        
        return valid_employees

    def _create_payslip(self, employee):
        """
        Create a single payslip for an employee
        
        Args:
            employee: hr.employee record
            
        Returns:
            hr.payslip record or False
            
        Raises:
            UserError: If contract has no salary structure
        """
        self.ensure_one()
        
        # Get contract for the period
        contracts = employee.contract_ids.filtered(
            lambda c: c.state == 'open' and 
            c.date_start <= self.date_to and 
            (not c.date_end or c.date_end >= self.date_from)
        )
        
        if not contracts:
            return False
        
        contract = contracts[0]
        
        # Determine which structure to use
        if self.struct_id:
            struct_to_use = self.struct_id
        elif contract.struct_id:
            struct_to_use = contract.struct_id
        else:
            raise UserError(_(
                'Cannot create payslip for employee "%s".\n\n'
                'Reason: Contract "%s" has no Salary Structure defined.\n\n'
                'Please configure a Salary Structure in the contract first:\n'
                'Contract → Salary Information → Structure'
            ) % (employee.name, contract.name))
        
        # Prepare payslip values
        vals = {
            'employee_id': employee.id,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'contract_id': contract.id,
            'struct_id': struct_to_use.id,
            'company_id': self.company_id.id,
            'state': 'draft',
            'name': _('Salary Slip of %s for %s') % (
                employee.name,
                self.date_from.strftime('%B %Y')
            ),
        }
        
        # Create payslip
        payslip_obj = self.env['hr.payslip']
        payslip = payslip_obj.create(vals)
        
        # Compute worked days from attendance
        worked_days_lines = payslip.get_worked_day_lines(
            contract,
            self.date_from,
            self.date_to
        )
        
        # Clear any existing worked days and create new ones
        payslip.worked_days_line_ids = [(5, 0, 0)]
        
        if worked_days_lines:
            for line_vals in worked_days_lines:
                line_vals['payslip_id'] = payslip.id
                payslip.worked_days_line_ids = [(0, 0, line_vals)]
        
        # Double-check struct_id
        if payslip.struct_id.id != struct_to_use.id:
            payslip.write({'struct_id': struct_to_use.id})
            
            worked_days_lines = payslip.get_worked_day_lines(
                contract,
                self.date_from,
                self.date_to
            )
            payslip.worked_days_line_ids = [(5, 0, 0)]
            if worked_days_lines:
                for line_vals in worked_days_lines:
                    line_vals['payslip_id'] = payslip.id
                    payslip.worked_days_line_ids = [(0, 0, line_vals)]
        
        # Populate input lines
        try:
            input_lines = payslip.get_inputs(contract, self.date_from, self.date_to)
            payslip.input_line_ids = [(5, 0, 0)]
            if input_lines:
                for input_vals in input_lines:
                    input_vals['payslip_id'] = payslip.id
                    payslip.input_line_ids = [(0, 0, input_vals)]
        except Exception as e:
            import logging
            _logger = logging.getLogger(__name__)
            _logger.warning('Could not populate input lines: %s', str(e))
        
        return payslip

    def action_generate_payslips(self):
        """
        Main action: Generate payslips and show result
        """
        self.ensure_one()
        
        # Get employees to process
        employees = self._get_employees()
        
        if not employees:
            raise UserError(_(
                'No employees found with valid contracts in the selected period.\n\n'
                'Period: %s to %s\n'
                'Company: %s'
            ) % (
                self.date_from.strftime('%d/%m/%Y'),
                self.date_to.strftime('%d/%m/%Y'),
                self.company_id.name
            ))
        
        # Generate payslips
        created_payslips = self.env['hr.payslip']
        failed_employees = []
        success_employees = []
        
        for employee in employees:
            try:
                payslip = self._create_payslip(employee)
                if payslip:
                    created_payslips |= payslip
                    success_employees.append(employee.name)
                else:
                    failed_employees.append(f"{employee.name}: No valid contract")
            except UserError as e:
                failed_employees.append(f"{employee.name}: {str(e)}")
            except Exception as e:
                failed_employees.append(f"{employee.name}: {str(e)}")
        
        # Auto compute if requested
        if self.auto_compute and created_payslips:
            for payslip in created_payslips:
                try:
                    payslip.compute_sheet()
                except Exception as e:
                    payslip.message_post(
                        body=_('Error during computation: %s') % str(e)
                    )
        
        # Auto confirm if requested
        if self.auto_confirm and self.auto_compute and created_payslips:
            for payslip in created_payslips:
                try:
                    payslip.action_payslip_done()
                except Exception as e:
                    payslip.message_post(
                        body=_('Error during confirmation: %s') % str(e)
                    )
        
        # Create result wizard
        result = self.env['hr.payslip.batch.generate.result'].create({
            'success_count': len(success_employees),
            'failed_count': len(failed_employees),
            'total_count': len(employees),
            'success_employees': '\n'.join(success_employees) if success_employees else '',
            'failed_employees': '\n'.join(failed_employees) if failed_employees else '',
            'payslip_ids': [(6, 0, created_payslips.ids)],
        })
        
        # Return result wizard
        return {
            'name': _('Kết quả tạo phiếu lương'),
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip.batch.generate.result',
            'res_id': result.id,
            'view_mode': 'form',
            'target': 'new',
        }