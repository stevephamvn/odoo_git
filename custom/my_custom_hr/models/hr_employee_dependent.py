from odoo import fields, models, _
from odoo.exceptions import UserError

class HrEmployeeDependent(models.Model):
    _name = "hr.employee.dependent"
    _description = "HR Employee Dependent"
    _order = "id desc"

    employee_id = fields.Many2one(
        "hr.employee", string="Employee", required=True, ondelete="cascade", index=True
    )
    
    # Related fields để hiển thị trong list view
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        related='employee_id.company_id',
        store=True,
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        related='employee_id.department_id',
        store=True,
    )
    employee_name = fields.Char(
        string='Họ tên nhân viên',
        related='employee_id.name',
        store=True,
    )

    relation = fields.Char(string="Mối quan hệ", required=True)
    name = fields.Char(string="Họ tên", required=True)
    birth_date = fields.Date(string="Ngày sinh")
    identification_id = fields.Char(string="CCCD")
    tax_code = fields.Char(string="Mã số thuế")
    is_active = fields.Boolean(
        string="Đang sử dụng",
        default=True,
        help="Đánh dấu người phụ thuộc còn được tính/áp dụng hay không"
    )

    attachment_ids = fields.Many2many(
        "ir.attachment",
        "hr_employee_dependent_ir_attachment_rel",
        "dependent_id",
        "attachment_id",
        string="File đính kèm",
    )

    def action_download_attachment(self):
        """Tải file đính kèm"""
        self.ensure_one()
        if not self.attachment_ids:
            raise UserError(_('Không có file đính kèm!'))
        
        attachment = self.attachment_ids[0]  # Lấy file đầu tiên
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
