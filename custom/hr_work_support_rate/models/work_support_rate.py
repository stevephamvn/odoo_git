# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date, timedelta

class WorkSupportRate(models.Model):
    _name = 'work.support.rate'
    _description = 'Cấu hình Tỷ lệ Hoàn thành Công việc Hàng tháng'
    _order = 'period desc, employee_id'

    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True,
        ondelete='cascade'
    )

    employee_db_id = fields.Integer(
        string='ID',
        related='employee_id.id',
        store=True,
        readonly=True
    )

    employee_code = fields.Char(
        string="Mã Nhân Viên",
        related='employee_id.x_manhanvien',
        store=True,
        readonly=True
    )

    period = fields.Date(
        string='Kỳ (Tháng/Năm)',
        required=True,
    )

    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        related='employee_id.department_id',
        store=True,
        readonly=True
    )

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        related='employee_id.company_id',
        store=True,
        readonly=True
    )

    # --- CÁC TRƯỜNG TỶ LỆ (ĐÃ RÚT GỌN NHÃN) ---
    direct_support_rate = fields.Float(
        string='Tỷ lệ HT CV trực tiếp / KQKD', # <-- ĐÃ SỬA
        default=0.0
    )

    installation_support_rate = fields.Float(
        string='Tỷ lệ HT CV lắp đặt', # <-- ĐÃ SỬA
        default=0.0
    )

    collection_support_rate = fields.Float(
        string='Tỷ lệ HT CV thu thuê bao', # <-- ĐÃ SỬA
        default=0.0
    )

    maintenance_support_rate = fields.Float(
        string='Tỷ lệ HT CV Bảo trì', # <-- ĐÃ SỬA
        default=0.0
    )

    leave_support_rate = fields.Float(
        string='Tỷ lệ HT CV ngày phép', # <-- ĐÃ SỬA
        compute='_compute_leave_support_rate',
        store=True,
        readonly=True,
        digits=(5, 2)
    )

    # --- LƯƠNG ỨNG/KỲ 1 ---
    advance_salary = fields.Monetary(
        string='Lương ứng/Lương kỳ 1',
        default=0.0,
        currency_field='currency_id',
        help='Số tiền lương ứng hoặc lương kỳ 1 của nhân viên trong tháng'
    )

    # ========== THÊM MỚI ==========
    deposit_amount = fields.Monetary(
        string='Ký quỹ',
        default=0.0,
        currency_field='currency_id',
        help='Số tiền ký quỹ của nhân viên trong tháng'
    )
    
    productivity_allowance = fields.Monetary(
        string='Phụ cấp năng suất',
        default=0.0,
        currency_field='currency_id',
        help='Số tiền phụ cấp năng suất của nhân viên trong tháng'
    )
    # ========== KẾT THÚC THÊM MỚI ==========

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        related='company_id.currency_id',
        store=True,
        readonly=True
    )

    # -------------------------------
    # 🔹 HÀM TÍNH leave_support_rate
    # -------------------------------
    @api.depends('direct_support_rate', 'period', 'employee_id')
    def _compute_leave_support_rate(self):
        """
        Nếu nhân viên KHÔNG có ngày nghỉ phép nào trong tháng → leave_support_rate = 0
        Ngược lại → leave_support_rate = direct_support_rate * 0.7
        """
        Leave = self.env['hr.leave']
        for record in self:
            if not record.period or not record.employee_id:
                record.leave_support_rate = 0.0
                continue

            # Tính ngày đầu và cuối tháng
            first_day = record.period.replace(day=1)
            next_month = (first_day + timedelta(days=32)).replace(day=1)
            last_day = next_month - timedelta(days=1)

            # Tìm nghỉ phép đã được phê duyệt trong tháng
            leaves = Leave.search([
                ('employee_id', '=', record.employee_id.id),
                ('state', '=', 'validate'),
                ('request_date_from', '<=', last_day),
                ('request_date_to', '>=', first_day),
            ], limit=1)

            # Nếu KHÔNG có nghỉ phép nào → = 0
            if not leaves:
                record.leave_support_rate = 0.0
            else:
                record.leave_support_rate = record.direct_support_rate * 0.7

    # --- RÀNG BUỘC DỮ LIỆU ---
    _sql_constraints = [
        ('employee_period_uniq',
         'unique(employee_id, period)',
         'Tỷ lệ cho nhân viên này trong tháng này đã tồn tại!'),
        ('direct_support_rate_check',
         'CHECK(direct_support_rate >= 0 AND direct_support_rate <= 100)',
         'Tỷ lệ hoàn thành trực tiếp phải từ 0 đến 100%!'),
        ('installation_support_rate_check',
         'CHECK(installation_support_rate >= 0 AND installation_support_rate <= 100)',
         'Tỷ lệ hoàn thành lắp đặt phải từ 0 đến 100%!'),
        ('collection_support_rate_check',
         'CHECK(collection_support_rate >= 0 AND collection_support_rate <= 100)',
         'Tỷ lệ hoàn thành thu thuê bao phải từ 0 đến 100%!'),
        ('maintenance_support_rate_check',
         'CHECK(maintenance_support_rate >= 0 AND maintenance_support_rate <= 100)',
         'Tỷ lệ hoàn thành bảo trì phải từ 0 đến 100%!'),
        ('advance_salary_check',
         'CHECK(advance_salary >= 0)',
         'Lương ứng/Kỳ 1 không được âm!'),
        
        # ========== THÊM MỚI ==========
        ('deposit_amount_check',
         'CHECK(deposit_amount >= 0)',
         'Tiền ký quỹ không được âm!'),
        ('productivity_allowance_check',
         'CHECK(productivity_allowance >= 0)',
         'Phụ cấp năng suất không được âm!'),
        # ========== KẾT THÚC THÊM MỚI ==========
    ]

    @api.onchange('period')
    def _onchange_period(self):
        if self.period:
            self.period = self.period.replace(day=1)

    @api.constrains('period')
    def _check_period_is_first_day(self):
        for record in self:
            if record.period and record.period.day != 1:
                raise ValidationError("Ngày phải là ngày đầu tiên của tháng.")

    # Ràng buộc python (vẫn giữ nguyên, chỉ đổi thông báo lỗi nếu cần)
    @api.constrains('direct_support_rate', 'installation_support_rate', 'collection_support_rate', 'maintenance_support_rate')
    def _check_rates_range(self):
        for record in self:
            if not (0 <= record.direct_support_rate <= 100):
                raise ValidationError("Tỷ lệ HT CV trực tiếp / KQKD phải từ 0 đến 100%!")
            if not (0 <= record.installation_support_rate <= 100):
                raise ValidationError("Tỷ lệ HT CV lắp đặt phải từ 0 đến 100%!")
            if not (0 <= record.collection_support_rate <= 100):
                raise ValidationError("Tỷ lệ HT CV thu thuê bao phải từ 0 đến 100%!")
            if not (0 <= record.maintenance_support_rate <= 100):
                raise ValidationError("Tỷ lệ HT CV Bảo trì phải từ 0 đến 100%!")

    @api.constrains('advance_salary')
    def _check_advance_salary_positive(self):
        for record in self:
            if record.advance_salary < 0:
                raise ValidationError("Lương ứng/Kỳ 1 không được âm!")

    # ========== THÊM MỚI ==========
    @api.constrains('deposit_amount')
    def _check_deposit_amount_positive(self):
        for record in self:
            if record.deposit_amount < 0:
                raise ValidationError("Tiền ký quỹ không được âm!")

    @api.constrains('productivity_allowance')
    def _check_productivity_allowance_positive(self):
        for record in self:
            if record.productivity_allowance < 0:
                raise ValidationError("Phụ cấp năng suất không được âm!")
    # ========== KẾT THÚC THÊM MỚI ==========

    def name_get(self):
        result = []
        for record in self:
            if record.employee_id and record.period:
                employee_name = record.employee_id.name or 'N/A'
                employee_code = record.employee_code or 'N/A'
                period_str = record.period.strftime('%m/%Y')
                name = f"{employee_name} [{employee_code}] - {period_str}"
            else:
                name = 'Cấu hình mới'
            result.append((record.id, name))
        return result