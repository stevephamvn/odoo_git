from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.modules.module import get_module_resource

from datetime import date, datetime, time, timedelta
import calendar
import io
import base64
import logging

_logger = logging.getLogger(__name__)

try:
    import openpyxl
    from openpyxl.styles import Alignment, PatternFill
except Exception:
    openpyxl = None


# map code -> value (đồng bộ với hr.daily.attendance)
CODE_TO_VALUE = {"X": 1.0, "X/2": 0.5, "W": 1.0, "P": 1.0, "P2": 0.5, "KO": 0.0, "KO2": 0.5, "OFF": 0.0}


class HrMonthlyAttendance(models.Model):
    _name = "hr.monthly.attendance"
    _description = "Monthly Attendance Sheet"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Tên bảng", compute="_compute_name", store=True)

    month = fields.Selection(
        [(str(i), f"Tháng {i}") for i in range(1, 13)],
        string="Tháng",
        required=True,
        tracking=True,
    )
    year = fields.Integer(
        string="Năm",
        required=True,
        default=lambda self: fields.Date.today().year,
        tracking=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        default=lambda self: self.env.company,
        required=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Phòng ban",
        default=lambda self: self.env.user.employee_id.department_id if self.env.user.employee_id else False,
        help="Nếu để trống sẽ tính cho tất cả nhân viên của công ty.",
    )

    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("approved", "Đã duyệt"),
        ],
        string="Trạng thái",
        default="draft",
        tracking=True,
        help="Nháp: có thể chỉnh sửa. Đã duyệt: không thể chỉnh sửa, dữ liệu đã đẩy vào hr.attendance.",
    )


    line_ids = fields.One2many("hr.monthly.attendance.line", "sheet_id", string="Chi tiết chấm công")

    date_from = fields.Date(string="Từ ngày", compute="_compute_date_range", store=True)
    date_to = fields.Date(string="Đến ngày", compute="_compute_date_range", store=True)

    note = fields.Text(string="Ghi chú")

    # file export
    export_file = fields.Binary(string="Export file", readonly=True)
    export_filename = fields.Char(string="Tên file export", readonly=True)

    # ------------------------------------------------------------
    # CONSTRAINTS
    # ------------------------------------------------------------
    _sql_constraints = [
        (
            'unique_month_year_company_department',
            'UNIQUE(month, year, company_id, COALESCE(department_id, 0))',
            'Đã tồn tại bảng công cho tháng/năm/công ty/phòng ban này! Mỗi tháng chỉ được tạo 1 bảng công cho mỗi phòng ban.'
        ),
    ]

    # ------------------------------------------------------------
    # COMPUTE
    # ------------------------------------------------------------
    @api.depends("month", "year")
    def _compute_name(self):
        for rec in self:
            if rec.month and rec.year:
                rec.name = f"Bảng công tháng {rec.month}/{rec.year}"
            else:
                rec.name = "Bảng công"

    @api.depends("month", "year")
    def _compute_date_range(self):
        for rec in self:
            if rec.month and rec.year:
                m = int(rec.month)
                last_day = calendar.monthrange(rec.year, m)[1]
                rec.date_from = date(rec.year, m, 1)
                rec.date_to = date(rec.year, m, last_day)
            else:
                rec.date_from = False
                rec.date_to = False
    
    # ------------------------------------------------------------
    # CONSTRAINTS & VALIDATIONS
    # ------------------------------------------------------------
    @api.constrains('month', 'year', 'company_id', 'department_id')
    def _check_unique_monthly_sheet(self):
        """Kiểm tra không được tạo 2 bảng công cho cùng tháng/năm/công ty/phòng ban"""
        for rec in self:
            if not rec.month or not rec.year or not rec.company_id:
                continue
            
            # Tìm bảng công trùng
            domain = [
                ('month', '=', rec.month),
                ('year', '=', rec.year),
                ('company_id', '=', rec.company_id.id),
                ('id', '!=', rec.id),  # Loại trừ chính nó
            ]
            
            # Xử lý department_id (có thể NULL)
            if rec.department_id:
                domain.append(('department_id', '=', rec.department_id.id))
            else:
                domain.append(('department_id', '=', False))
            
            existing = self.search(domain, limit=1)
            
            if existing:
                dept_name = rec.department_id.name if rec.department_id else "TẤT CẢ PHÒNG BAN"
                raise UserError(_(
                    "❌ ĐÃ TỒN TẠI BẢNG CÔNG!\n\n"
                    "Tháng: %s/%s\n"
                    "Công ty: %s\n"
                    "Phòng ban: %s\n\n"
                    "Mỗi tháng chỉ được tạo 1 bảng công cho mỗi phòng ban.\n"
                    "Vui lòng mở bảng công hiện có hoặc chọn phòng ban khác."
                ) % (rec.month, rec.year, rec.company_id.name, dept_name))

    # ------------------------------------------------------------
    # ACTION: Load & Compute from hr.attendance (TRỰC TIẾP)
    # ------------------------------------------------------------
    def action_compute_from_attendance(self):
        """
        LOAD DATA VÀ TÍNH TOÁN TRỰC TIẾP TỪ hr.attendance:
        - Lấy dữ liệu từ hr.attendance (module chuẩn Odoo)
        - Group theo employee & date
        - Tính worked_days, paid_leave_days, unpaid_leave_days, OT
        - Lưu trực tiếp vào hr.monthly.attendance.line
        """
        return self.action_load_from_hr_attendance()

    def action_load_from_hr_attendance(self):
        """
        FLOW: hr.attendance → hr.monthly.attendance.grid (TRỰC TIẾP)
        
        Load trực tiếp từ hr.attendance vào grid, không qua hr.daily.attendance
        """
        self.ensure_one()
        
        # Kiểm tra trạng thái
        if self.state == "approved":
            raise UserError(_("Không thể khởi tạo dữ liệu khi bảng công đã được duyệt!"))
        
        if not self.date_from or not self.date_to:
            raise UserError(_("Vui lòng chọn tháng và năm"))
        
        # Clear dữ liệu cũ
        if self.line_ids:
            self.line_ids.unlink()
        
        # Lấy tất cả nhân viên trong phòng ban (hoặc công ty)
        domain = []
        
        # Nếu có chọn phòng ban thì lọc theo phòng ban
        if self.department_id:
            domain.append(("department_id", "=", self.department_id.id))
        # Nếu không chọn phòng ban thì lấy tất cả nhân viên
        
        employees = self.env["hr.employee"].search(domain)
        
        if not employees:
            msg = _("Không tìm thấy nhân viên nào")
            if self.department_id:
                msg += _(" trong phòng ban: %s") % self.department_id.name
            else:
                msg += _(" trong hệ thống")
            raise UserError(msg)
        
        # Load trực tiếp từ hr.attendance vào grid
        self._load_from_attendance_to_grid(employees)
        
        return self.action_open_grid_view_with_notification(
            title=_("Load Data thành công"),
            message=_("Đã load từ hr.attendance vào Grid")
        )

    def _load_from_attendance_to_grid(self, employees):
        """
        Load trực tiếp từ hr.attendance vào hr.monthly.attendance.grid
        
        LOGIC:
        1. Tạo grid records cho TẤT CẢ nhân viên trong danh sách
        2. Nếu có dữ liệu từ hr.attendance thì đồng bộ vào
        3. Nếu không có thì để trống (ngày chấm công trắng)
        
        Args:
            employees: recordset hr.employee cần load
        """
        Grid = self.env["hr.monthly.attendance.grid"]
        Attendance = self.env["hr.attendance"]
        
        # Xóa grid cũ
        old_grids = Grid.search([("monthly_sheet_id", "=", self.id)])
        old_grids.unlink()
        
        # Lấy tất cả attendance records trong tháng
        attendance_records = Attendance.search([
            ("employee_id", "in", employees.ids),
            ("check_in", ">=", fields.Datetime.to_datetime(self.date_from)),
            ("check_in", "<=", fields.Datetime.to_datetime(self.date_to + timedelta(days=1))),
        ], order="check_in asc")
        
        # Group theo (employee_id, day) - CHỈ cho nhân viên CÓ attendance data
        attendance_data = {}  # {emp_id: {day: {worked_hours, date}}}
        
        for att in attendance_records:
            if not att.check_in:
                continue
            
            att_date = att.check_in.date()
            
            # Chỉ tính những ngày trong tháng
            if att_date < self.date_from or att_date > self.date_to:
                continue
            
            # SKIP CHỦ NHẬT - không insert vào DB
            if att_date.weekday() == 6:  # Sunday = 6
                continue
            
            emp_id = att.employee_id.id
            day = att_date.day
            
            if emp_id not in attendance_data:
                attendance_data[emp_id] = {}
            
            if day not in attendance_data[emp_id]:
                attendance_data[emp_id][day] = {
                    'worked_hours': 0.0,
                    'date': att_date,
                }
            
            # Cộng dồn worked_hours nếu có nhiều attendance lines trong 1 ngày
            attendance_data[emp_id][day]['worked_hours'] += (att.worked_hours or 0.0)
        
        # TẠO GRID CHO TẤT CẢ NHÂN VIÊN (dù có hay không có attendance data)
        for emp in employees:
            vals = {
                "monthly_sheet_id": self.id,
                "employee_id": emp.id,
                "month": self.month,
                "year": self.year,
            }
            
            # BƯỚC 1: Đánh dấu MẶC ĐỊNH cho TẤT CẢ ngày T2-T7 trong tháng
            current_date = self.date_from
            while current_date <= self.date_to:
                day = current_date.day
                weekday = current_date.weekday()  # 0=Monday, 6=Sunday
                
                field_name = f"day_{day:02d}"
                
                # Thứ 2-6: đánh dấu X (ngày công đầy đủ)
                if 0 <= weekday <= 4:
                    vals[field_name] = "X"
                # Thứ 7: đánh dấu X/2 (nửa ngày công)
                elif weekday == 5:
                    vals[field_name] = "X/2"
                # Chủ Nhật (weekday == 6): bỏ qua, không đánh dấu gì
                
                current_date += timedelta(days=1)
            
            # BƯỚC 2: Nếu nhân viên có dữ liệu thực tế từ hr.attendance thì OVERRIDE
            if emp.id in attendance_data:
                days_data = attendance_data[emp.id]
                
                # Override những ngày có dữ liệu thực tế
                for day, data in days_data.items():
                    work_date = data['date']
                    worked_hrs = data['worked_hours']
                    
                    # Xác định ngày trong tuần
                    is_saturday = work_date.weekday() == 5
                    
                    # Xác định code dựa trên worked_hours
                    # CHỦ NHẬT: đã bị skip ở trên, không có trong days_data
                    # THỨ 7: chỉ tính tối đa X/2 (4 tiếng)
                    if is_saturday:
                        code = "X/2" if worked_hrs >= 4 else "OFF"
                    else:
                        # Ngày thường (T2-T6)
                        if worked_hrs >= 9:
                            code = "X"
                        elif worked_hrs >= 4:
                            code = "X/2"
                        else:
                            code = "OFF"
                    
                    field_name = f"day_{day:02d}"
                    vals[field_name] = code
            
            Grid.create(vals)
        
        # Sau khi tạo grid, load thêm dữ liệu từ hr.leave
        self._load_leaves_to_all_grids()
    
    def _load_leaves_to_all_grids(self):
        """Load dữ liệu từ hr.leave vào tất cả grid records của sheet này"""
        self.ensure_one()
        
        Grid = self.env["hr.monthly.attendance.grid"]
        grids = Grid.search([("monthly_sheet_id", "=", self.id)])
        
        if not grids:
            return
        
        # Gọi refresh_leaves_for_month để load leaves cho tất cả grids
        Grid.refresh_leaves_for_month(
            month=self.month,
            year=self.year,
            department_id=self.department_id.id if self.department_id else False
        )
    
    def action_approve(self):
        """Duyệt bảng công - đẩy dữ liệu từ grid vào hr.attendance và tạo hr.leave"""
        for sheet in self:
            if sheet.state != "draft":
                raise UserError(_("Chỉ có thể duyệt phiếu ở trạng thái Nháp!"))
            
            # Lấy tất cả grid records của sheet này
            Grid = self.env["hr.monthly.attendance.grid"]
            grids = Grid.search([("monthly_sheet_id", "=", sheet.id)])
            
            if not grids:
                raise UserError(_("Không có dữ liệu chấm công để duyệt! Vui lòng khởi tạo dữ liệu trước."))
            
            # BƯỚC 0: VALIDATE TẤT CẢ KÝ TỰ TRÊN GRID
            sheet._validate_grid_codes(grids)
            
            # BƯỚC 1: XÓA DATA CŨ (nếu duyệt lại sau khi sửa)
            sheet._delete_old_attendance_and_leaves(grids)
            
            # BƯỚC 2: Tạo hr.leave từ grid data - TẠM THỜI TẮT
            # total_leaves_created = self._create_leaves_from_grid(grids)
            total_leaves_created = 0  # TEMPORARY: Không tạo hr.leave
            
            # BƯỚC 3: Đẩy dữ liệu từ grid vào hr.attendance
            total_created = 0
            total_updated = 0
            total_deleted = 0
            
            for grid in grids:
                stats = grid._sync_all_days_to_attendance()
                total_created += stats.get('created', 0)
                total_updated += stats.get('updated', 0)
                total_deleted += stats.get('deleted', 0)
            
            # Cập nhật trạng thái
            sheet.state = "approved"
            
            # Log thông tin
            sheet.message_post(
                body=_(
                    "Đã duyệt bảng công:\n"
                    "- Tạo đơn nghỉ: %s đơn\n"
                    "- Tạo mới attendance: %s bản ghi\n"
                    "- Cập nhật attendance: %s bản ghi\n"
                    "- Xóa attendance: %s bản ghi"
                ) % (total_leaves_created, total_created, total_updated, total_deleted)
            )
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': _('Đã duyệt bảng công và đẩy dữ liệu vào hr.attendance!'),
                'type': 'success',
                'sticky': False,
            }
        }
    
    def _validate_grid_codes(self, grids):
        """Kiểm tra tất cả ký tự trên grid có hợp lệ không
        
        Args:
            grids: recordset hr.monthly.attendance.grid
            
        Raises:
            UserError: Nếu có ký tự không hợp lệ
        """
        _logger.info(f"========== BẮT ĐẦU VALIDATE GRID CODES ==========")
        
        HrLeaveType = self.env['hr.leave.type']
        
        # Danh sách code CÔNG hợp lệ (không cần check trong hr.leave.type)
        VALID_WORK_CODES = ['X', 'X/2', 'X/2', 'W', 'C', 'OFF', '']
        
        # Load tất cả leave types và lấy danh sách CODE hợp lệ
        leave_types = HrLeaveType.search([])
        
        # Kiểm tra xem hr.leave.type có field code không
        if 'code' not in HrLeaveType._fields:
            raise UserError(_("Thiếu trường 'code' trên hr.leave.type. Vui lòng cài đặt module mở rộng."))
        
        # Lấy tất cả code từ hr.leave.type (bỏ qua những loại không có code)
        valid_leave_codes = set()
        for lt in leave_types:
            if lt.code:
                # Normalize: bỏ dấu tiếng Việt và chuyển uppercase
                normalized_code = self._normalize_vietnamese(lt.code.strip().upper())
                valid_leave_codes.add(normalized_code)
                # Cũng thêm bản gốc (có dấu)
                valid_leave_codes.add(lt.code.strip().upper())
        
        _logger.info(f"Các code CÔNG hợp lệ: {VALID_WORK_CODES}")
        _logger.info(f"Các code NGHỈ hợp lệ: {valid_leave_codes}")
        
        # Danh sách lỗi
        errors = []
        
        # Duyệt qua tất cả grid records
        for grid in grids:
            employee_name = grid.employee_name or "Unknown"
            
            # Kiểm tra từng ngày
            for day in range(1, 32):
                field = f"day_{day:02d}"
                code = getattr(grid, field, None)
                
                if not code or not code.strip():
                    continue  # Ô trống OK
                
                # Normalize code: bỏ khoảng trắng, chuyển uppercase
                code_upper = code.strip().upper()
                
                # Bỏ phần comment nếu có (VD: "P (8h)" -> "P")
                if '(' in code_upper:
                    code_upper = code_upper.split('(')[0].strip()
                
                # Kiểm tra xem code có hợp lệ không
                is_valid = False
                
                # 1. Check trong VALID_WORK_CODES
                if code_upper in VALID_WORK_CODES:
                    is_valid = True
                
                # 2. Check trong valid_leave_codes
                if code_upper in valid_leave_codes:
                    is_valid = True
                
                # 3. Check bản normalize (bỏ dấu)
                normalized_code = self._normalize_vietnamese(code_upper)
                if normalized_code in valid_leave_codes:
                    is_valid = True
                
                # Nếu không hợp lệ -> thêm vào danh sách lỗi
                if not is_valid:
                    errors.append({
                        'employee': employee_name,
                        'day': day,
                        'code': code.strip(),
                    })
        
        # Nếu có lỗi -> raise UserError
        if errors:
            # Group theo code để hiển thị đẹp hơn
            errors_by_code = {}
            for err in errors:
                code = err['code']
                if code not in errors_by_code:
                    errors_by_code[code] = []
                errors_by_code[code].append(f"{err['employee']} (ngày {err['day']})")
            
            # Tạo thông báo lỗi
            error_msg = "❌ PHÁT HIỆN KÝ TỰ KHÔNG HỢP LỆ TRÊN GRID!\n\n"
            error_msg += "Các ký tự sau không tồn tại trong hệ thống:\n\n"
            
            for code, locations in errors_by_code.items():
                error_msg += f"🔸 '{code}':\n"
                # Chỉ hiển thị tối đa 5 vị trí đầu tiên
                for loc in locations[:5]:
                    error_msg += f"   • {loc}\n"
                if len(locations) > 5:
                    error_msg += f"   • ... và {len(locations) - 5} vị trí khác\n"
                error_msg += "\n"
            
            error_msg += "\n📌 Vui lòng:\n"
            error_msg += "1. Kiểm tra lại file Excel import\n"
            error_msg += "2. Hoặc tạo loại phép mới trong hr.leave.type với CODE tương ứng\n"
            error_msg += "3. Hoặc sửa lại ký tự trên grid cho đúng\n"
            
            _logger.error(f"Validation failed: {len(errors)} invalid codes found")
            raise UserError(_(error_msg))
        
        _logger.info(f"✅ Validation passed: All codes are valid")
    
    def _normalize_vietnamese(self, text):
        """Loại bỏ dấu tiếng Việt khỏi text
        
        Args:
            text: Chuỗi cần normalize
            
        Returns:
            str: Chuỗi đã bỏ dấu
        """
        if not text:
            return ""
        
        # Mapping các ký tự có dấu -> không dấu
        vietnamese_map = {
            'Á': 'A', 'À': 'A', 'Ả': 'A', 'Ã': 'A', 'Ạ': 'A',
            'Ă': 'A', 'Ắ': 'A', 'Ằ': 'A', 'Ẳ': 'A', 'Ẵ': 'A', 'Ặ': 'A',
            'Â': 'A', 'Ấ': 'A', 'Ầ': 'A', 'Ẩ': 'A', 'Ẫ': 'A', 'Ậ': 'A',
            'É': 'E', 'È': 'E', 'Ẻ': 'E', 'Ẽ': 'E', 'Ẹ': 'E',
            'Ê': 'E', 'Ế': 'E', 'Ề': 'E', 'Ể': 'E', 'Ễ': 'E', 'Ệ': 'E',
            'Í': 'I', 'Ì': 'I', 'Ỉ': 'I', 'Ĩ': 'I', 'Ị': 'I',
            'Ó': 'O', 'Ò': 'O', 'Ỏ': 'O', 'Õ': 'O', 'Ọ': 'O',
            'Ô': 'O', 'Ố': 'O', 'Ồ': 'O', 'Ổ': 'O', 'Ỗ': 'O', 'Ộ': 'O',
            'Ơ': 'O', 'Ớ': 'O', 'Ờ': 'O', 'Ở': 'O', 'Ỡ': 'O', 'Ợ': 'O',
            'Ú': 'U', 'Ù': 'U', 'Ủ': 'U', 'Ũ': 'U', 'Ụ': 'U',
            'Ư': 'U', 'Ứ': 'U', 'Ừ': 'U', 'Ử': 'U', 'Ữ': 'U', 'Ự': 'U',
            'Ý': 'Y', 'Ỳ': 'Y', 'Ỷ': 'Y', 'Ỹ': 'Y', 'Ỵ': 'Y',
            'Đ': 'D',
            'á': 'a', 'à': 'a', 'ả': 'a', 'ã': 'a', 'ạ': 'a',
            'ă': 'a', 'ắ': 'a', 'ằ': 'a', 'ẳ': 'a', 'ẵ': 'a', 'ặ': 'a',
            'â': 'a', 'ấ': 'a', 'ầ': 'a', 'ẩ': 'a', 'ẫ': 'a', 'ậ': 'a',
            'é': 'e', 'è': 'e', 'ẻ': 'e', 'ẽ': 'e', 'ẹ': 'e',
            'ê': 'e', 'ế': 'e', 'ề': 'e', 'ể': 'e', 'ễ': 'e', 'ệ': 'e',
            'í': 'i', 'ì': 'i', 'ỉ': 'i', 'ĩ': 'i', 'ị': 'i',
            'ó': 'o', 'ò': 'o', 'ỏ': 'o', 'õ': 'o', 'ọ': 'o',
            'ô': 'o', 'ố': 'o', 'ồ': 'o', 'ổ': 'o', 'ỗ': 'o', 'ộ': 'o',
            'ơ': 'o', 'ớ': 'o', 'ờ': 'o', 'ở': 'o', 'ỡ': 'o', 'ợ': 'o',
            'ú': 'u', 'ù': 'u', 'ủ': 'u', 'ũ': 'u', 'ụ': 'u',
            'ư': 'u', 'ứ': 'u', 'ừ': 'u', 'ử': 'u', 'ữ': 'u', 'ự': 'u',
            'ý': 'y', 'ỳ': 'y', 'ỷ': 'y', 'ỹ': 'y', 'ỵ': 'y',
            'đ': 'd',
        }
        
        result = text
        for viet_char, latin_char in vietnamese_map.items():
            result = result.replace(viet_char, latin_char)
        
        return result
    
    def _create_leaves_from_grid(self, grids):
        """TẠM THỜI TẮT - Tạo hr.leave từ grid data cho các ngày nghỉ
        
        Args:
            grids: recordset hr.monthly.attendance.grid
            
        Returns:
            int: Số lượng đơn nghỉ đã tạo
        """
        # ========== TẠM THỜI TẮT METHOD NÀY ==========
        _logger.info(f"⏭️ SKIPPED: Không tạo hr.leave (tính năng đã tắt tạm thời)")
        return 0
        
        # CODE CŨ - TẠM THỜI TẮT
        # _logger.info(f"========== BẮT ĐẦU TẠO HR.LEAVE TỪ GRID ==========")
        _logger.info(f"Số lượng grid records: {len(grids)}")
        
        HrLeave = self.env['hr.leave']
        HrLeaveType = self.env['hr.leave.type']
        
        # Load tất cả leave types và map theo CODE
        leave_types = HrLeaveType.search([])
        
        # Kiểm tra xem hr.leave.type có field code không
        if 'code' not in HrLeaveType._fields:
            _logger.error("❌ Model hr.leave.type không có trường 'code'! Vui lòng thêm trường này.")
            return 0
        
        # Map code -> leave type (VD: P -> Phép, KO -> Không lương)
        code_to_leave_type = {lt.code: lt for lt in leave_types if lt.code}
        
        if not code_to_leave_type:
            _logger.error("❌ KHÔNG TÌM THẤY LOẠI PHÉP NÀO có CODE! Vui lòng cấu hình CODE cho các loại phép.")
            _logger.info("Ví dụ: P (Phép), KO (Không lương), TS (Thai sản), L (Lễ), H (Hiếu), HY (Hỷ), OM (Ốm)")
            return 0
        
        _logger.info(f"Các loại phép có sẵn: {[(k, v.name) for k, v in code_to_leave_type.items()]}")
        
        total_created = 0
        
        for grid in grids:
            if not grid.employee_id:
                continue
            
            _logger.info(f"--- Xử lý grid cho nhân viên: {grid.employee_id.name} ---")
            
            # Duyệt qua từng ngày trong tháng
            for day in range(1, 32):
                day_field = f"day_{day:02d}"
                day_value = getattr(grid, day_field, None)
                
                if not day_value or not day_value.strip():
                    continue
                
                # Parse code: loại bỏ khoảng trắng và comment, chuyển về uppercase
                code = day_value.strip().split()[0].upper() if day_value else ""
                
                # Bỏ qua các code công (X, X/2, W)
                if code in ['X', 'X/2', 'W', 'OFF', '']:
                    continue
                
                # Xử lý code có /2 (nửa ngày)
                is_half_day = False
                if '/2' in code:
                    code = code.replace('/2', '').strip()
                    is_half_day = True
                
                # Tìm leave type theo code
                leave_type = code_to_leave_type.get(code)
                if not leave_type:
                    _logger.warning(f"⚠️ Không tìm thấy loại phép với code: '{code}' (grid value: '{day_value}')")
                    _logger.warning(f"Available codes: {list(code_to_leave_type.keys())}")
                    continue
                
                _logger.info(f"✓ Tìm thấy leave type: code='{code}', name='{leave_type.name}'")
                
                # Tính ngày nghỉ
                try:
                    leave_date = date(grid.year, int(grid.month), day)
                except ValueError:
                    # Ngày không hợp lệ (vd: 31/2)
                    continue
                
                # Kiểm tra xem đã có đơn nghỉ này chưa
                existing_leave = HrLeave.search([
                    ('employee_id', '=', grid.employee_id.id),
                    ('holiday_status_id', '=', leave_type.id),
                    ('request_date_from', '<=', leave_date),
                    ('request_date_to', '>=', leave_date),
                ], limit=1)
                
                if existing_leave:
                    # Đã có đơn nghỉ -> bỏ qua
                    _logger.info(f"Skip {grid.employee_id.name} - {leave_date}: Đã có đơn nghỉ")
                    continue
                
                # Tạo đơn nghỉ mới với số ngày phù hợp
                number_of_days = 0.5 if is_half_day else 1.0
                
                # Cả ngày: 8h - 17h (8 tiếng)
                # Nửa ngày: 8h - 12h (4 tiếng)
                date_from_dt = datetime.combine(leave_date, time(8, 0, 0))
                
                if is_half_day:
                    # Nửa ngày: 8h - 12h
                    date_to_dt = datetime.combine(leave_date, time(12, 0, 0))
                else:
                    # Cả ngày: 8h - 17h
                    date_to_dt = datetime.combine(leave_date, time(17, 0, 0))
                
                try:
                    leave_vals = {
                        'employee_id': grid.employee_id.id,
                        'holiday_status_id': leave_type.id,
                        'request_date_from': leave_date,
                        'request_date_to': leave_date,
                        'date_from': date_from_dt,
                        'date_to': date_to_dt,
                        'number_of_days': number_of_days,
                    }
                    
                    # Tạo đơn nghỉ
                    new_leave = HrLeave.create(leave_vals)
                    
                    # Phê duyệt luôn - Set state = validate trực tiếp nếu action_approve() không hoạt động
                    try:
                        new_leave.action_approve()
                    except Exception as approve_error:
                        _logger.warning(f"action_approve() failed: {str(approve_error)}, setting state directly")
                        new_leave.write({'state': 'validate'})
                    
                    total_created += 1
                    
                    _logger.info(f"✓ Tạo leave: {grid.employee_id.name} - {leave_date} - {code} ({number_of_days} days) - State: {new_leave.state}")
                    
                except Exception as e:
                    _logger.error(f"❌ Lỗi khi tạo/phê duyệt đơn nghỉ cho {grid.employee_id.name} - {leave_date}: {str(e)}")
                    import traceback
                    _logger.error(traceback.format_exc())
                    continue
        
        _logger.info(f"========== KẾT THÚC TẠO HR.LEAVE: Tổng cộng tạo {total_created} đơn ==========")
        return total_created


    def _delete_old_attendance_and_leaves(self, grids):
        """Xóa tất cả hr.attendance và hr.leave cũ của tháng này
        
        Args:
            grids: recordset hr.monthly.attendance.grid
        """
        self.ensure_one()
        
        HrAttendance = self.env['hr.attendance']
        HrLeave = self.env['hr.leave']
        
        if not self.date_from or not self.date_to:
            return
        
        # Lấy danh sách employee_ids từ grids
        employee_ids = grids.mapped('employee_id').ids
        
        if not employee_ids:
            return
        
        # Xóa hr.attendance trong khoảng thời gian này
        old_attendances = HrAttendance.search([
            ('employee_id', 'in', employee_ids),
            ('check_in', '>=', fields.Datetime.to_datetime(self.date_from)),
            ('check_in', '<=', fields.Datetime.to_datetime(self.date_to + timedelta(days=1))),
        ])
        
        if old_attendances:
            count = len(old_attendances)
            old_attendances.unlink()
            _logger.info(f"🗑️ Đã xóa {count} bản ghi hr.attendance cũ")
        
        # Xóa hr.leave trong khoảng thời gian này (XÓA TẤT CẢ, không phân biệt state)
        old_leaves = HrLeave.search([
            ('employee_id', 'in', employee_ids),
            ('request_date_from', '>=', self.date_from),
            ('request_date_to', '<=', self.date_to),
        ])
        
        if old_leaves:
            count = len(old_leaves)
            # Set về draft trước khi xóa (nếu cần)
            try:
                # Chỉ set draft cho những leave đang validate hoặc confirm
                validated_leaves = old_leaves.filtered(lambda l: l.state in ['validate', 'confirm'])
                if validated_leaves:
                    validated_leaves.write({'state': 'draft'})
                
                # Xóa tất cả
                old_leaves.unlink()
                _logger.info(f"🗑️ Đã xóa {count} bản ghi hr.leave cũ")
            except Exception as e:
                _logger.warning(f"Không thể xóa hr.leave cũ: {str(e)}. Bỏ qua và tiếp tục.")
    
    def action_set_to_draft(self):
        """Chuyển về trạng thái Nháp - KHÔNG xóa data"""
        for sheet in self:
            if sheet.state == "draft":
                continue
            sheet.state = "draft"
            sheet.message_post(body=_("Đã chuyển về trạng thái Nháp. Khi duyệt lại, data cũ sẽ bị xóa và thay thế bằng data mới."))

    # ------------------------------------------------------------
    # ACTION: Refresh Grid - Load lại dữ liệu
    # ------------------------------------------------------------
    def action_refresh_grid(self):
        """Load lại toàn bộ data từ hr.attendance"""
        self.ensure_one()
        
        # Load lại data
        return self.action_load_from_hr_attendance()

    # ------------------------------------------------------------
    # ACTION: Open Grid View
    # ------------------------------------------------------------
    def action_open_grid_view(self):
        """Mở grid view với dữ liệu của sheet này"""
        self.ensure_one()
        
        return {
            "type": "ir.actions.client",
            "tag": "monthly_attendance_grid",
            "name": f"Grid - {self.name}",
            "context": {
                "default_monthly_sheet_id": self.id,
                "default_month": self.month,
                "default_year": self.year,
                "default_department_id": self.department_id.id if self.department_id else False,
                "default_state": self.state,  # Truyền state để Grid View biết readonly hay không
            },
        }
    
    def action_open_grid_view_with_notification(self, title="", message=""):
        """Mở grid view và hiển thị thông báo"""
        self.ensure_one()
        
        # Đồng bộ dữ liệu sang grid view
        Grid = self.env["hr.monthly.attendance.grid"]
        Grid.sync_all_from_monthly_sheet(self.id)
        
        # Hiển thị notification nếu có
        if message:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': title or 'Thành công',
                    'message': message,
                    'type': 'success',
                    'sticky': False,
                    'next': {
                        'type': 'ir.actions.client',
                        'tag': 'monthly_attendance_grid',
                        'name': f"Grid - {self.name}",
                        'context': {
                            'default_monthly_sheet_id': self.id,
                            'default_month': self.month,
                            'default_year': self.year,
                            'default_department_id': self.department_id.id if self.department_id else False,
                        },
                    },
                },
            }
        
        # Không có message thì mở grid view trực tiếp
        return {
            "type": "ir.actions.client",
            "tag": "monthly_attendance_grid",
            "name": f"Grid - {self.name}",
            "context": {
                "default_monthly_sheet_id": self.id,
                "default_month": self.month,
                "default_year": self.year,
                "default_department_id": self.department_id.id if self.department_id else False,
            },
        }

    # ------------------------------------------------------------
    # ACTION: Open Import Wizard (Excel matrix)
    # ------------------------------------------------------------
    def action_open_import_matrix(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Import Excel (Matrix)"),
            "res_model": "hr.monthly.attendance.import.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_sheet_id": self.id},
        }

    # ------------------------------------------------------------
    # ACTION: Export XLSX using template (GIỮ NGUYÊN FORMAT)
    # ------------------------------------------------------------
    def action_export_xlsx_matrix(self):
        """
        Export y chang file khách hàng bằng cách:
        - load template xlsx trong module
        - đổ dữ liệu vào đúng vùng:
            header row = 8
            data row start = 9
            MANS col = B (2)
            Họ tên col = C (3)
            Day 01 col = D (4)
        - giữ nguyên merge/màu/logo/CN xám...
        """
        self.ensure_one()
        if openpyxl is None:
            raise UserError(_("Thiếu thư viện openpyxl. Cài: pip install openpyxl"))

        sheet = self
        if not sheet.month or not sheet.year:
            raise UserError(_("Bảng tháng chưa có tháng/năm."))

        # 1) load template
        # Bạn đặt template vào: <module>/static/src/xlsx/monthly_template.xlsx
        template_path = get_module_resource(
            "xxbrc_attendance_sheet",
            "static", "src", "xlsx", "monthly_template.xlsx"
        )
        if not template_path:
            raise UserError(_("Không tìm thấy template monthly_template.xlsx trong module."))

        wb = openpyxl.load_workbook(template_path)
        ws = wb.active

        # ========================================================
        # FILL THÔNG TIN HEADER: Công ty, Phòng ban, Tháng, Năm
        # ========================================================
        # C1:J1 = Công ty
        ws.merge_cells('C1:J1')
        cell_company = ws['C1']
        cell_company.value = sheet.company_id.name if sheet.company_id else ""
        cell_company.alignment = Alignment(horizontal='center', vertical='center')
        
        # C2:J2 = Phòng ban
        ws.merge_cells('C2:J2')
        cell_dept = ws['C2']
        cell_dept.value = sheet.department_id.name if sheet.department_id else "TẤT CẢ PHÒNG BAN"
        cell_dept.alignment = Alignment(horizontal='center', vertical='center')
        
        # N6 = Tháng
        ws['N6'].value = int(sheet.month)
        ws['N6'].alignment = Alignment(horizontal='center', vertical='center')
        
        # Q6:R6 = Năm
        ws.merge_cells('Q6:R6')
        cell_year = ws['Q6']
        cell_year.value = sheet.year
        cell_year.alignment = Alignment(horizontal='center', vertical='center')

        header_row = 8
        weekday_row = 9   # Dòng thứ trong tuần
        start_row = 10    # Dòng data nhân viên bắt đầu từ 10
        mans_col = 2   # B
        name_col = 3   # C
        day1_col = 4   # D

        month_int = int(sheet.month)
        last_day = calendar.monthrange(sheet.year, month_int)[1]

        # Tạo dòng thứ trong tuần (row 9)
        weekdays = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7']
        for d in range(1, last_day + 1):
            day_date = date(sheet.year, month_int, d)
            weekday_name = weekdays[day_date.weekday() + 1] if day_date.weekday() < 6 else 'CN'
            cell = ws.cell(weekday_row, day1_col + (d - 1))
            cell.value = weekday_name
            cell.alignment = Alignment(horizontal='center', vertical='center')
            # Tô xám Chủ nhật
            if weekday_name == 'CN':
                cell.fill = PatternFill(start_color='E0E0E0', end_color='E0E0E0', fill_type='solid')

        # 2) Lấy danh sách nhân viên và dữ liệu
        # LOGIC: 
        # - Nếu ĐÃ CÓ grid data -> export theo grid
        # - Nếu CHƯA CÓ grid data -> export tất cả employee trong phòng ban/công ty (template trống)
        
        Grid = self.env["hr.monthly.attendance.grid"].sudo()
        Employee = self.env["hr.employee"].sudo()
        
        # Lấy grid records
        grid_records = Grid.search([("monthly_sheet_id", "=", sheet.id)])
        
        # Lấy danh sách employee cần export
        emp_domain = []
        if sheet.department_id:
            emp_domain.append(("department_id", "=", sheet.department_id.id))
        if sheet.company_id:
            emp_domain.append(("company_id", "=", sheet.company_id.id))
        
        all_employees = Employee.search(emp_domain, order="x_manhanvien, name")
        
        by_emp = {}
        
        if grid_records:
            # ĐÃ CÓ DATA -> export theo grid
            for g in grid_records:
                emp = g.employee_id
                if not emp:
                    continue
                
                # Chỉ export employee thuộc phòng ban/công ty đã chọn
                if sheet.department_id and emp.department_id.id != sheet.department_id.id:
                    continue
                if sheet.company_id and emp.company_id.id != sheet.company_id.id:
                    continue
                
                key = emp.id
                by_emp.setdefault(key, {"emp": emp, "days": {}})
                
                # Lấy code từ day_01 -> day_31
                for day in range(1, 32):
                    field_name = f"day_{day:02d}"
                    code = getattr(g, field_name, None)
                    if code:
                        by_emp[key]["days"][day] = code
        else:
            # CHƯA CÓ DATA -> export tất cả employee với MẶC ĐỊNH X (T2-T6) và X/2 (T7)
            for emp in all_employees:
                days_data = {}
                
                # Tự động điền X cho các ngày làm việc (T2-T6) và X/2 cho thứ 7
                for day in range(1, last_day + 1):
                    day_date = date(sheet.year, month_int, day)
                    weekday = day_date.weekday()  # 0=Monday, 6=Sunday
                    
                    # Thứ 2-6: X
                    if 0 <= weekday <= 4:
                        days_data[day] = "X"
                    # Thứ 7: X/2
                    elif weekday == 5:
                        days_data[day] = "X/2"
                    # Chủ nhật: để trống (weekday == 6)
                
                by_emp[emp.id] = {"emp": emp, "days": days_data}

        # 3) XÓA SẠCH DATA CŨ TRONG TEMPLATE (từ hàng 10 trở đi)
        # Clear tất cả: STT, MANS, Tên, các ngày, cột tổng...
        max_rows_to_clear = 500
        max_cols_to_clear = 50  # Từ cột A đến cột AX (đủ cho cả tháng + cột tổng)
        
        for r in range(start_row, start_row + max_rows_to_clear):
            for c in range(1, max_cols_to_clear + 1):
                cell = ws.cell(r, c)
                cell.value = None
                # XÓA CÔNG THỨC (nếu có)
                cell.data_type = 'n'  # Reset về kiểu số thường
        
        # 3.1) XÓA CÔNG THỨC Ở HEADER (row 8, 9) CHO CÁC CỘT SAU NGÀY CUỐI THÁNG
        for c in range(day1_col + last_day, max_cols_to_clear + 1):
            for r in [header_row, weekday_row]:
                cell = ws.cell(r, c)
                cell.value = None
                cell.data_type = 'n'

        # 4) write rows
        employees = list(by_emp.values())

        # sort theo mã nhân viên rồi tên
        employees.sort(key=lambda x: (x["emp"].x_manhanvien or "", x["emp"].name or ""))

        r = start_row
        for idx, item in enumerate(employees, start=1):
            emp = item["emp"]
            ws.cell(r, 1).value = idx         # STT ở cột A (nếu template có)
            ws.cell(r, mans_col).value = emp.x_manhanvien or ""
            ws.cell(r, name_col).value = emp.name or ""

            # Ghi dữ liệu các ngày
            for d in range(1, last_day + 1):
                code = item["days"].get(d, "")
                cell = ws.cell(r, day1_col + (d - 1))
                
                # GIỮ NGUYÊN KÝ HIỆU TRONG EXCEL (X, X/2, P, P2, KO, etc.)
                cell.value = code if code else ""
                
                # Set kiểu text để tránh Excel tự format
                cell.data_type = 's'
            
            r += 1

        # Output file
        out = io.BytesIO()
        wb.save(out)
        out.seek(0)

        filename = f"Bang_cham_cong_{sheet.month}_{sheet.year}.xlsx"
        sheet.write({
            "export_file": base64.b64encode(out.read()),
            "export_filename": filename,
        })

        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/?model=hr.monthly.attendance"
                   f"&id={sheet.id}&field=export_file&filename_field=export_filename"
                   "&download=true",
            "target": "self",
        }
    
    # def action_open_import_matrix(self):
    #         "name": "Import Excel (Ma trận)",
    #         "res_model": "hr.monthly.attendance.import.wizard",
    #         "view_mode": "form",
    #         "target": "new",
    #         "context": {
    #             "default_sheet_id": self.id,
    #         },
    #     }



