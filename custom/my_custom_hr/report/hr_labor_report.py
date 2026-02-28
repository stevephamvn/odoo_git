# -*- coding: utf-8 -*-

from odoo import models, api


class HrLaborReport(models.AbstractModel):
    _name = 'report.my_custom_hr.report_labor'
    _description = 'Báo cáo lao động'

    @api.model
    def _get_report_values(self, docids, data=None):
        report_type = data.get('report_type', 'periodic') if data else 'periodic'
        
        return {
            'doc_ids': docids,
            'doc_model': 'hr.labor.report.wizard',
            'docs': self.env['hr.labor.report.wizard'].browse(docids),
            'report_type': report_type,
            'data': data or {},
        }
