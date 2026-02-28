# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date

class HrAnnouncement(models.Model):
    _inherit = 'hr.announcement'

    # --- 1. THÔNG TIN CƠ BẢN ---
    name = fields.Char(string='Tiêu đề', required=True)
    is_announcement = fields.Boolean(string='Thông báo chung', help='Check nếu là thông báo chung toàn công ty')
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('to_approve', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái', default='draft', tracking=True)

    company_id = fields.Many2one('res.company', string='Công ty', default=lambda self: self.env.company)

    # --- 2. THÔNG TIN HỒ SƠ & TỜ TRÌNH ---
    submission_code = fields.Char(string='Mã tờ trình')
    date_start = fields.Date(string='Ngày hiệu lực', default=fields.Date.context_today)
    date_end = fields.Date(string='Ngày hết hạn', required=False, default=False)  # Override để bỏ required và default từ module gốc
    
    # Phân loại đối tượng (Logic mới)
    decision_scope = fields.Selection([
        ('individual', 'Cá nhân'),
        ('collective', 'Tập thể')
    ], string='Phạm vi áp dụng', default='individual')

    # Các trường quan hệ (Relational)
    employee_ids = fields.Many2many('hr.employee', string='Nhân viên được khen thưởng')
    department_ids = fields.Many2many('hr.department', string='Phòng ban được khen thưởng')
    position_ids = fields.Many2many('hr.job', string='Vị trí công việc')

    # Trường ẩn dùng để filter logic cũ (giữ lại để tương thích)
    announcement_type = fields.Selection([
        ('employee', 'Nhân viên'),
        ('department', 'Phòng ban'),
        ('job_position', 'Vị trí công việc')
    ], string='Loại đối tượng')

    # --- 3. TÀI LIỆU ĐÍNH KÈM (MỚI) ---
    # File Báo cáo thành tích
    achievement_report_file = fields.Binary(string='File Báo cáo thành tích')
    achievement_report_filename = fields.Char(string='Tên file báo cáo')
    
    # File Quyết định gốc
    decision_file = fields.Binary(string='File Quyết định (Scan)')
    decision_filename = fields.Char(string='Tên file quyết định')
    
    # Các file khác
    attachment_id = fields.Many2many('ir.attachment', string='Đính kèm tờ trình')

    # --- 4. CHI TIẾT QUYẾT ĐỊNH KHEN THƯỞNG ---
    decision_number = fields.Char(string='Số quyết định')
    decision_date = fields.Date(string='Ngày quyết định', default=fields.Date.context_today)
    issuing_unit = fields.Char(string='Đơn vị cấp quyết định')
    
    signer_name = fields.Char(string='Người ký quyết định')
    signer_position = fields.Char(string='Chức vụ người ký')

    # Nội dung chi tiết
    decision_summary = fields.Text(string='Trích yếu quyết định')
    reward_content = fields.Text(string='Nội dung khen thưởng chi tiết')
    announcement = fields.Html(string='Nội dung hiển thị (Letter)')

    # --- 5. DANH MỤC LOV (MỚI) ---
    emulation_title = fields.Selection([
        ('ahll', 'Anh hùng lực lượng vũ trang/Lao động'),
        ('hcl', 'Huân chương lao động'),
        ('cstd_tq', 'Chiến sĩ thi đua toàn quốc'),
        ('cstd_cap_bo', 'Chiến sĩ thi đua cấp Bộ/Ngành'),
        ('gvn', 'Giáo viên dạy giỏi'),
        ('none', 'Không có danh hiệu'),
    ], string='Danh hiệu thi đua')

    reward_level = fields.Selection([
        ('ldtt', 'Lao động tiên tiến'),
        ('cstd_cs', 'Chiến sĩ thi đua cơ sở'),
        ('bk_ubnd', 'Bằng khen UBND TP'),
        ('bk_dai', 'Bằng khen Đài THVN'),
        ('bk_bo', 'Bằng khen Bộ TTTT'),
        ('bk_cp', 'Bằng khen Chính phủ, Nhà nước'),
        ('giay_khen', 'Giấy khen'),
        ('other', 'Khác')
    ], string='Hình thức khen thưởng')

    # --- LOGIC XỬ LÝ ---
    @api.constrains('date_start', 'date_end')
    def _check_date_start(self):
        """Override: Kiểm tra ngày bắt đầu phải nhỏ hơn ngày kết thúc (chỉ khi cả 2 đều có giá trị)"""
        for record in self:
            if record.date_start and record.date_end and record.date_start > record.date_end:
                raise ValidationError(_("Ngày hiệu lực phải nhỏ hơn Ngày hết hạn"))

    @api.onchange('decision_scope')
    def _onchange_decision_scope(self):
        """Tự động cập nhật announcement_type để tương thích logic hiển thị"""
        if self.decision_scope == 'individual':
            self.announcement_type = 'employee'
            self.department_ids = False
        elif self.decision_scope == 'collective':
            self.announcement_type = 'department'
            self.employee_ids = False

    def action_sent_announcement(self):
        self.write({'state': 'to_approve'})

    def action_approve_announcement(self):
        self.write({'state': 'approved'})

    def action_reject_announcement(self):
        self.write({'state': 'rejected'}) # Đổi về rejected thay vì draft để rõ nghĩa
    
    def action_reset_draft(self):
        self.write({'state': 'draft'})