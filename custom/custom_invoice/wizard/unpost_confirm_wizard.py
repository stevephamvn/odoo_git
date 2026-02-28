# -*- coding: utf-8 -*-
from odoo import models, fields

class UnpostConfirmWizard(models.TransientModel):
    _name = 'unpost.confirm.wizard'
    _description = 'Xác nhận Unpost Hóa đơn'

    invoice_id = fields.Many2one('custom.invoice', string='Hóa đơn', required=True)
    message = fields.Text(string='Thông báo', readonly=True, 
                         default='Bạn có chắc chắn muốn chuyển hóa đơn này về trạng thái Nháp không?')

    def action_confirm_unpost(self):
        """Xác nhận unpost hóa đơn"""
        if self.invoice_id:
            self.invoice_id.state = 'draft'
        return {'type': 'ir.actions.act_window_close'}

    def action_cancel(self):
        """Hủy bỏ"""
        return {'type': 'ir.actions.act_window_close'}