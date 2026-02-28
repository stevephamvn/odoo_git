from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import timedelta

ATTENDANCE_CODE_MAP = [
    ("X", "Công (mặc định)"),
    ("X/2", "Nửa công (4h)"),
    ("P", "Phép"),
    ("P2", "Phép nửa ngày"),
    ("KO", "Không lương"),
    ("KO2", "Không lương nửa ngày"),
    ("TS", "Thai sản"),
    ("TS2", "Thai sản nửa ngày"),
    ("L", "Lễ"),
    ("L2", "Lễ nửa ngày"),
    ("H", "Hiếu"),
    ("H2", "Hiếu nửa ngày"),
    ("HY", "Hỷ"),
    ("HY2", "Hỷ nửa ngày"),
    ("OFF", "Nghỉ"),
]


class HrDailyAttendance(models.Model):
    _name = "hr.daily.attendance"
    _description = "Daily Attendance (per employee per day)"
    _order = "date desc, employee_id"
    _rec_name = "name"

    # Hiển thị
    name = fields.Char(string="Hiển thị", compute="_compute_name", store=True)

    employee_id = fields.Many2one(
        "hr.employee",
        string="Nhân viên",
        required=True,
        index=True,
    )

    # Mã nhân viên lấy từ employee (field chuẩn trong hệ thống của bạn)
    x_manhanvien = fields.Char(
        string="Mã nhân viên",
        related="employee_id.x_manhanvien",
        store=True,
        index=True,
        readonly=True,
    )

    date = fields.Date(
        string="Ngày",
        required=True,
        index=True,
    )

    attendance_code = fields.Selection(
        ATTENDANCE_CODE_MAP,
        string="Ký hiệu",
        default="X",
        required=True,
        index=True,
    )

    workday_value = fields.Float(
        string="Giá trị ngày công",
        compute="_compute_workday_value",
        store=True,
    )

    check_in = fields.Datetime(string="Đăng nhập")
    check_out = fields.Datetime(string="Đăng xuất")

    work_hours = fields.Float(
        string="Thời gian làm việc (giờ)",
        default=0.0,
        help="Giờ làm việc thực tế (lấy từ hr.attendance hoặc nhập tay)",
    )

    expected_hours = fields.Float(
        string="Số h làm thực tế",
        default=0.0,
        help="Tổng số giờ làm việc thực tế (đã trừ nghỉ trưa) từ bảng hr.attendance - expected_hours",
    )

    overtime_hours = fields.Float(string="Giờ làm thêm", default=0.0)

    note = fields.Char(string="Ghi chú")

    monthly_sheet_id = fields.Many2one(
        "hr.monthly.attendance",
        string="Bảng công tháng",
        ondelete="set null",
        index=True,
    )
    monthly_line_id = fields.Many2one(
        "hr.monthly.attendance.line",
        string="Dòng bảng công tháng",
        ondelete="set null",
        index=True,
    )

    company_id = fields.Many2one(
        "res.company",
        related="employee_id.company_id",
        store=True,
        index=True,
        readonly=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        related="employee_id.department_id",
        store=True,
        index=True,
        readonly=True,
    )

    _sql_constraints = [
        (
            "daily_unique_employee_date",
            "unique (employee_id, date)",
            "Mỗi nhân viên chỉ được có một bản ghi chấm công trong một ngày.",
        ),
    ]

    @api.depends("attendance_code")
    def _compute_workday_value(self):
        mapping = {
            # Công
            "X": 1.0,
            "X/2": 0.5,  # Nửa công (4h)
            "W": 1.0,  # alias (để tránh lỗi nếu dữ liệu cũ có W)

            # Phép
            "P": 1.0,
            "P2": 0.5,

            # Không lương / nghỉ
            "KO": 0.0,
            "KO2": 0.5,
            "OFF": 0.0,

            # Các loại nghỉ khác (có/không hưởng lương tuỳ quy ước; ở đây coi như ngày công)
            "TS": 1.0,
            "TS2": 0.5,
            "L": 1.0,
            "L2": 0.5,
            "H": 1.0,
            "H2": 0.5,
            "HY": 1.0,
            "HY2": 0.5,
        }
        for rec in self:
            rec.workday_value = mapping.get(rec.attendance_code or "X", 1.0)

    @api.depends("employee_id", "date", "check_in", "check_out")
    def _compute_name(self):
        """
        Nếu có checkin/checkout: "Tên (09:00 → 12:00)"
        Nếu không: "Tên - YYYY-MM-DD"
        """
        for rec in self:
            emp_name = rec.employee_id.name or "Chấm công"
            if rec.check_in and rec.check_out:
                start = fields.Datetime.context_timestamp(rec, rec.check_in).strftime("%H:%M")
                end = fields.Datetime.context_timestamp(rec, rec.check_out).strftime("%H:%M")
                rec.name = f"{emp_name} ({start} → {end})"
            else:
                rec.name = f"{emp_name} - {rec.date}" if rec.date else emp_name
    
    def action_sync_to_hr_attendance(self):
        """
        Đồng bộ thông tin từ hr.daily.attendance xuống hr.attendance
        - Nếu đã có record trong ngày này thì UPDATE
        - Nếu chưa có thì CREATE
        """
        self.ensure_one()
        
        if not self.employee_id or not self.date:
            raise UserError("Thiếu thông tin nhân viên hoặc ngày!")
        
        Attendance = self.env["hr.attendance"]
        
        # Tìm attendance record trong ngày này
        attendance_records = Attendance.search([
            ("employee_id", "=", self.employee_id.id),
            ("check_in", ">=", fields.Datetime.to_datetime(self.date)),
            ("check_in", "<", fields.Datetime.to_datetime(self.date + timedelta(days=1))),
        ])
        
        # Chuẩn bị dữ liệu
        vals = {
            "employee_id": self.employee_id.id,
            "check_in": self.check_in or fields.Datetime.to_datetime(self.date).replace(hour=8, minute=0),
            "check_out": self.check_out or fields.Datetime.to_datetime(self.date).replace(hour=17, minute=0),
            "expected_hours": self.expected_hours or 0.0,
            "worked_hours": self.work_hours or 0.0,
        }
        
        if attendance_records:
            # UPDATE record đầu tiên
            main_record = attendance_records[0]
            main_record.write(vals)
            
            # Xóa các record trùng lặp (nếu có)
            if len(attendance_records) > 1:
                attendance_records[1:].unlink()
            
            message = f"✅ Đã cập nhật hr.attendance ID={main_record.id}"
        else:
            # CREATE record mới
            new_record = Attendance.create(vals)
            message = f"✅ Đã tạo mới hr.attendance ID={new_record.id}"
        
        # Commit để đảm bảo lưu vào database
        self.env.cr.commit()
        
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Thành công",
                "message": message,
                "type": "success",
                "sticky": False,
            }
        }
