# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError

class WageUpdateWizard(models.TransientModel):
    _name = 'wage.update.wizard'
    _description = 'Wizard Cập nhật Lương'

    contract_id = fields.Many2one('hr.contract', string='Hợp đồng', required=True)
    current_wage = fields.Monetary(string='Lương hiện tại', readonly=True, currency_field='currency_id')
    new_wage = fields.Monetary(string='Lương mới', required=True, currency_field='currency_id')
    date_apply = fields.Date(string='Ngày áp dụng', required=True, default=fields.Date.context_today)
    reason = fields.Char(string='Lý do thay đổi', required=True)
    currency_id = fields.Many2one(related='contract_id.currency_id')
    
    # Trường mới: Đính kèm file
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'wage_wizard_attachment_rel',
        'wizard_id',
        'attachment_id',
        string='Tài liệu đính kèm',
        help='Đính kèm file PDF hoặc ảnh (quyết định điều chỉnh lương, biên bản, v.v.)'
    )

    def action_confirm_wage_change(self):
        self.ensure_one()
        if self.new_wage < 0:
             raise UserError("Mức lương mới không thể là số âm!")
        
        # 1. Ghi log lịch sử
        history_record = self.env['hr.contract.wage.history'].create({
            'contract_id': self.contract_id.id,
            'date_apply': self.date_apply,
            'old_wage': self.current_wage,
            'new_wage': self.new_wage,
            'reason': self.reason,
        })

        # 2. Liên kết các file đính kèm với bản ghi lịch sử
        if self.attachment_ids:
            # Cập nhật res_model và res_id cho các attachment
            self.attachment_ids.write({
                'res_model': 'hr.contract.wage.history',
                'res_id': history_record.id,
            })
            # Liên kết với history record
            history_record.write({
                'attachment_ids': [(6, 0, self.attachment_ids.ids)]
            })

        # 3. Cập nhật lương mới vào Hợp đồng
        self.contract_id.write({
            'wage': self.new_wage
        })

        return {'type': 'ir.actions.act_window_close'}