# -*- coding: utf-8 -*-
from odoo import models, fields, api

class HrContractWageHistory(models.Model):
    _name = 'hr.contract.wage.history'
    _description = 'Lịch sử Thay đổi Lương'
    _order = 'date_apply desc, id desc'

    contract_id = fields.Many2one('hr.contract', string='Hợp đồng', required=True, ondelete='cascade')
    date_apply = fields.Date(string='Ngày hiệu lực', required=True)
    old_wage = fields.Monetary(string='Lương cũ', currency_field='currency_id')
    new_wage = fields.Monetary(string='Lương mới', currency_field='currency_id')
    reason = fields.Char(string='Lý do điều chỉnh')
    user_id = fields.Many2one('res.users', string='Người thực hiện', default=lambda self: self.env.user)
    currency_id = fields.Many2one(related='contract_id.currency_id', string='Tiền tệ')
    
    # Trường mới: Đính kèm file PDF hoặc ảnh
    attachment_ids = fields.Many2many(
        'ir.attachment', 
        'wage_history_attachment_rel',
        'wage_history_id', 
        'attachment_id',
        string='Tài liệu đính kèm',
        help='Đính kèm file PDF hoặc ảnh liên quan đến điều chỉnh lương'
    )
    attachment_count = fields.Integer(string='Số tài liệu', compute='_compute_attachment_count')

    @api.depends('attachment_ids')
    def _compute_attachment_count(self):
        for record in self:
            record.attachment_count = len(record.attachment_ids)

class HrContract(models.Model):
    _inherit = 'hr.contract'

    wage_history_ids = fields.One2many('hr.contract.wage.history', 'contract_id', string='Lịch sử Lương')

    def action_open_wage_wizard(self):
        """Mở Popup để cập nhật lương"""
        self.ensure_one()
        return {
            'name': 'Điều Chỉnh Lương',
            'type': 'ir.actions.act_window',
            'res_model': 'wage.update.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
                'default_current_wage': self.wage,
            }
        }