class HrMonthlyAttendanceLine(models.Model):
    _name = "hr.monthly.attendance.line"
    _description = "Monthly Attendance Line"

    sheet_id = fields.Many2one(
        "hr.monthly.attendance",
        string="Bảng chấm công tháng",
        ondelete="cascade",
        required=True,
    )

    employee_id = fields.Many2one("hr.employee", string="Nhân viên", required=True)

    x_manhanvien = fields.Char(
        string="Mã nhân viên",
        related="employee_id.x_manhanvien",
        store=True,
        index=True,
        readonly=True,
    )

    # REMOVED: daily_ids - không còn sử dụng hr.daily.attendance

    worked_days = fields.Float(string="Ngày công thực tế")
    paid_leave_days = fields.Float(string="Ngày nghỉ hưởng lương")
    unpaid_leave_days = fields.Float(string="Ngày nghỉ không lương")
    overtime_hours = fields.Float(string="Giờ làm thêm")

    total_paid_days = fields.Float(
        string="Tổng ngày công tính lương",
        compute="_compute_total_paid_days",
        store=True,
    )

    note = fields.Char(string="Ghi chú")

    @api.depends("worked_days", "paid_leave_days")
    def _compute_total_paid_days(self):
        for line in self:
            line.total_paid_days = (line.worked_days or 0.0) + (line.paid_leave_days or 0.0)
