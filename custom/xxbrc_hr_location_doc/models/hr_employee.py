# -*- coding: utf-8 -*-

from odoo import models, fields, _


class HrEmployeeLocationDoc(models.Model):
    """Extend hr.employee to show document locations"""
    _inherit = 'hr.employee'

    location_doc_ids = fields.One2many(
        'hr.location.doc',
        'employee_id',
        string='Vị trí Hồ sơ Tài liệu',
        help='Danh sách vị trí lưu trữ hồ sơ của nhân viên'
    )
    
    location_doc_count = fields.Integer(
        string='Số vị trí hồ sơ',
        compute='_compute_location_doc_count',
    )

    def _compute_location_doc_count(self):
        for employee in self:
            employee.location_doc_count = len(employee.location_doc_ids)

    def action_view_location_docs(self):
        """Mở danh sách vị trí hồ sơ của nhân viên"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Vị trí Hồ sơ - %s') % self.name,
            'res_model': 'hr.location.doc',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {
                'default_employee_id': self.id,
                'default_company_id': self.company_id.id,
                'default_department_id': self.department_id.id,
            },
        }
