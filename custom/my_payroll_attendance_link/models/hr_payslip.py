# models/hr_payslip.py
# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from pytz import timezone
from datetime import timedelta, date

class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    attendance_detail_ids = fields.One2many(
        'hr.payslip.attendance.detail',
        'payslip_id',
        string='Attendance Details'
    )
    
    salary_detail_ids = fields.One2many(
        'hr.payslip.salary.detail',
        'payslip_id',
        string='Salary Details'
    )

    @api.onchange('employee_id')
    def onchange_employee(self):
        """Override to prevent 'No running contract' error"""
        if not self.employee_id:
            return
        
        if not self.date_from or not self.date_to:
            self._set_default_period()
        
        contract = self._find_valid_contract()
        
        if contract:
            self.contract_id = contract
            self.struct_id = contract.struct_id
            self.name = _('Salary Slip of %s for %s') % (
                self.employee_id.name,
                self.date_from.strftime('%B %Y') if self.date_from else ''
            )

    def _set_default_period(self):
        """Set default period to current month"""
        today = date.today()
        self.date_from = today.replace(day=1)
        
        if today.month == 12:
            self.date_to = today.replace(day=31)
        else:
            next_month = today.replace(month=today.month + 1, day=1)
            self.date_to = next_month - timedelta(days=1)

    def _find_valid_contract(self):
        """Find valid contract for employee in payslip period"""
        Contract = self.env['hr.contract']
        
        contract = Contract.search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'open'),
            ('date_start', '<=', self.date_to),
            '|',
            ('date_end', '=', False),
            ('date_end', '>=', self.date_from)
        ], order='date_start desc', limit=1)

        if not contract:
            contract = Contract.search([
                ('employee_id', '=', self.employee_id.id),
            ], order='date_start desc', limit=1)
            
            if contract and contract.state != 'open':
                contract.write({'state': 'open'})
        
        return contract

    @api.onchange('struct_id')
    def _onchange_struct_id(self):
        """Recalculate worked days when structure changes"""
        if not (self.employee_id and self.date_from and 
                self.date_to and self.contract_id):
            return
        
        self.worked_days_line_ids = [(5, 0, 0)]
        
        worked_days = self.get_worked_day_lines(
            self.contract_id, 
            self.date_from, 
            self.date_to
        )
        self.worked_days_line_ids = [(0, 0, line) for line in worked_days]

    @api.model
    def get_worked_day_lines(self, contracts, date_from, date_to):
        """
        Calculate worked days based on salary structure type:
        - SIMPLE_DAILY: Total days with breakdown (attendance + each leave type)
        - Others: Standard calculation with OT breakdown
        """
        if not contracts:
            return []

        contract = contracts[0]
        
        # Check structure type (by code or name)
        is_simple_daily = False
        if self.struct_id:
            is_simple_daily = (
                self.struct_id.code == 'SIMPLE_DAILY' 
                or  self.struct_id.code == 'LK_CN1' 
                or  self.struct_id.code =='LVP_CN6' 
                or  self.struct_id.code == 'LBHBTCN6'
                or  self.struct_id.code == 'LTTBLD_CN6'
                or  self.struct_id.code == 'LTGCT'
               # self.struct_id.name == 'Simple Daily Rate'
            )

        if is_simple_daily:
            # Simple: Show attendance + leaves + total
            return self._get_simple_total_days(contract, date_from, date_to)
        else:
            # Standard: Detailed calculation with OT
            return self._get_detailed_worked_days(contracts, date_from, date_to)

    def _get_simple_total_days(self, contract, date_from, date_to):
        """
        Calculate TOTAL WORKING DAYS with breakdown:
        - Attendance days (actual work)
        - Each leave type separately
        - Total days (for salary calculation)
        """
        employee = contract.employee_id
        user_tz = timezone(self.env.user.tz or 'UTC')
        standard_hours = contract.resource_calendar_id.hours_per_day or 8.0

        result = []

        # 1. Count attendance days (with half-day support based on worked hours)
        attendances = self.env['hr.attendance'].search([
            ('employee_id', '=', employee.id),
            ('check_in', '>=', date_from),
            ('check_in', '<=', date_to),
            ('check_out', '!=', False),
            ('worked_hours', '>', 0)
        ])

        # Group by date and sum worked hours per day
        attendance_dates = set()
        daily_hours = {}
        for att in attendances:
            local_date = att.check_in.astimezone(user_tz).date()
            attendance_dates.add(local_date)
            if local_date not in daily_hours:
                daily_hours[local_date] = 0
            daily_hours[local_date] += att.worked_hours
        
        # Calculate attendance days based on worked hours ratio
        # Mon-Sat: max 1 day (based on hours), Sunday: 0 day
        attendance_days = 0
        for work_date, hours in daily_hours.items():
            weekday = work_date.weekday()
            hours_ratio = hours / standard_hours if standard_hours > 0 else 0
            
            if weekday == 6:  # Sunday = 0 day (no regular pay)
                day_value = 0
            else:  # Monday-Saturday = max 1 day (based on worked hours)
                day_value = min(hours_ratio, 1.0)
            
            attendance_days += day_value

        # 2. Get paid leaves - TRY MULTIPLE FIELD COMBINATIONS
        # First try: standard date fields
        import logging
        _logger = logging.getLogger(__name__)
        
        leaves = self.env['hr.leave'].search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate'),
            # ('holiday_status_id.unpaid', '=', False),  # TEMPORARY: Comment out to test
        ])
        
        _logger.info(f"=== LEAVE DEBUG for {employee.name} ===")
        _logger.info(f"Period: {date_from} to {date_to}")
        _logger.info(f"Total leaves found: {len(leaves)}")
        
        # Filter by date manually (because field names vary)
        valid_leaves = []
        for leave in leaves:
            _logger.info(f"Checking leave: {leave.holiday_status_id.name}")
            
            # Try different date field combinations
            leave_start = None
            leave_end = None
            
            # Try date_from/date_to
            if hasattr(leave, 'date_from') and leave.date_from:
                leave_start = leave.date_from.date() if hasattr(leave.date_from, 'date') else leave.date_from
                leave_end = leave.date_to.date() if hasattr(leave.date_to, 'date') else leave.date_to
                _logger.info(f"  Using date_from/date_to: {leave_start} to {leave_end}")
            # Try request_date_from/request_date_to
            elif hasattr(leave, 'request_date_from') and leave.request_date_from:
                leave_start = leave.request_date_from
                leave_end = leave.request_date_to
                _logger.info(f"  Using request_date_from/to: {leave_start} to {leave_end}")
            else:
                _logger.info(f"  No date fields found!")
            
            # Check overlap with payslip period
            if leave_start and leave_end:
                if leave_start <= date_to and leave_end >= date_from:
                    _logger.info(f"  ✓ VALID - overlaps with payslip period")
                    valid_leaves.append(leave)
                else:
                    _logger.info(f"  ✗ INVALID - outside payslip period")

        _logger.info(f"Valid leaves after filtering: {len(valid_leaves)}")

        # Group leaves by type
        leave_by_type = {}
        total_leave_days = 0
        
        for leave in valid_leaves:
            leave_type = leave.holiday_status_id
            
            # Get actual days
            days = abs(leave.number_of_days) if hasattr(leave, 'number_of_days') else 0
            hours = abs(leave.number_of_hours) if hasattr(leave, 'number_of_hours') else (days * standard_hours)
            
            # Skip if zero
            if days <= 0:
                continue
            
            if leave_type.id not in leave_by_type:
                leave_by_type[leave_type.id] = {
                    'name': leave_type.name,
                    'code': leave_type.code or 'LEAVE',
                    'days': 0,
                    'hours': 0,
                }
            
            leave_by_type[leave_type.id]['days'] += days
            leave_by_type[leave_type.id]['hours'] += hours
            total_leave_days += days

        # 2b. Get PUBLIC HOLIDAYS (Global Leaves) from resource.calendar.leaves
        # IMPORTANT: Only get company-wide holidays (resource_id = False)
        # Personal leaves (sick, vacation) have resource_id set and should NOT be counted as GLOBAL
        holiday_dates = set()  # Initialize for UNPAID calculation
        calendar = contract.resource_calendar_id
        if calendar:
            public_holidays = self.env['resource.calendar.leaves'].search([
                ('calendar_id', '=', calendar.id),
                ('resource_id', '=', False),  # ← FIX: Only company-wide holidays, not personal leaves!
                ('date_from', '<=', date_to),
                ('date_to', '>=', date_from),
            ])
            
            _logger.info(f"Public holidays found: {len(public_holidays)}")
            
            if public_holidays:
                # Get all dates that already have attendance or personal leaves
                excluded_dates = attendance_dates.copy()  # Dates with attendance
                
                # Add dates with personal leaves
                for leave in valid_leaves:
                    leave_start = None
                    leave_end = None
                    
                    if hasattr(leave, 'date_from') and leave.date_from:
                        leave_start = leave.date_from.date() if hasattr(leave.date_from, 'date') else leave.date_from
                        leave_end = leave.date_to.date() if hasattr(leave.date_to, 'date') else leave.date_to
                    elif hasattr(leave, 'request_date_from') and leave.request_date_from:
                        leave_start = leave.request_date_from
                        leave_end = leave.request_date_to
                    
                    if leave_start and leave_end:
                        current = leave_start
                        while current <= leave_end:
                            excluded_dates.add(current)
                            current = current + timedelta(days=1)
                
                # Count unique public holiday days (excluding days with activity)
                holiday_dates = set()
                for holiday in public_holidays:
                    # Get date range
                    start = holiday.date_from.date() if hasattr(holiday.date_from, 'date') else holiday.date_from
                    end = holiday.date_to.date() if hasattr(holiday.date_to, 'date') else holiday.date_to
                    
                    # Add all dates in range
                    current = start
                    while current <= end:
                        # Only count if within payslip period AND not already counted
                        if date_from <= current <= date_to and current not in excluded_dates:
                            holiday_dates.add(current)
                        current = current + timedelta(days=1)
                    
                    _logger.info(f"  Holiday: {holiday.name} from {start} to {end}")
                
                public_holiday_days = len(holiday_dates)
                _logger.info(f"Total public holiday days in period (excluding activity): {public_holiday_days}")
                _logger.info(f"Excluded dates (attendance + leaves): {len(excluded_dates)}")
                
                if public_holiday_days > 0:
                    # Add as a separate leave type
                    leave_by_type['PUBLIC_HOLIDAY'] = {
                        'name': _('Ngày nghỉ lễ toàn công ty'),
                        'code': 'GLOBAL',
                        'days': public_holiday_days,
                        'hours': public_holiday_days * standard_hours,
                    }
                    total_leave_days += public_holiday_days

        # 2c. Calculate ACTUAL WORKING DAYS in period
        # Formula: Total days - Sundays - (Saturdays * 0.5 if LTGCT)
        # Monday-Friday = 1 day, Saturday = 0.5 day (for LTGCT) or 1 day, Sunday = 0 day
        total_calendar_days = (date_to - date_from).days + 1
        sunday_count = 0
        saturday_count = 0
        
        # Check if structure is LTGCT (Saturday = 0.5 day)
        is_ltgct = self.struct_id and self.struct_id.code == 'LTGCT'
        
        current_date = date_from
        while current_date <= date_to:
            if current_date.weekday() == 6:  # Sunday
                sunday_count += 1
            elif current_date.weekday() == 5:  # Saturday
                saturday_count += 1
            current_date += timedelta(days=1)
        
        # Actual working days = Total - Sundays - (Saturdays * 0.5 for LTGCT)
        if is_ltgct:
            # LTGCT: Saturday counts as 0.5 day
            actual_working_days = total_calendar_days - sunday_count - (saturday_count * 0.5)
        else:
            # Other structures: Saturday counts as 1 day
            actual_working_days = total_calendar_days - sunday_count

        # 3. Add attendance line (always show)
        result.append({
            'sequence': 1,
            'code': 'ATTENDANCE',
            'name': _('Ngày công thực tế đã chấm'),
            'number_of_days': attendance_days,
            'number_of_hours': attendance_days * standard_hours,
            'contract_id': contract.id,
        })

        # 4. Add each leave type as separate line
        seq = 2
        for leave_data in sorted(leave_by_type.values(), key=lambda x: x['name']):
            result.append({
                'sequence': seq,
                'code': leave_data['code'],
                'name': leave_data['name'],
                'number_of_days': leave_data['days'],
                'number_of_hours': leave_data['hours'],
                'contract_id': contract.id,
            })
            seq += 1

        # 5. Add TOTAL_DAYS line (sum of attendance + leaves)
        total_days = attendance_days + total_leave_days
        result.append({
            'sequence': 97,
            'code': 'TOTAL_DAYS',
            'name': _('Tổng ngày công trong kỳ'),
            'number_of_days': round(total_days, 2),
            'number_of_hours': round(total_days * standard_hours, 2),
            'contract_id': contract.id,
        })

        # 6. Add ACTUAL_DAYS line (actual working days in period)
        result.append({
            'sequence': 98,
            'code': 'ACTUAL_DAYS',
            'name': _('Ngày công thực tế trong kỳ'),
            'number_of_days': round(actual_working_days, 2),
            'number_of_hours': round(actual_working_days * standard_hours, 2),
            'contract_id': contract.id,
        })

        # 7. Add UNPAID line = ACTUAL_DAYS - TOTAL_DAYS
        unpaid_days = actual_working_days - total_days
        if unpaid_days > 0:
            result.append({
                'sequence': 99,
                'code': 'UNPAID',
                'name': _('Ngày vắng không lương'),
                'number_of_days': round(unpaid_days, 2),
                'number_of_hours': round(unpaid_days * standard_hours, 2),
                'contract_id': contract.id,
            })

        return result

    def _get_detailed_worked_days(self, contracts, date_from, date_to):
        """
        Calculate detailed worked days: Attendance + Leaves + OT
        (For standard salary structures)
        """
        if not contracts:
            return []

        employee = contracts[0].employee_id
        if not employee:
            return []

        contract = contracts[0]
        standard_hours = contract.resource_calendar_id.hours_per_day or 8.0
        user_tz = timezone(self.env.user.tz or 'UTC')

        result = []

        # 1. Count actual attendance days (not WORK100 from calendar)
        attendances = self._get_attendances(employee, date_from, date_to)
        
        attendance_dates = set()
        daily_attendance = {}
        
        if attendances:
            for att in attendances:
                local_date = att.check_in.astimezone(user_tz).date()
                attendance_dates.add(local_date)
                
                if local_date not in daily_attendance:
                    daily_attendance[local_date] = {
                        'total_hours': 0,
                        'overtime_type': att.overtime_type
                    }
                daily_attendance[local_date]['total_hours'] += att.worked_hours
            
            hours_summary = self._calculate_hours_summary(
                daily_attendance, 
                standard_hours
            )

            # Add total attendance days (all days including weekend/holiday)
            total_attendance_days = len(attendance_dates)
            if total_attendance_days > 0:
                result.append({
                    'sequence': 0,
                    'code': 'ATTENDANCE',
                    'name': _('Total Attendance Days'),
                    'number_of_days': total_attendance_days,
                    'number_of_hours': total_attendance_days * standard_hours,
                    'contract_id': contract.id,
                })

            # Add WORK100 (only normal working hours)
            if hours_summary['normal_days'] > 0:
                result.append({
                    'sequence': 1,
                    'code': 'WORK100',
                    'name': _('Normal Working Days paid at 100%'),
                    'number_of_days': hours_summary['normal_days'],
                    'number_of_hours': hours_summary['normal_hours'],
                    'contract_id': contract.id,
                })

            # Add OT lines
            self._add_overtime_lines(result, hours_summary, standard_hours, contract)

        # 2. Add paid leaves (each type separately)
        leaves = self.env['hr.leave'].search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate'),
            ('holiday_status_id.unpaid', '=', False),
            '|',
            '&',
            ('request_date_from', '>=', date_from),
            ('request_date_from', '<=', date_to),
            '&',
            ('request_date_to', '>=', date_from),
            ('request_date_to', '<=', date_to),
        ])

        # Group leaves by type
        leave_by_type = {}
        seq = 10
        
        for leave in leaves:
            leave_type = leave.holiday_status_id
            days = abs(leave.number_of_days)
            hours = abs(leave.number_of_hours or (days * standard_hours))
            
            if days <= 0:
                continue
            
            if leave_type.id not in leave_by_type:
                leave_by_type[leave_type.id] = {
                    'name': leave_type.name,
                    'code': leave_type.code or f'LEAVE_{leave_type.id}',
                    'days': 0,
                    'hours': 0,
                }
            
            leave_by_type[leave_type.id]['days'] += days
            leave_by_type[leave_type.id]['hours'] += hours

        # Add each leave type
        for leave_data in sorted(leave_by_type.values(), key=lambda x: x['name']):
            result.append({
                'sequence': seq,
                'code': leave_data['code'],
                'name': leave_data['name'],
                'number_of_days': leave_data['days'],
                'number_of_hours': leave_data['hours'],
                'contract_id': contract.id,
            })
            seq += 1

        # Filter by structure type (OT structure only shows OT lines)
        return self._filter_by_structure(result)

    def _get_attendances(self, employee, date_from, date_to):
        """Query valid attendances in period"""
        return self.env['hr.attendance'].search([
            ('employee_id', '=', employee.id),
            ('check_in', '>=', date_from),
            ('check_in', '<=', date_to),
            ('check_out', '!=', False),
            ('worked_hours', '>', 0)
        ])

    def _group_attendances_by_date(self, attendances, tz):
        """Group attendances by local date"""
        daily_data = {}
        
        for att in attendances:
            local_date = att.check_in.astimezone(tz).date()
            
            if local_date not in daily_data:
                daily_data[local_date] = {
                    'total_hours': 0,
                    'overtime_type': att.overtime_type
                }
            
            daily_data[local_date]['total_hours'] += att.worked_hours
        
        return daily_data

    def _calculate_hours_summary(self, daily_data, standard_hours):
        """Calculate hours breakdown by day type"""
        summary = {
            'normal_days': 0, 'normal_hours': 0,
            'ot_normal': 0, 'ot_weekend': 0, 'ot_holiday': 0,
        }
        
        for work_date, data in daily_data.items():
            hours = data['total_hours']
            ot_type = data.get('overtime_type', 'normal')
            
            if ot_type == 'holiday':
                summary['ot_holiday'] += hours
                
            elif ot_type == 'weekend':
                summary['ot_weekend'] += hours
                
            else:
                summary['normal_days'] += 1
                summary['normal_hours'] += min(hours, standard_hours)
                
                if hours > standard_hours:
                    summary['ot_normal'] += (hours - standard_hours)
        
        return summary

    def _add_overtime_lines(self, res, hours_summary, standard_hours, contract):
        """Add overtime lines to result"""
        ot_configs = [
            ('OT_NORMAL', 'OT Normal Day (150%)', 
             hours_summary['ot_normal'], 21),
            ('OT_WEEKEND', 'OT Weekend (200%)', 
             hours_summary['ot_weekend'], 22),
            ('OT_HOLIDAY', 'OT Holiday (300%)', 
             hours_summary['ot_holiday'], 23),
        ]
        
        for code, name, hours, sequence in ot_configs:
            if hours > 0:
                res.append({
                    'sequence': sequence,
                    'code': code,
                    'name': _(name),
                    'number_of_hours': hours,
                    'number_of_days': hours / standard_hours,
                    'contract_id': contract.id,
                })

    def _fix_leave_signs(self, res):
        """Ensure all leaves have positive values"""
        for line in res:
            code = line.get('code', '')
            if code != 'WORK100' and not code.startswith('OT_'):
                line['number_of_days'] = abs(line.get('number_of_days', 0))
                line['number_of_hours'] = abs(line.get('number_of_hours', 0))

    def _filter_by_structure(self, res):
        """Filter result lines based on salary structure"""
        is_overtime_structure = (
            self.struct_id and 
            self.struct_id.code == 'OVERTIME'
        )
        
        if is_overtime_structure:
            return [line for line in res 
                    if line.get('code', '').startswith('OT_')]
        else:
            return [line for line in res 
                    if not line.get('code', '').startswith('OT_')]

    def compute_sheet(self):
        """Override to compute detail lines"""
        res = super().compute_sheet()
        self._compute_detail_lines()
        return res

    def _compute_detail_lines(self):
        """Compute attendance and salary detail lines"""
        pass