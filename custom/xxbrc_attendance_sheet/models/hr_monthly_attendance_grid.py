from odoo import api, fields, models, _
from odoo.exceptions import UserError
import calendar
from datetime import date, datetime, timedelta
import logging
import pytz


_logger = logging.getLogger(__name__)


class HrMonthlyAttendanceGrid(models.Model):
    """Model để hỗ trợ hiển thị grid view của chấm công tháng"""
    _name = "hr.monthly.attendance.grid"
    _description = "Monthly Attendance Grid View"
    _order = "year desc, month desc, employee_id"

    name = fields.Char(string="Hiển thị", compute="_compute_name", store=True)
    
    employee_id = fields.Many2one(
        "hr.employee",
        string="Nhân viên",
        required=True,
        index=True,
        ondelete="cascade",
    )
    
    employee_name = fields.Char(
        related="employee_id.name",
        string="Tên nhân viên",
        store=True,
    )
    
    x_manhanvien = fields.Char(
        related="employee_id.x_manhanvien",
        string="Mã nhân viên",
        store=True,
        index=True,
    )
    
    month = fields.Selection(
        [(str(i), f"Tháng {i}") for i in range(1, 13)],
        string="Tháng",
        required=True,
        index=True,
    )
    
    year = fields.Integer(
        string="Năm",
        required=True,
        default=lambda self: fields.Date.today().year,
        index=True,
    )
    
    department_id = fields.Many2one(
        "hr.department",
        related="employee_id.department_id",
        string="Phòng ban",
        store=True,
        index=True,
    )
    
    company_id = fields.Many2one(
        "res.company",
        related="employee_id.company_id",
        string="Công ty",
        store=True,
        index=True,
    )
    
    monthly_sheet_id = fields.Many2one(
        "hr.monthly.attendance",
        string="Bảng công tháng",
        ondelete="cascade",
        index=True,
    )
    
    # Các trường cho từng ngày trong tháng (1-31)
    day_01 = fields.Char(string="01")
    day_02 = fields.Char(string="02")
    day_03 = fields.Char(string="03")
    day_04 = fields.Char(string="04")
    day_05 = fields.Char(string="05")
    day_06 = fields.Char(string="06")
    day_07 = fields.Char(string="07")
    day_08 = fields.Char(string="08")
    day_09 = fields.Char(string="09")
    day_10 = fields.Char(string="10")
    day_11 = fields.Char(string="11")
    day_12 = fields.Char(string="12")
    day_13 = fields.Char(string="13")
    day_14 = fields.Char(string="14")
    day_15 = fields.Char(string="15")
    day_16 = fields.Char(string="16")
    day_17 = fields.Char(string="17")
    day_18 = fields.Char(string="18")
    day_19 = fields.Char(string="19")
    day_20 = fields.Char(string="20")
    day_21 = fields.Char(string="21")
    day_22 = fields.Char(string="22")
    day_23 = fields.Char(string="23")
    day_24 = fields.Char(string="24")
    day_25 = fields.Char(string="25")
    day_26 = fields.Char(string="26")
    day_27 = fields.Char(string="27")
    day_28 = fields.Char(string="28")
    day_29 = fields.Char(string="29")
    day_30 = fields.Char(string="30")
    day_31 = fields.Char(string="31")
    
    # Tổng kết - Đồng bộ với hr.monthly.attendance.line
    worked_days = fields.Float(
        string="Công",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày công thực tế (W, X - đã tính thứ 7 = 0.5)",
    )
    
    paid_leave_days = fields.Float(
        string="Phép",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày phép hưởng lương (P, P/2)",
    )
    
    unpaid_leave_days = fields.Float(
        string="Không lương",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày không lương (KO, KO/2)",
    )
    
    maternity_days = fields.Float(
        string="Thai sản",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày nghỉ thai sản (TS, TS/2)",
    )
    
    holiday_days = fields.Float(
        string="Lễ",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày nghỉ lễ (L, L/2)",
    )
    
    bereavement_days = fields.Float(
        string="Hiếu",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày nghỉ hiếu (H, H/2)",
    )
    
    wedding_days = fields.Float(
        string="Hỷ",
        compute="_compute_totals",
        store=True,
        help="Tổng số ngày nghỉ hỷ (HY, HY/2)",
    )
    
    overtime_hours = fields.Float(
        string="Giờ làm thêm",
        compute="_compute_totals",
        store=True,
        help="Tổng giờ làm thêm",
    )
    
    total_paid_days = fields.Float(
        string="Tổng ngày công",
        compute="_compute_totals",
        store=True,
        help="Tổng ngày công tính lương",
    )
    
    # Giữ lại để backward compatible
    total_workdays = fields.Float(
        related="worked_days",
        string="Công",
        store=False,
        readonly=True,
    )
    
    total_work_hours = fields.Float(
        related="overtime_hours",
        string="Tổng giờ công",
        store=False,
        readonly=True,
    )
    
    _sql_constraints = [
        (
            "grid_unique_employee_month_year",
            "unique (employee_id, month, year)",
            "Mỗi nhân viên chỉ có một bản ghi grid cho mỗi tháng.",
        ),
    ]
    
    @api.depends("employee_id", "month", "year")
    def _compute_name(self):
        for rec in self:
            if rec.employee_id and rec.month and rec.year:
                rec.name = f"{rec.employee_id.name} - {rec.month}/{rec.year}"
            else:
                rec.name = "Grid chấm công"
    
    @api.depends(
        "day_01", "day_02", "day_03", "day_04", "day_05", "day_06", "day_07",
        "day_08", "day_09", "day_10", "day_11", "day_12", "day_13", "day_14",
        "day_15", "day_16", "day_17", "day_18", "day_19", "day_20", "day_21",
        "day_22", "day_23", "day_24", "day_25", "day_26", "day_27", "day_28",
        "day_29", "day_30", "day_31",
        "month", "year"
    )
    def _compute_totals(self):
        """Tính tổng các loại ngày công chi tiết
        
        Quy tắc:
        - Thứ 7 (code W/X): 0.5 ngày công
        - Chủ nhật (code W/X): Không tính
        - P/P2: Phép (hưởng lương)
        - KO/KO2: Không lương
        - TS/TS2: Thai sản
        - L/L2: Lễ
        - H/H2: Hiếu
        - HY/HY2: Hỷ
        """
        code_to_value = {
            "P": 1.0, "P2": 0.5, "P/2": 0.5,
            "KO": 1.0, "KO2": 0.5, "KO/2": 0.5,
            "TS": 1.0, "TS2": 0.5, "TS/2": 0.5,
            "L": 1.0, "L2": 0.5, "L/2": 0.5,
            "H": 1.0, "H2": 0.5, "H/2": 0.5,
            "HY": 1.0, "HY2": 0.5, "HY/2": 0.5,
            "OFF": 0.0,
        }
        
        for rec in self:
            # Reset tất cả
            worked_days = 0.0      # Ngày công thực tế (W, X)
            paid_leave = 0.0       # Ngày nghỉ phép (P, P/2)
            unpaid_leave = 0.0     # Ngày nghỉ không lương (KO, KO/2)
            maternity = 0.0        # Thai sản (TS, TS/2)
            holiday = 0.0          # Lễ (L, L/2)
            bereavement = 0.0      # Hiếu (H, H/2)
            wedding = 0.0          # Hỷ (HY, HY/2)
            overtime_hours = 0.0   # Giờ làm thêm
            
            if not rec.month or not rec.year:
                rec.worked_days = 0.0
                rec.paid_leave_days = 0.0
                rec.unpaid_leave_days = 0.0
                rec.maternity_days = 0.0
                rec.holiday_days = 0.0
                rec.bereavement_days = 0.0
                rec.wedding_days = 0.0
                rec.overtime_hours = 0.0
                rec.total_paid_days = 0.0
                continue
            
            month_int = int(rec.month)
            last_day = calendar.monthrange(rec.year, month_int)[1]
            
            # Duyệt qua tất cả các ngày có trong tháng
            for day_num in range(1, last_day + 1):
                field_name = f"day_{day_num:02d}"
                value = getattr(rec, field_name, None)
                
                # Nếu không có value hoặc rỗng, bỏ qua (không tính gì cả)
                if not value or not value.strip():
                    continue
                
                # Parse value: có thể là "W", "P", "KO/2", "W (8h)", etc.
                code = value.split()[0] if value else ""
                code = code.strip().upper()
                
                # Nếu là OFF (nghỉ), bỏ qua không tính
                if code == "OFF":
                    continue
                
                # Kiểm tra xem có phải là code chuẩn không
                standard_codes = ["W", "X", "X/2", "X/2", "P", "P2", "P/2", 
                                "KO", "KO2", "KO/2", "TS", "TS2", "TS/2",
                                "L", "L2", "L/2", "H", "H2", "H/2", 
                                "HY", "HY2", "HY/2"]
                
                # Nếu không phải code chuẩn -> coi như tên loại phép từ hr.leave
                if code not in standard_codes:
                    # Loại phép từ hr.leave - tính như nghỉ phép cả ngày
                    paid_leave += 1.0
                    continue
                if code == "OFF":
                    continue
                
                # Kiểm tra ngày trong tuần
                try:
                    current_date = date(rec.year, month_int, day_num)
                    is_saturday = current_date.weekday() == 5  # Thứ 7
                    is_sunday = current_date.weekday() == 6    # Chủ nhật
                except:
                    is_saturday = False
                    is_sunday = False
                
                # Tính ngày công theo loại code
                if code in ["W", "X"]:
                    # Ngày công thực tế (đi làm cả ngày)
                    if is_sunday:
                        # Chủ nhật không tính công
                        day_value = 0.0
                    elif is_saturday:
                        # Thứ 7 chỉ tính 0.5 công
                        day_value = 0.5
                    else:
                        # Các ngày thường tính đủ 1.0
                        day_value = 1.0
                    worked_days += day_value
                
                elif code in ["X/2", "X/2"]:
                    # Làm việc nửa ngày (4 tiếng)
                    worked_days += 0.5
                    
                elif code == "P":
                    # Nghỉ phép cả ngày - chỉ tính vào phép, không tính công
                    paid_leave += 1.0
                    
                elif code in ["P2", "P/2"]:
                    # Nghỉ phép nửa ngày - tính cả công và phép
                    worked_days += 0.5  # Nửa ngày làm việc
                    paid_leave += 0.5    # Nửa ngày nghỉ phép
                    
                elif code == "KO":
                    # Nghỉ không lương cả ngày
                    unpaid_leave += 1.0
                    
                elif code in ["KO2", "KO/2"]:
                    # Nghỉ không lương nửa ngày - vẫn tính nửa công
                    worked_days += 0.5
                    unpaid_leave += 0.5
                    
                elif code == "TS":
                    # Nghỉ thai sản cả ngày
                    maternity += 1.0
                    
                elif code in ["TS2", "TS/2"]:
                    # Nghỉ thai sản nửa ngày
                    worked_days += 0.5
                    maternity += 0.5
                    
                elif code == "L":
                    # Nghỉ lễ cả ngày
                    holiday += 1.0
                    
                elif code in ["L2", "L/2"]:
                    # Nghỉ lễ nửa ngày
                    worked_days += 0.5
                    holiday += 0.5
                    
                elif code == "H":
                    # Nghỉ hiếu cả ngày
                    bereavement += 1.0
                    
                elif code in ["H2", "H/2"]:
                    # Nghỉ hiếu nửa ngày
                    worked_days += 0.5
                    bereavement += 0.5
                    
                elif code == "HY":
                    # Nghỉ hỷ cả ngày
                    wedding += 1.0
                    
                elif code in ["HY2", "HY/2"]:
                    # Nghỉ hỷ nửa ngày
                    worked_days += 0.5
                    wedding += 0.5
            
            # Tổng ngày công tính lương = công + các loại nghỉ hưởng lương
            # (không bao gồm không lương/OFF)
            total_paid = worked_days + paid_leave + maternity + holiday + bereavement + wedding
            
            # REMOVED: Tính OT từ hr.daily.attendance
            # Giờ OT được tính trực tiếp khi load từ hr.attendance
            overtime_hours = 0.0  # Sẽ được cập nhật từ monthly line
            
            rec.worked_days = worked_days
            rec.paid_leave_days = paid_leave
            rec.unpaid_leave_days = unpaid_leave
            rec.maternity_days = maternity
            rec.holiday_days = holiday
            rec.bereavement_days = bereavement
            rec.wedding_days = wedding
            rec.overtime_hours = overtime_hours
            rec.total_paid_days = total_paid
    
    def _tz(self):
        """Timezone dùng để tính theo ngày/giờ local (ưu tiên tz user)"""
        return pytz.timezone(self.env.user.tz or "Asia/Ho_Chi_Minh")


    def _utc_range_for_local_day(self, day_date):
        """
        Trả về (utc_start_naive, utc_end_naive) cho 1 ngày theo LOCAL timezone:
        [00:00 local, 00:00 local ngày hôm sau) nhưng convert sang UTC-naive để query DB.
        """
        tz = self._tz()
        local_start = tz.localize(datetime(day_date.year, day_date.month, day_date.day, 0, 0, 0))
        local_end = local_start + timedelta(days=1)
        utc_start = local_start.astimezone(pytz.UTC).replace(tzinfo=None)
        utc_end = local_end.astimezone(pytz.UTC).replace(tzinfo=None)
        return utc_start, utc_end

    def action_sync_from_daily(self):
        """REMOVED: Không còn sử dụng hr.daily.attendance"""
        return True
    
    def action_load_from_hr_attendance(self):
        """Load dữ liệu từ bảng hr.attendance và đánh dấu X cho ngày làm đủ 8 tiếng"""
        self.ensure_one()

        if not self.month or not self.year:
            raise UserError(_("Vui lòng chọn tháng và năm"))

        month_int = int(self.month)
        last_day = calendar.monthrange(self.year, month_int)[1]
        date_from = date(self.year, month_int, 1)
        date_to = date(self.year, month_int, last_day)

        Attendance = self.env["hr.attendance"]

        # ✅ Search attendance theo range UTC của local month (tránh lệch ngày)
        tz = self._tz()
        local_start = tz.localize(datetime(date_from.year, date_from.month, date_from.day, 0, 0, 0))
        local_end = tz.localize(datetime((date_to + timedelta(days=1)).year,
                                        (date_to + timedelta(days=1)).month,
                                        (date_to + timedelta(days=1)).day,
                                        0, 0, 0))
        utc_start = local_start.astimezone(pytz.UTC).replace(tzinfo=None)
        utc_end = local_end.astimezone(pytz.UTC).replace(tzinfo=None)

        attendance_records = Attendance.search([
            ("employee_id", "=", self.employee_id.id),
            ("check_in", ">=", utc_start),
            ("check_in", "<", utc_end),
        ])

        # Group theo NGÀY LOCAL và cộng worked_hours
        daily_hours = {}
        for att in attendance_records:
            if not att.check_in:
                continue

            # ✅ Convert check_in (UTC naive) -> local datetime để lấy đúng ngày VN
            check_in_utc = att.check_in.replace(tzinfo=pytz.UTC)
            check_in_local = check_in_utc.astimezone(tz)
            check_in_date = check_in_local.date()

            if check_in_date < date_from or check_in_date > date_to:
                continue

            day_num = check_in_date.day
            worked_hrs = att.worked_hours or 0.0
            daily_hours[day_num] = daily_hours.get(day_num, 0.0) + worked_hrs

        # Reset tất cả các ngày về trống
        for d in range(1, 32):
            field_name = f"day_{d:02d}"
            setattr(self, field_name, "")

        # Cập nhật giá trị cho từng ngày
        for day_num, total_hours in daily_hours.items():
            field_name = f"day_{day_num:02d}"

            current_date = date(self.year, month_int, day_num)
            is_saturday = current_date.weekday() == 5
            is_sunday = current_date.weekday() == 6

            if total_hours >= 9.0:
                display_value = "X"
            elif total_hours >= 4.0:
                display_value = "X/2"
            elif total_hours > 0:
                display_value = "X/2"
            else:
                if is_sunday or is_saturday:
                    display_value = ""
                else:
                    display_value = "OFF"

            setattr(self, field_name, display_value)

        # Load leaves -> hiển thị code nghỉ
        self._load_leaves_to_grid(date_from, date_to)

        # Recompute totals
        self._compute_totals()

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Thành công"),
                "message": _("Đã load dữ liệu từ bảng chấm công"),
                "type": "success",
                "sticky": False,
            }
        }
    
    def _load_leaves_to_grid(self, date_from, date_to):
        """Load dữ liệu từ hr.leave và hiển thị CODE loại phép lên grid"""
        self.ensure_one()

        if not self.employee_id:
            return

        HrLeave = self.env['hr.leave']
        leaves = HrLeave.search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'validate'),
            ('request_date_from', '<=', date_to),
            ('request_date_to', '>=', date_from),
        ])

        HrAttendance = self.env['hr.attendance']
        dates_to_clear = []

        for leave in leaves:
            leave_type_code = (
                leave.holiday_status_id.code
                if leave.holiday_status_id and leave.holiday_status_id.code
                else "P"
            )

            is_half_day = leave.number_of_days == 0.5
            if is_half_day:
                leave_type_code = f"{leave_type_code}/2"

            current_date = max(leave.request_date_from, date_from)
            end_date = min(leave.request_date_to, date_to)

            while current_date <= end_date:
                day_num = current_date.day
                field_name = f"day_{day_num:02d}"

                current_value = getattr(self, field_name, "")

                # luôn set code nghỉ
                setattr(self, field_name, leave_type_code)

                # nếu đang có công -> đánh dấu để xoá attendance ngày đó
                if current_value and current_value.strip().upper() in ['X', 'X/2', 'W']:
                    dates_to_clear.append(current_date)

                current_date += timedelta(days=1)

        # ✅ Xóa attendance đúng theo NGÀY LOCAL (tránh lệch giờ)
        for d in sorted(set(dates_to_clear)):
            utc_start, utc_end = self._utc_range_for_local_day(d)
            attendance_to_delete = HrAttendance.search([
                ('employee_id', '=', self.employee_id.id),
                ('check_in', '>=', utc_start),
                ('check_in', '<', utc_end),
            ])
            if attendance_to_delete:
                _logger.info(f"🗑️ Xóa hr.attendance: {self.employee_id.name} - {d} ({len(attendance_to_delete)} record)")
                attendance_to_delete.unlink()

    @api.model
    def refresh_leaves_for_month(self, month, year, department_id=False):
        """API method để refresh tất cả leaves cho tháng
        
        Args:
            month: Tháng (string hoặc int)
            year: Năm (int)
            department_id: ID phòng ban (optional)
            
        Returns:
            dict: Thông tin kết quả
        """
        month_int = int(month)
        last_day = calendar.monthrange(year, month_int)[1]
        date_from = date(year, month_int, 1)
        date_to = date(year, month_int, last_day)
        
        # Tìm tất cả grid records của tháng
        domain = [
            ('month', '=', str(month)),
            ('year', '=', year),
        ]
        if department_id:
            domain.append(('department_id', '=', department_id))
        
        grids = self.search(domain)
        
        # Refresh leaves cho từng grid
        for grid in grids:
            grid._load_leaves_to_grid(date_from, date_to)
            grid._compute_totals()
        
        _logger.info(f"✅ Refreshed leaves for {len(grids)} grid records")
        
        return {
            'success': True,
            'count': len(grids),
        }
    
    @api.model
    def set_work_day(self, grid_id, day, code):
        """DEPRECATED: Method này không còn được sử dụng
        
        Thay vào đó:
        - Dùng update_cell_value() để cập nhật grid (không sync ngay)
        - Dùng action_approve() từ monthly sheet để sync toàn bộ vào hr.attendance
        """
        raise UserError(_(
            "Chức năng này đã được thay đổi.\n\n"
            "Vui lòng:\n"
            "1. Chỉnh sửa trực tiếp trên grid\n"
            "2. Bấm nút 'Duyệt' để đẩy dữ liệu vào hr.attendance"
        ))
        field_name = f"day_{day:02d}"
        setattr(grid, field_name, code)
        grid._compute_totals()
        
        return {
            'success': True,
            'message': f'Đã cập nhật ngày {day} thành {code}',
        }
    
    def update_cell_value(self, day, value, sync_now=False):
        """Cập nhật giá trị của một ô trong grid
        
        Args:
            day (int): Ngày trong tháng (1-31)
            value (str): Giá trị mới (VD: "X", "X/2", "P", "KO", "OFF", etc.)
            sync_now (bool): Nếu True, sync ngay xuống hr.attendance (mặc định False)
        
        Returns:
            dict: Thông tin cập nhật bao gồm totals mới
        
        Note:
            - Mặc định CHỈ cập nhật grid, KHÔNG sync xuống hr.attendance
            - Sync sẽ được thực hiện hàng loạt khi user bấm nút "Lưu"
        """
        self.ensure_one()
        
        if not 1 <= day <= 31:
            return {"error": "Ngày không hợp lệ"}
        
        if not self.month or not self.year:
            return {"error": "Thiếu thông tin tháng/năm"}
        
        field_name = f"day_{day:02d}"
        
        # Cập nhật giá trị trong grid
        setattr(self, field_name, value)
        
        # Trigger recompute totals
        self._compute_totals()
        
        # Nếu sync_now=True thì mới sync xuống hr.attendance ngay
        if sync_now:
            month_int = int(self.month)
            target_date = date(self.year, month_int, day)
            expected_hours = self._get_expected_hours_from_code(value)
            self._sync_to_hr_attendance(target_date, expected_hours, value)
        
        # Trả về thông tin mới
        return {
            "success": True,
            "totals": {
                "worked_days": self.worked_days,
                "paid_leave_days": self.paid_leave_days,
                "unpaid_leave_days": self.unpaid_leave_days,
                "maternity_days": self.maternity_days,
                "holiday_days": self.holiday_days,
                "bereavement_days": self.bereavement_days,
                "wedding_days": self.wedding_days,
                "overtime_hours": self.overtime_hours,
                "total_paid_days": self.total_paid_days,
            }
        }
    
    def _get_expected_hours_from_code(self, value):
        """Chuyển đổi code (X, P, KO...) hoặc tên loại phép thành expected_hours
        
        Args:
            value (str): Code chấm công hoặc tên loại phép từ hr.leave
        
        Returns:
            float: Số giờ expected (8h, 4h, 0h...)
        """
        if not value or not value.strip():
            return 0.0
        
        # Parse code: tách phần đầu tiên, bỏ phần comment/giờ nếu có
        # VD: "X", "X/2", "P (8h)" -> lấy "X", "X/2", "P"
        code = value.strip().split()[0].upper() if value.strip() else ""
        
        # Map code -> expected_hours
        code_to_hours = {
            "X": 8.0, "W": 8.0,
            "X/2": 4.0, "X/2": 4.0,
            "P": 8.0, "P2": 4.0, "P/2": 4.0,
            "KO": 0.0, "KO2": 0.0, "KO/2": 0.0,
            "TS": 8.0, "TS2": 4.0, "TS/2": 4.0,
            "L": 8.0, "L2": 4.0, "L/2": 4.0,
            "H": 8.0, "H2": 4.0, "H/2": 4.0,
            "HY": 8.0, "HY2": 4.0, "HY/2": 4.0,
            "OFF": 0.0, "": 0.0,
        }
        
        # Nếu tìm thấy trong map thì trả về
        if code in code_to_hours:
            result = code_to_hours[code]
            # Debug log
            if code in ["X/2", "X/2", "P/2", "P2"]:
                _logger.info(f"🔍 Parse code: '{value}' -> code='{code}' -> {result}h")
            return result
        
        # Nếu không phải code chuẩn -> coi như tên loại phép từ hr.leave
        # Loại phép mặc định = 8h (1 ngày)
        return 8.0
    
    def _sync_all_days_to_attendance(self):
        """
        Đồng bộ TẤT CẢ các ngày từ grid xuống hr.attendance (gọi khi bấm Lưu)
        
        Returns:
            dict: Statistics về số record created/updated/deleted
        """
        self.ensure_one()
        
        if not self.month or not self.year:
            return {'created': 0, 'updated': 0, 'deleted': 0}
        
        month_int = int(self.month)
        last_day = calendar.monthrange(self.year, month_int)[1]
        
        stats = {'created': 0, 'updated': 0, 'deleted': 0}
        
        _logger.info(f"🔄 Sync ALL days → hr.attendance: Employee={self.employee_id.name}, {self.month}/{self.year}")
        
        # Duyệt qua tất cả các ngày trong tháng
        for day in range(1, last_day + 1):
            field_name = f"day_{day:02d}"
            value = getattr(self, field_name, None) or ""
            
            target_date = date(self.year, month_int, day)
            expected_hours = self._get_expected_hours_from_code(value)
            
            # Sync từng ngày và cập nhật stats
            day_stats = self._sync_to_hr_attendance(target_date, expected_hours, value)
            stats['created'] += day_stats.get('created', 0)
            stats['updated'] += day_stats.get('updated', 0)
            stats['deleted'] += day_stats.get('deleted', 0)
        
        _logger.info(f"✅ Sync completed: Created={stats['created']}, Updated={stats['updated']}, Deleted={stats['deleted']}")
        return stats
    
    def _sync_to_hr_attendance(self, target_date, expected_hours, code):
        """
        Đồng bộ từ Grid -> hr.attendance DATABASE

        CHỈ tạo attendance cho code CÔNG (X, X/2, W)
        KHÔNG tạo attendance cho code NGHỈ (từ hr.leave.type)
        """
        Attendance = self.env["hr.attendance"]
        stats = {'created': 0, 'updated': 0, 'deleted': 0}

        # ✅ Ô TRỐNG → SKIP
        if not code or not code.strip():
            _logger.info(f"⏭️ SKIP ngày {target_date}: Ô trống, không cập nhật database")
            return stats

        code_upper = code.strip().split()[0].upper()
        base_code = code_upper.replace('/2', '').strip()

        WORK_CODES = ['X', 'X/2', 'W']
        is_work_code = base_code in WORK_CODES

        # ✅ Range UTC đúng theo NGÀY LOCAL VN
        utc_start, utc_end = self._utc_range_for_local_day(target_date)

        # Nếu KHÔNG phải code công → XÓA attendance ngày đó
        if not is_work_code:
            attendance_records = Attendance.search([
                ("employee_id", "=", self.employee_id.id),
                ("check_in", ">=", utc_start),
                ("check_in", "<", utc_end),
            ])
            if attendance_records:
                count = len(attendance_records)
                _logger.info(f"🗑️ XÓA {count} attendance record(s) cho {target_date} (Code={code} là ngày nghỉ)")
                attendance_records.unlink()
                stats['deleted'] = count
            return stats

        # Tìm attendance trong ngày local
        attendance_records = Attendance.search([
            ("employee_id", "=", self.employee_id.id),
            ("check_in", ">=", utc_start),
            ("check_in", "<", utc_end),
        ])

        # OFF thì xóa và return
        if code_upper == "OFF":
            if attendance_records:
                count = len(attendance_records)
                _logger.info(f"🗑️ XÓA {count} attendance record(s) cho {target_date} (Code=OFF)")
                attendance_records.unlink()
                stats['deleted'] = count
            return stats

        # ===== ✅ TIMEZONE SAFE: tạo giờ theo local VN rồi convert UTC =====
        tz = self._tz()

        # Giờ vào local: 08:00
        local_check_in = tz.localize(datetime(
            target_date.year, target_date.month, target_date.day,
            8, 0, 0
        ))

        if expected_hours >= 8.0:
            # 08:00 -> 17:00
            local_check_out = local_check_in.replace(hour=17, minute=0, second=0)
            worked_hours = 8.0
        elif expected_hours >= 4.0:
            # 08:00 -> 12:00
            local_check_out = local_check_in.replace(hour=12, minute=0, second=0)
            worked_hours = 4.0
        else:
            local_check_out = local_check_in + timedelta(hours=expected_hours)
            worked_hours = expected_hours

        # Convert local -> UTC naive để lưu DB
        check_in_time = local_check_in.astimezone(pytz.UTC).replace(tzinfo=None)
        check_out_time = local_check_out.astimezone(pytz.UTC).replace(tzinfo=None)
        # ================================================================

        _logger.info(
            f"📊 Sync {target_date}: code={code}, expected={expected_hours}h, "
            f"local_in={local_check_in.strftime('%H:%M')}, local_out={local_check_out.strftime('%H:%M')}"
        )

        if attendance_records:
            main_record = attendance_records[0]
            other_records = attendance_records[1:]

            if other_records:
                count = len(other_records)
                _logger.info(f"🗑️ Xóa {count} attendance record(s) trùng lặp")
                other_records.unlink()
                stats['deleted'] += count

            main_record.write({
                "check_in": check_in_time,
                "check_out": check_out_time,
                "expected_hours": expected_hours,
                "worked_hours": worked_hours,
            })
            stats['updated'] = 1
        else:
            Attendance.create({
                "employee_id": self.employee_id.id,
                "check_in": check_in_time,
                "check_out": check_out_time,
                "expected_hours": expected_hours,
                "worked_hours": worked_hours,
            })
            stats['created'] = 1

        return stats

    
    def _sync_totals_to_monthly_line(self):
        """Đồng bộ tổng kết từ grid vào monthly attendance line"""
        self.ensure_one()
        
        if not self.monthly_sheet_id:
            return
        
        # Tìm line tương ứng
        Line = self.env["hr.monthly.attendance.line"]
        line = Line.search([
            ("sheet_id", "=", self.monthly_sheet_id.id),
            ("employee_id", "=", self.employee_id.id),
        ], limit=1)
        
        vals = {
            "worked_days": self.worked_days,
            "paid_leave_days": self.paid_leave_days,
            "unpaid_leave_days": self.unpaid_leave_days,
            "overtime_hours": self.overtime_hours,
        }

        if not line:
            vals.update({
                "sheet_id": self.monthly_sheet_id.id,
                "employee_id": self.employee_id.id,
            })
            line = Line.create(vals)
        else:
            line.write(vals)
    
    def action_open_monthly_sheet(self):
        """Mở bảng chấm công tháng chính"""
        self.ensure_one()
        
        if self.monthly_sheet_id:
            return {
                "type": "ir.actions.act_window",
                "name": "Bảng chấm công tháng",
                "res_model": "hr.monthly.attendance",
                "res_id": self.monthly_sheet_id.id,
                "view_mode": "form",
                "target": "current",
            }
        else:
            # Tìm hoặc tạo monthly sheet
            Sheet = self.env["hr.monthly.attendance"]
            sheet = Sheet.search([
                ("month", "=", self.month),
                ("year", "=", self.year),
                ("company_id", "=", self.company_id.id),
            ], limit=1)
            
            if sheet:
                return {
                    "type": "ir.actions.act_window",
                    "name": "Bảng chấm công tháng",
                    "res_model": "hr.monthly.attendance",
                    "res_id": sheet.id,
                    "view_mode": "form",
                    "target": "current",
                }
            else:
                return {
                    "type": "ir.actions.client",
                    "tag": "display_notification",
                    "params": {
                        "title": "Thông báo",
                        "message": "Chưa có bảng chấm công tháng cho kỳ này",
                        "type": "warning",
                    },
                }
    
    @api.model
    def sync_all_from_monthly_sheet(self, sheet_id):
        """
        REMOVED: Grid được tạo trực tiếp từ action_load_from_hr_attendance
        Function này không còn cần thiết
        """
        return True
    
    def action_open_daily_records(self):
        """REMOVED: Không còn hr.daily.attendance"""
        raise UserError(_("Chức năng này đã được gỡ bỏ. Vui lòng sử dụng Grid View để xem và chỉnh sửa chấm công."))
    
    @api.model
    def save_imported_data(self, imported_data, old_grid_ids, old_attendance_ids, month, year):
        """Lưu data từ import Excel vào database
        
        Args:
            imported_data: List các grid record data từ wizard
            old_grid_ids: List IDs của grid cũ cần xóa
            old_attendance_ids: List IDs của attendance cũ cần xóa
            month: Tháng
            year: Năm
        
        Returns:
            dict: {"success": True/False, "message": "..."}
        """
        try:
            # Kiểm tra trạng thái phiếu chấm công
            Sheet = self.env["hr.monthly.attendance"]
            sheet = Sheet.search([
                ("month", "=", str(month)),
                ("year", "=", year),
            ], limit=1)
            
            if sheet and sheet.state == "approved":
                return {"success": False, "message": "❌ Bảng công đã được duyệt. Không thể import!"}

            Grid = self.env["hr.monthly.attendance.grid"].sudo()
            
            _logger.info(f"🔄 Bắt đầu lưu imported data: {len(imported_data)} records")
            
            # BƯỚC 1: CHỈ xóa GRID cũ - KHÔNG xóa hr.attendance/hr.leave
            # (hr.attendance/hr.leave chỉ được xóa khi bấm "Duyệt")
            if old_grid_ids:
                old_grids = Grid.browse(old_grid_ids)
                if old_grids.exists():
                    old_grids.unlink()
                    _logger.info(f"✓ Đã xóa {len(old_grid_ids)} grid records cũ")
            
            # KHÔNG xóa hr.attendance ở đây!
            # Chỉ xóa khi bấm "Duyệt" trong action_approve()
            
            # BƯỚC 2: CHỈ TẠO GRID RECORDS - KHÔNG TẠO HR.ATTENDANCE/HR.LEAVE
            created_grids = 0
            
            for data in imported_data:
                # Chuẩn bị vals cho grid
                employee_id = data.get("employee_id")
                if isinstance(employee_id, list):
                    employee_id = employee_id[0]
                
                # SỬ DỤNG sheet.id (sheet đã được tìm hoặc tạo mới ở trên)
                grid_vals = {
                    "employee_id": employee_id,
                    "month": str(month),
                    "year": year,
                    "monthly_sheet_id": sheet.id,  # Sử dụng sheet.id thực tế
                }
                
                # Thêm các ngày vào grid - CHỈ LƯU KÝ HIỆU (X, P, KO...)
                for day in range(1, 32):
                    field = f"day_{day:02d}"
                    if field in data:
                        grid_vals[field] = data[field]
                
                # Tạo grid record - CHỈ LƯU GRID
                Grid.create(grid_vals)
                created_grids += 1
            
            # COMMIT
            self.env.cr.commit()
            
            _logger.info(f"✅ HOÀN TẤT IMPORT: {created_grids} grid records")
            
            return {
                "success": True,
                "message": f" Đã import {created_grids} nhân viên vào bảng chấm công thành công.\n\n",
                "stats": {
                    "created_grids": created_grids,
                }
            }
        
        except Exception as e:
            _logger.error(f"❌ Lỗi khi lưu imported data: {str(e)}", exc_info=True)
            self.env.cr.rollback()
            return {"success": False, "message": f"❌ Lỗi: {str(e)}"}
    
    @api.model
    def save_grid_changes(self, records_data, month, year, department_id=False):
        """
        CHỈ LƯU thay đổi vào grid - KHÔNG sync xuống hr.attendance
        
        Args:
            records_data: List các record data với thông tin đã thay đổi
            month: Tháng
            year: Năm
            department_id: ID phòng ban (optional)
        
        Returns:
            dict: {"success": True/False, "message": "..."}
        
        Flow:
            1. Kiểm tra trạng thái phiếu (không cho lưu nếu đã duyệt)
            2. Cập nhật tất cả cell trong grid
            3. KHÔNG sync xuống hr.attendance (chỉ sync khi duyệt)
            4. COMMIT database
        """
        try:
            if not records_data:
                return {"success": True, "message": "✓ Không có thay đổi để lưu."}

            # Kiểm tra trạng thái phiếu chấm công
            Sheet = self.env["hr.monthly.attendance"]
            sheet = Sheet.search([
                ("month", "=", str(month)),
                ("year", "=", year),
            ], limit=1)
            
            if sheet and sheet.state == "approved":
                return {"success": False, "message": "❌ Bảng công đã được duyệt. Không thể chỉnh sửa!"}

            updated_grids = []  # Danh sách grid records đã được update
            total_changes = 0

            _logger.info(f"🔄 Bắt đầu lưu grid changes: {len(records_data)} records")

            # BƯỚC 1: Cập nhật tất cả cell vào grid (chưa sync xuống attendance)
            for record_data in records_data:
                record_id = record_data.get("id")
                if not record_id or record_id <= 0:
                    continue

                grid = self.browse(record_id)
                if not grid.exists() or not grid.month or not grid.year:
                    continue

                month_int = int(grid.month)
                last_day = calendar.monthrange(grid.year, month_int)[1]
                has_changes = False

                # Cập nhật từng cell
                for day in range(1, last_day + 1):
                    field_name = f"day_{day:02d}"
                    if field_name not in record_data:
                        continue

                    new_value = record_data.get(field_name) or ""
                    old_value = getattr(grid, field_name) or ""
                    
                    if (old_value or "") != (new_value or ""):
                        # Cập nhật cell KHÔNG sync ngay (sync_now=False)
                        grid.update_cell_value(day, new_value, sync_now=False)
                        has_changes = True
                        total_changes += 1

                if has_changes:
                    updated_grids.append(grid)

            # CHỈ lưu vào grid, KHÔNG sync xuống hr.attendance
            # (Sync chỉ thực hiện khi bấm nút "Duyệt")
            if updated_grids:
                _logger.info(f"💾 Đã lưu {len(updated_grids)} grid records vào database")
                
                # COMMIT database để đảm bảo data được lưu
                self.env.cr.commit()
                
                _logger.info(f"✅ HOÀN TẤT: Lưu {total_changes} thay đổi vào Grid")

            message = f"✓ Đã lưu {total_changes} thay đổi vào Grid (chưa đẩy xuống hr.attendance)"
            
            return {
                "success": True, 
                "message": message,
                "stats": {
                    "total_changes": total_changes,
                }
            }
        
        except Exception as e:
            _logger.error(f"❌ Lỗi khi lưu grid changes: {str(e)}", exc_info=True)
            # Rollback nếu có lỗi
            self.env.cr.rollback()
            return {"success": False, "message": f"❌ Lỗi: {str(e)}"}
