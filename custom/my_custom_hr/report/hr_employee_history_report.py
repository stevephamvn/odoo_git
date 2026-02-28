# -*- coding: utf-8 -*-

from odoo import models, api


class HrEmployeeHistoryReport(models.AbstractModel):
    _name = 'report.my_custom_hr.report_employee_history'
    _description = 'Báo cáo lịch sử nhân viên'

    @api.model
    def _get_report_values(self, docids, data=None):
        x_manhanvien = data.get('x_manhanvien') if data else None
        
        if x_manhanvien:
            employee = self.env['hr.employee'].browse(x_manhanvien)
        else:
            employee = self.env['hr.employee'].browse(docids)
        
        # Lấy hợp đồng
        contracts = []
        if data and data.get('include_contracts'):
            contracts = employee.contract_ids.sorted(key=lambda r: r.date_start, reverse=True)
        
        # Lấy thông tin gia đình
        family = []
        if data and data.get('include_family'):
            family = employee.family_info_ids
        
        return {
            'doc_ids': docids,
            'doc_model': 'hr.employee',
            'docs': employee,
            'employee': employee,
            'contracts': contracts,
            'family': family,
            'data': data or {},
        }
