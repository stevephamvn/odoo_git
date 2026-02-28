from odoo import fields, models, api


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    dependent_ids = fields.One2many(
        "hr.employee.dependent", "employee_id", string="Người phụ thuộc"
    )
    
    ngay_tuyen_dung = fields.Date(
        string="Ngày được tuyển dụng",
        compute="_compute_thong_tin_tuyen_dung",
        store=True,
        help="Ngày bắt đầu của hợp đồng đầu tiên"
    )
    
    co_quan_dau_tien = fields.Char(
        string="Cơ quan đầu tiên",
        compute="_compute_thong_tin_tuyen_dung",
        store=True,
        help="Phòng ban/Cơ quan khi được tuyển dụng (từ hợp đồng đầu tiên)"
    )
    
    @api.depends('contract_ids', 'contract_ids.date_start', 'contract_ids.department_id')
    def _compute_thong_tin_tuyen_dung(self):
        """Lấy thông tin từ hợp đồng đầu tiên: ngày tuyển dụng và cơ quan"""
        for employee in self:
            contracts = employee.contract_ids.sorted(key=lambda c: c.date_start or fields.Date.today())
            if contracts:
                first_contract = contracts[0]
                # Ngày bắt đầu của hợp đồng đầu tiên
                employee.ngay_tuyen_dung = first_contract.date_start
                # Phòng ban/Cơ quan từ hợp đồng đầu tiên (chỉ tên, không bao gồm parent)
                employee.co_quan_dau_tien = first_contract.department_id.name if first_contract.department_id else ''
            else:
                employee.ngay_tuyen_dung = False
                employee.co_quan_dau_tien = ''

    def _auto_init(self):
        """Recompute stored fields khi nâng cấp module"""
        res = super()._auto_init()
        # Force recompute co_quan_dau_tien để dùng name thay vì complete_name
        self.env.add_to_compute(
            self._fields['co_quan_dau_tien'],
            self.search([])
        )
        return res
