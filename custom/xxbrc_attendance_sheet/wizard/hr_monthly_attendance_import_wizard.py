from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime
import base64
import calendar
import logging

_logger = logging.getLogger(__name__)

try:
    import openpyxl
except Exception:
    openpyxl = None


def _norm(v):
    return (str(v).strip() if v is not None else "")


def _map_cell_to_code(cell_value):
    """Map cell value to attendance code.
    
    Logic:
    - Ô trống = OFF (không insert vào DB)
    - X = Công (8 tiếng)
    - X/2 hoặc X/2 = Nửa công (4 tiếng)
    - P = Phép (0 tiếng)
    - P2 hoặc P/2 = Phép nửa ngày (4 tiếng)
    - KO = Không lương (0 tiếng)
    - KO2 hoặc KO/2 = Không lương nửa ngày (4 tiếng)
    - Các code khác (OM, NL, NB, ...) = GIỮ NGUYÊN
    """
    v = _norm(cell_value).upper().replace(" ", "")
    
    # Ô TRỐNG = OFF (không insert vào DB)
    if v == "":
        return "OFF"

    mapping = {
        # Ngày công
        "X": "X",      # Công đủ ngày (8h)
        "X/2": "X/2",    # Nửa công (4h)
        "X/2": "X/2",   # Nửa công (4h)
        "C": "X",      # Alias cho công
        "W": "X",      # Alias cho công
        
        # Phép
        "P": "P",      # Phép (0h)
        "P/2": "P2",   # Phép nửa ngày (4h)
        "P2": "P2",    # Phép nửa ngày (4h)
        
        # Không lương
        "KO": "KO",    # Không lương (0h)
        "KO/2": "KO2", # Không lương nửa ngày (4h)
        "KO2": "KO2",  # Không lương nửa ngày (4h)
        
        # Nghỉ
        "OFF": "OFF",  # Nghỉ (0h)
    }
    
    # Code không nhận ra -> GIỮ NGUYÊN (OM, NL, NB, TS, ...)
    return mapping.get(v, v)


