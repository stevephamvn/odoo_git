# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    decision_count = fields.Integer(
        string='Số quyết định',
        compute='_compute_decision_count',
        store=False,
        help='Số lượng quyết định liên quan đến nhân viên này'
    )

    @api.depends('name')
    def _compute_decision_count(self):
        """Tính số lượng quyết định liên quan đến nhân viên"""
        for employee in self:
            employee.decision_count = self.env['hr.decision'].search_count([
                ('employee_ids', 'in', employee.id)
            ])

    def action_view_decisions(self):
        """Mở danh sách quyết định liên quan đến nhân viên"""
        self.ensure_one()
        return {
            'name': f'Quyết định - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.decision',
            'view_mode': 'list,form',
            'domain': [('employee_ids', 'in', self.id)],
            'context': {
                'default_employee_ids': [(6, 0, [self.id])],
                'search_default_filter_confirmed': 1,
            },
        }
