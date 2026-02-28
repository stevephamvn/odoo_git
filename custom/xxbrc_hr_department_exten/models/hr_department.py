# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    def name_get(self):
        """Override để hiển thị chỉ tên phòng ban khi có context"""
        if self.env.context.get('show_short_name'):
            return [(dept.id, dept.name) for dept in self]
        return super().name_get()

    function_responsibilities = fields.Text(
        string='Chức năng nhiệm vụ',
        help='Chức năng, nhiệm vụ của phòng ban'
    )
    
    decision_ids = fields.One2many(
        'hr.department.decision',
        'department_id',
        string='Lịch sử quyết định',
        help='Danh sách các quyết định liên quan đến phòng ban'
    )
    
    decision_count = fields.Integer(
        string='Số lượng quyết định',
        compute='_compute_decision_count',
        store=True,
        help='Tổng số quyết định của phòng ban'
    )
    
    active_decision_count = fields.Integer(
        string='Số quyết định hiệu lực',
        compute='_compute_decision_count',
        store=True,
        help='Số quyết định đang có hiệu lực'
    )
    
    @api.depends('decision_ids', 'decision_ids.status')
    def _compute_decision_count(self):
        """Tính toán số lượng quyết định"""
        for department in self:
            department.decision_count = len(department.decision_ids)
            department.active_decision_count = len(
                department.decision_ids.filtered(lambda d: d.status == 'active')
            )
    
    def action_view_decisions(self):
        """Mở danh sách tất cả quyết định của phòng ban"""
        self.ensure_one()
        return {
            'name': f'Quyết định - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.department.decision',
            'view_mode': 'list,form',
            'domain': [('department_id', '=', self.id)],
            'context': {
                'default_department_id': self.id,
                'search_default_filter_active': 1,
            },
        }

    def action_view_active_decisions(self):
        """Mở danh sách quyết định đang hiệu lực của phòng ban"""
        self.ensure_one()
        return {
            'name': f'Quyết định hiệu lực - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.department.decision',
            'view_mode': 'list,form',
            'domain': [('department_id', '=', self.id), ('status', '=', 'active')],
            'context': {
                'default_department_id': self.id,
                'default_status': 'active',
            },
        }

    # ===== ĐỊNH BIÊN =====
    staffing_count = fields.Integer(
        string='Định biên',
        compute='_compute_staffing_count',
        help='Số lượng nhân sự định biên cho phòng ban (năm hiện tại)'
    )
    
    actual_employee_count = fields.Integer(
        string='Nhân sự hiện tại',
        compute='_compute_staffing_count',
        help='Số lượng nhân viên hiện tại trong phòng ban'
    )
    
    staffing_difference = fields.Integer(
        string='Chênh lệch',
        compute='_compute_staffing_count',
        help='Chênh lệch: Thực tế - Định biên'
    )

    def _compute_staffing_count(self):
        """Tính định biên và nhân sự thực tế của phòng ban"""
        current_year = fields.Date.today().year
        
        for dept in self:
            # Lấy định biên từ kế hoạch đã duyệt của năm hiện tại
            staffing_line = self.env['hr.staffing.plan.line'].search([
                ('department_id', '=', dept.id),
                ('plan_id.year', '=', current_year),
                ('plan_id.status', '=', 'confirmed'),
            ], limit=1, order='plan_id desc')
            
            dept.staffing_count = staffing_line.staffing_count if staffing_line else 0
            
            # Đếm nhân viên active trong phòng ban
            dept.actual_employee_count = self.env['hr.employee'].search_count([
                ('department_id', '=', dept.id),
                ('active', '=', True),
            ])
            
            dept.staffing_difference = dept.actual_employee_count - dept.staffing_count

    def action_view_staffing(self):
        """Mở phiếu kế hoạch định biên của phòng ban"""
        self.ensure_one()
        current_year = fields.Date.today().year
        
        # Tìm phiếu định biên đã duyệt có phòng ban này
        staffing_plans = self.env['hr.staffing.plan'].search([
            ('line_ids.department_id', '=', self.id),
            ('status', '=', 'confirmed'),
        ])
        
        if len(staffing_plans) == 1:
            # Nếu chỉ có 1 phiếu, mở form trực tiếp
            return {
                'name': f'Định biên - {self.name}',
                'type': 'ir.actions.act_window',
                'res_model': 'hr.staffing.plan',
                'view_mode': 'form',
                'res_id': staffing_plans.id,
            }
        else:
            # Nếu có nhiều phiếu, mở danh sách
            return {
                'name': f'Định biên - {self.name}',
                'type': 'ir.actions.act_window',
                'res_model': 'hr.staffing.plan',
                'view_mode': 'list,form',
                'domain': [('line_ids.department_id', '=', self.id)],
                'context': {
                    'search_default_filter_confirmed': 1,
                },
            }