class HrMonthlyAttendanceImportWizard(models.TransientModel):
    _name = "hr.monthly.attendance.import.wizard"
    _description = "Import Monthly Attendance Matrix Excel"

    sheet_id = fields.Many2one("hr.monthly.attendance", required=True, ondelete="cascade")
    file_data = fields.Binary(string="File Excel", required=True)
    file_name = fields.Char(string="Tên file")

    # Layout cố định theo file khách
    header_row = fields.Integer(default=8)
    data_start_row = fields.Integer(default=10)  # Dòng 9 là thứ, dòng 10 mới là data
    col_employee_code = fields.Integer(default=2)      # B - Cột "Số hiệu" hoặc "Mã NV" map với x_manhanvien
    col_name = fields.Integer(default=3)      # C - Cột "Họ và tên"
    col_day_01 = fields.Integer(default=4)    # D - Cột ngày 01

    def action_import(self):
        """Import Excel và TRẢ VỀ DATA JSON - KHÔNG LƯU DB NGAY
        
        Returns:
            dict: Action để trả data về JS grid
        """
        self.ensure_one()
        if openpyxl is None:
            raise UserError(_("Thiếu thư viện openpyxl. Cài: pip install openpyxl"))

        sheet = self.sheet_id
        if not sheet.month or not sheet.year:
            raise UserError(_("Bảng tháng chưa có tháng/năm."))

        month_int = int(sheet.month)
        last_day = calendar.monthrange(sheet.year, month_int)[1]
        date_from = date(sheet.year, month_int, 1)
        date_to = date(sheet.year, month_int, last_day)

        # ========================================================
        # KIỂM TRA DATA CŨ (CHỈ KIỂM TRA, CHƯA XÓA)
        # ========================================================
        Grid = self.env["hr.monthly.attendance.grid"].sudo()
        Attendance = self.env["hr.attendance"].sudo()
        
        # Tìm hr.monthly.attendance.grid trong kỳ
        domain_grid = [
            ("month", "=", sheet.month),
            ("year", "=", sheet.year),
        ]
        
        # Tìm hr.attendance trong kỳ
        domain_attendance = [
            ("check_in", ">=", datetime.combine(date_from, datetime.min.time())),
            ("check_in", "<=", datetime.combine(date_to, datetime.max.time())),
        ]
        
        # Nếu có filter department, lấy employees trong department đó
        if sheet.department_id or sheet.company_id:
            emp_domain = []
            if sheet.company_id:
                emp_domain.append(("company_id", "=", sheet.company_id.id))
            if sheet.department_id:
                emp_domain.append(("department_id", "=", sheet.department_id.id))
            
            employees_in_scope = self.env["hr.employee"].sudo().search(emp_domain)
            if employees_in_scope:
                domain_grid.append(("employee_id", "in", employees_in_scope.ids))
                domain_attendance.append(("employee_id", "in", employees_in_scope.ids))
        
        # Đếm data cũ (để thông báo cho user)
        old_grid = Grid.search(domain_grid)
        deleted_grid_count = len(old_grid)
        
        # Lưu IDs của GRID cũ để xóa
        # KHÔNG lưu old_attendance_ids vì không xóa hr.attendance khi import
        old_grid_ids = old_grid.ids
        old_attendance_ids = []  # Không xóa attendance ở bước import
        
        # ========================================================
        # ĐỌC VÀ PARSE DATA TỪ EXCEL
        # ========================================================
        
        # load workbook từ binary
        import io
        
        # Validate file data
        if not self.file_data:
            raise UserError(_("Vui lòng chọn file Excel để import!"))
        
        try:
            content = base64.b64decode(self.file_data)
        except Exception as e:
            raise UserError(_("Lỗi decode file: %s\n\nVui lòng đảm bảo file được upload đúng cách.") % str(e))
        
        # Validate file size
        if len(content) < 100:
            raise UserError(_("File quá nhỏ hoặc không hợp lệ. Vui lòng kiểm tra lại file Excel."))
        
        try:
            wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
            ws = wb.active
        except Exception as e:
            raise UserError(
                _("Lỗi đọc file Excel: %s\n\n"
                  "Vui lòng đảm bảo:\n"
                  "1. File là định dạng .xlsx (Excel 2007+)\n"
                  "2. File không bị lỗi hoặc corrupt\n"
                  "3. File đã được lưu đúng định dạng từ Excel/LibreOffice") % str(e)
            )

        Employee = self.env["hr.employee"].sudo()
        if "x_manhanvien" not in Employee._fields:
            raise UserError(
                _(
                    "Thiếu trường x_manhanvien trên Nhân viên (hr.employee). "
                    "Vui lòng cài module tạo trường này (ví dụ: xxbrc_hr_employee_extend) hoặc tạo field trước khi import."
                )
            )

        created_attendance = 0
        not_found = []
        skipped_rows = []
        imported_employees = 0
        imported_grid_data = []  # List để lưu data tạm

        # Từ khóa để nhận diện dòng footer cần bỏ qua
        footer_keywords = ['CỘNG THÁNG', 'CÔNG THÁNG', 'LẬP BẢNG', 'KHÔNG XOÁ', 'TỔNG', 'GHI CHÚ']

        # đọc từng dòng nhân viên
        for r in range(self.data_start_row, min(self.data_start_row + 200, ws.max_row + 1)):
            employee_code = _norm(ws.cell(r, self.col_employee_code).value)  # Đọc Mã NV từ Excel
            emp_name = _norm(ws.cell(r, self.col_name).value)

            # Bỏ qua dòng trống hoàn toàn
            if not employee_code and not emp_name:
                continue

            # Bỏ qua dòng footer (Cộng tháng, Lập bảng...)
            emp_name_upper = emp_name.upper()
            if any(keyword in emp_name_upper for keyword in footer_keywords):
                skipped_rows.append(f"Dòng {r}: Footer - '{emp_name}'")
                continue

            # Bỏ qua dòng có Mã NV = số 0 hoặc chỉ có số (không phải mã hợp lệ)
            if employee_code and employee_code.isdigit() and int(employee_code) == 0:
                skipped_rows.append(f"Dòng {r}: Mã NV không hợp lệ '{employee_code}'")
                continue

            # Tìm employee theo x_manhanvien (Mã NV) - ưu tiên
            emp = False
            if employee_code:
                emp = Employee.search([
                    ("x_manhanvien", "=", employee_code),
                    ("company_id", "=", sheet.company_id.id),
                ], limit=1)

            # fallback theo tên (cẩn thận trùng)
            if not emp and emp_name:
                emps = Employee.search([
                    ("name", "ilike", emp_name),
                    ("company_id", "=", sheet.company_id.id),
                ])
                if len(emps) == 1:
                    emp = emps
                elif len(emps) > 1:
                    not_found.append(f"Dòng {r}: Trùng tên '{emp_name}' - Cần Mã NV để phân biệt")
                    continue

            if not emp:
                not_found.append(f"Dòng {r}: Mã NV='{employee_code}', Họ tên='{emp_name}'")
                continue

            # Đọc dữ liệu chấm công 01..last_day
            imported_employees += 1

            # Chuẩn bị dict cho grid record (1 record cho cả tháng)
            # CHỈ LƯU VÀO DICT, CHƯA TẠO RECORD
            grid_vals = {
                "employee_id": [emp.id, emp.name],  # Format [id, name] như searchRead
                "employee_name": emp.name,
                "x_manhanvien": emp.x_manhanvien or "",
                "department_id": [emp.department_id.id, emp.department_id.name] if emp.department_id else False,
                "month": sheet.month,
                "year": sheet.year,
                "monthly_sheet_id": [sheet.id, sheet.name] if sheet.id else False,
                "_is_pending": True,  # Flag để JS biết là data chưa lưu
                "_temp_id": f"temp_{emp.id}",  # Temporary ID cho JS tracking
            }

            # Chuẩn bị dict cho attendance records (để lưu sau)
            attendance_records = []

            # đọc 01..last_day
            for d in range(1, last_day + 1):
                c = self.col_day_01 + (d - 1)
                cell_val = ws.cell(r, c).value
                code = _map_cell_to_code(cell_val)  # Trống → OFF, X → X, X/2 → X/2

                att_date = date(sheet.year, month_int, d)
                
                # SKIP Chủ Nhật - không insert vào DB
                if att_date.weekday() == 6:  # Sunday = 6
                    continue

                # Kiểm tra thứ 7
                is_saturday = att_date.weekday() == 5  # Saturday = 5

                # Xác định expected_hours dựa trên attendance_code
                if code in ["X"]:  # Công đủ ngày
                    # THỨ 7: chỉ tính 4 tiếng (8h-12h)
                    if is_saturday:
                        expected_hrs = 4.0
                        code = "X/2"  # Chuyển sang X/2 để đồng bộ với logic
                    else:
                        expected_hrs = 8.0
                elif code in ["X/2", "P2", "KO2", "TS2", "L2", "H2", "HY2"]:  # Nửa ngày
                    expected_hrs = 4.0
                else:  # P, KO, TS, L, H, HY, OFF
                    expected_hrs = 0.0

                # Chuẩn bị attendance record data (để lưu sau)
                # CHỈ KHI có làm việc (expected_hrs > 0)
                if expected_hrs > 0:
                    # Tính thời gian check_in và check_out
                    if expected_hrs == 8.0:
                        # Làm cả ngày: 8:00 - 17:00 (8 tiếng làm + 1 tiếng nghỉ trưa)
                        check_in = datetime.combine(att_date, datetime.min.time().replace(hour=8, minute=0))
                        check_out = datetime.combine(att_date, datetime.min.time().replace(hour=17, minute=0))
                    elif expected_hrs == 4.0:
                        # Làm nửa ngày: 8:00 - 12:00 (4 tiếng)
                        check_in = datetime.combine(att_date, datetime.min.time().replace(hour=8, minute=0))
                        check_out = datetime.combine(att_date, datetime.min.time().replace(hour=12, minute=0))
                    else:
                        # Trường hợp khác (nếu có)
                        check_in = datetime.combine(att_date, datetime.min.time().replace(hour=8, minute=0))
                        check_out = datetime.combine(att_date, datetime.min.time().replace(hour=8 + int(expected_hrs), minute=0))
                    
                    # Lưu vào list để tạo sau (khi user bấm Lưu)
                    attendance_records.append({
                        "employee_id": emp.id,
                        "check_in": check_in.isoformat(),
                        "check_out": check_out.isoformat(),
                        "worked_hours": expected_hrs,
                        "day": d,
                    })
                    created_attendance += 1

                # Thêm vào grid_vals cho grid view
                # CHỈ insert vào grid nếu KHÔNG phải OFF
                if code != "OFF":
                    day_field = f"day_{d:02d}"
                    grid_vals[day_field] = code
            
            # Lưu attendance records vào grid_vals để JS sử dụng khi Save
            grid_vals["_attendance_records"] = attendance_records
            
            # CHƯA TẠO RECORD - chỉ thêm vào list
            imported_grid_data.append(grid_vals)

        # Nếu không import được nhân viên nào, báo lỗi
        if imported_employees == 0:
            error_msg = f"Không import được nhân viên nào!\n\n"
            if not_found:
                error_msg += f"Không tìm thấy {len(not_found)} nhân viên (10 đầu):\n"
                error_msg += "\n".join([f"  • {nf}" for nf in not_found[:10]])
            raise UserError(_(error_msg))

        # Tính totals cho từng record
        for grid_data in imported_grid_data:
            self._calculate_totals(grid_data, last_day)

        # ========================================================
        # ========================================================
        # LƯU NGAY VÀO DATABASE - KHÔNG LƯU TẠM
        # ========================================================
        _logger.info(f"🔄 Bắt đầu lưu vào database: {imported_employees} records")
        
        # Gọi phương thức save_imported_data để lưu vào DB
        result = Grid.save_imported_data(
            imported_data=imported_grid_data,
            old_grid_ids=old_grid_ids,
            old_attendance_ids=old_attendance_ids,
            month=sheet.month,
            year=sheet.year
        )
        
        if not result.get("success"):
            raise UserError(result.get("message", "Lỗi không xác định khi lưu data"))
        
        # Thông báo thành công
        message = result.get("message", f" Đã import {imported_employees} nhân viên vào Grid.")
        
        if not_found:
            message += f"\n\n Không tìm thấy {len(not_found)} nhân viên (10 đầu):\n"
            message += "\n".join([f"  • {nf}" for nf in not_found[:10]])
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Import thành công',
                'message': message,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }
    
    def _calculate_totals(self, grid_data, last_day):
        """Tính totals cho grid_data dict
        
        Args:
            grid_data (dict): Dict chứa day_01...day_31
            last_day (int): Số ngày trong tháng
        """
        codeToValue = {
            "P": 1.0, "P2": 0.5, "P/2": 0.5,
            "KO": 1.0, "KO2": 0.5, "KO/2": 0.5,
            "TS": 1.0, "TS2": 0.5, "TS/2": 0.5,
            "L": 1.0, "L2": 0.5, "L/2": 0.5,
            "H": 1.0, "H2": 0.5, "H/2": 0.5,
            "HY": 1.0, "HY2": 0.5, "HY/2": 0.5,
            "X": 1.0, "X/2": 0.5,
            "OFF": 0.0,
        }
        
        worked = 0.0
        leave = 0.0
        unpaid = 0.0
        maternity = 0.0
        holiday = 0.0
        bereavement = 0.0
        wedding = 0.0
        
        for d in range(1, last_day + 1):
            day_field = f"day_{d:02d}"
            value = grid_data.get(day_field, "").strip()
            if not value:
                continue
            
            code = value.split()[0].upper()
            
            if code in ["X", "X/2", "X/2"]:
                worked += codeToValue.get(code, 0.0)
            elif code in ["P", "P2", "P/2"]:
                leave += codeToValue.get(code, 0.0)
            elif code in ["KO", "KO2", "KO/2"]:
                unpaid += codeToValue.get(code, 0.0)
            elif code in ["TS", "TS2", "TS/2"]:
                maternity += codeToValue.get(code, 0.0)
            elif code in ["L", "L2", "L/2"]:
                holiday += codeToValue.get(code, 0.0)
            elif code in ["H", "H2", "H/2"]:
                bereavement += codeToValue.get(code, 0.0)
            elif code in ["HY", "HY2", "HY/2"]:
                wedding += codeToValue.get(code, 0.0)
        
        grid_data["worked_days"] = worked
        grid_data["paid_leave_days"] = leave
        grid_data["unpaid_leave_days"] = unpaid
        grid_data["maternity_days"] = maternity
        grid_data["holiday_days"] = holiday
        grid_data["bereavement_days"] = bereavement
        grid_data["wedding_days"] = wedding
        grid_data["overtime_hours"] = 0.0
        grid_data["total_paid_days"] = worked + leave + maternity + holiday + bereavement + wedding
