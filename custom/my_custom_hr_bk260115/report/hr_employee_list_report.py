# -*- coding: utf-8 -*-

from odoo import models, api
from dateutil.relativedelta import relativedelta


class HrEmployeeListReport(models.AbstractModel):
    _name = 'report.my_custom_hr.report_employee_list_detailed'
    _description = 'Báo cáo danh sách nhân viên chi tiết'

    @api.model
    def _get_report_values(self, docids, data=None):
        if data and 'employee_ids' in data:
            employees = self.env['hr.employee'].browse(data['employee_ids'])
        else:
            employees = self.env['hr.employee'].browse(docids)
        
        # Nhóm theo phòng ban
        departments = {}
        for emp in employees:
            dept_name = emp.department_id.name if emp.department_id else 'Chưa phân công'
            if dept_name not in departments:
                departments[dept_name] = []
            departments[dept_name].append(emp)
        
        return {
            'doc_ids': docids,
            'doc_model': 'hr.employee.list.report.wizard',
            'docs': self.env['hr.employee.list.report.wizard'].browse(docids),
            'employees': employees,
            'departments': departments,
            'data': data or {},
        }


class HrEmployeeListSummaryReport(models.AbstractModel):
    _name = 'report.my_custom_hr.report_employee_list_summary'
    _description = 'Báo cáo danh sách nhân viên tổng hợp'

    @api.model
    def _get_report_values(self, docids, data=None):
        if data and 'employee_ids' in data:
            employees = self.env['hr.employee'].browse(data['employee_ids'])
        else:
            employees = self.env['hr.employee'].browse(docids)
        
        # Thống kê theo phòng ban
        departments = employees.mapped('department_id')
        dept_stats = []
        
        for dept in departments:
            dept_employees = employees.filtered(lambda e: e.department_id == dept)
            working = len(dept_employees.filtered(lambda e: e.active))
            resigned = len(dept_employees.filtered(lambda e: not e.active))
            
            dept_stats.append({
                'department': dept.name or 'Chưa phân công',
                'working': working,
                'resigned': resigned,
                'total': working + resigned,
            })
        
        return {
            'doc_ids': docids,
            'doc_model': 'hr.employee.list.report.wizard',
            'docs': self.env['hr.employee.list.report.wizard'].browse(docids),
            'dept_stats': dept_stats,
            'data': data or {},
        }
