# -*- coding: utf-8 -*-

from odoo import models, api


class HrEmployeeCvReport(models.AbstractModel):
    _name = 'report.my_custom_hr.report_employee_cv_horizontal'
    _description = 'Báo cáo lý lịch trích ngang'

    @api.model
    def _get_report_values(self, docids, data=None):
        employees = self.env['hr.employee'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'hr.employee',
            'docs': employees,
            'data': data,
        }


class HrEmployeeCv2C98Report(models.AbstractModel):
    _name = 'report.my_custom_hr.report_employee_cv_2c98'
    _description = 'Báo cáo lý lịch mẫu 2C-98'

    @api.model
    def _get_report_values(self, docids, data=None):
        employees = self.env['hr.employee'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'hr.employee',
            'docs': employees,
            'data': data,
        }
