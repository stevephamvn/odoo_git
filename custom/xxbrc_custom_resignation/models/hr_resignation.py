from odoo import api, models, fields, _

class HrResignation(models.Model):
    _inherit = 'hr.resignation'

    # Việt hóa nhãn các trường dữ liệu (Fields)
    name = fields.Char(string='Số phiếu', default='Mới')
    employee_id = fields.Many2one('hr.employee', string="Nhân viên")
    department_id = fields.Many2one('hr.department', string="Phòng ban")
    employee_contract = fields.Char(string="Hợp đồng lao động")
    
    joined_date = fields.Date(string="Ngày vào làm")
    resign_confirm_date = fields.Date(string="Ngày xác nhận")
    expected_revealing_date = fields.Date(string="Ngày làm việc cuối cùng")
    approved_revealing_date = fields.Date(string="Ngày làm việc cuối cùng đã duyệt")
    notice_period = fields.Integer(string="Thời hạn báo trước (ngày)")
    
    # Với Selection field, chỉ cần đổi string của field 
    # (Nếu muốn đổi giá trị bên trong thì dùng selection_add hoặc redefine)
    resignation_type = fields.Selection([
        ('resigned', 'Nghỉ việc thông thường'),
        ('fired', 'Bị sa thải')
    ], string="Loại thôi việc")
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirm', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('cancel', 'Đã hủy')
    ], string='Trạng thái', default='draft')
    reason = fields.Text(string="Lý do")

    @api.model
    def create(self, vals):
        # Nếu tên hiện tại là "Mới" hoặc chưa có tên, hệ thống sẽ lấy số thứ tự tiếp theo
        if vals.get('name', 'Mới') == 'Mới':
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.resignation') or 'Mới'
        return super(HrResignation, self).create(vals)