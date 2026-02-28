# -*- coding: utf-8 -*-

from odoo import models, fields, _


class HrEmployeeDiscipline(models.Model):
    """Extend hr.employee to show discipline count"""
    _inherit = 'hr.employee'

    discipline_ids = fields.Many2many(
        'hr.discipline',
        'hr_discipline_employee_rel',
        'employee_id',
        'discipline_id',
        string='Quyết định Kỷ luật'
    )
    
    discipline_count = fields.Integer(
        string='Số kỷ luật',
        compute='_compute_discipline_count'
    )

    def _compute_discipline_count(self):
        for employee in self:
            employee.discipline_count = len(employee.discipline_ids.filtered(
                lambda d: d.state == 'confirmed'
            ))

    def action_view_disciplines(self):
        """Mở danh sách quyết định kỷ luật của nhân viên"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Kỷ luật - %s') % self.name,
            'res_model': 'hr.discipline',
            'view_mode': 'list,form',
            'domain': [('employee_ids', 'in', self.id)],
            'context': {
                'default_employee_ids': [(6, 0, [self.id])],
                'default_scope': 'individual',
            },
        }
