# -*- coding: utf-8 -*-

from odoo import models, api
from dateutil.relativedelta import relativedelta


class HrEmployeeStatisticsReport(models.AbstractModel):
    _name = 'report.my_custom_hr.report_employee_statistics'
    _description = 'Báo cáo thống kê nhân sự'

    def _calculate_working_time(self, employee, date_to):
        """Tính thời gian làm việc"""
        if not employee.first_contract_date:
            return 0, 0
        
        delta = relativedelta(date_to, employee.first_contract_date)
        total_months = delta.years * 12 + delta.months
        years = total_months // 12
        months = total_months % 12
        
        return years, months

    @api.model
    def _get_report_values(self, docids, data=None):
        if data and 'employee_ids' in data:
            employees = self.env['hr.employee'].browse(data['employee_ids'])
        else:
            employees = self.env['hr.employee'].browse(docids)
        
        stats_type = data.get('statistics_type', 'working_time') if data else 'working_time'
        date_to = data.get('date_to') if data else None
        
        report_data = {}
        
        if stats_type == 'working_time':
            working_time_data = []
            for emp in employees:
                years, months = self._calculate_working_time(emp, date_to)
                working_time_data.append({
                    'employee': emp,
                    'years': years,
                    'months': months,
                })
            report_data['working_time'] = working_time_data
        
        return {
            'doc_ids': docids,
            'doc_model': 'hr.employee.statistics.wizard',
            'docs': self.env['hr.employee.statistics.wizard'].browse(docids),
            'employees': employees,
            'stats_type': stats_type,
            'report_data': report_data,
            'data': data or {},
        }
