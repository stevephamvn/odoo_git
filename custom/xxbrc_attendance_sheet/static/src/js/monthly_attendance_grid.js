/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

/**
 * Monthly Attendance Grid Widget
 * Hiển thị bảng chấm công dạng lưới với nhân viên theo hàng, ngày theo cột
 */
export class MonthlyAttendanceGrid extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            month: null,
            year: null,
            department_id: null,
            monthly_sheet_id: null,
            sheetState: "draft", // Trạng thái của phiếu: draft hoặc approved
            isReadonly: false, // True nếu phiếu đã duyệt
            records: [],
            days: [],
            loading: true,
            editingCell: null, // {recordId, day}
            showDropdown: false,
            dropdownType: null, // 'work' hoặc 'leave'
            dropdownPosition: { top: 0, left: 0 },
            leaveTypes: [], // Danh sách loại phép từ hr_leave_type
            hasChanges: false, // Đánh dấu có thay đổi chưa lưu
            showContextMenu: false, // Hiển thị context menu
            contextMenuPosition: { top: 0, left: 0 },
            contextMenuRecord: null, // Record cho context menu
            changedRecords: new Set(), // Set của record IDs đã thay đổi
        });

        // Chỉ giữ loại công X và X/2
        this.workCodes = [
            { code: "X", label: "Ngày công", color: "#28a745" },
            { code: "X/2", label: "Nửa ngày công (4h)", color: "#28a745" },
        ];

        // Mục xóa trống riêng (hiển thị dưới cùng)
        this.clearCode = { code: "", label: "Xóa trống", color: "#ffffff" };

        // Loại phép sẽ được load từ hr_leave_type

        onWillStart(async () => {
            await this.loadLeaveTypes();
            await this.loadData();
        });
    }

    async loadLeaveTypes() {
        // Load danh sách loại phép từ hr_leave_type
        try {
            this.state.leaveTypes = await this.orm.searchRead(
                "hr.leave.type",
                [],
                ["id", "name", "code"],
                { order: "id" }
            );
        } catch (error) {
            console.error("Error loading leave types:", error);
            this.state.leaveTypes = [];
        }
    }

    async loadData() {
        // Odoo 18: context thường nằm trong this.props.action.context (không phải this.props.context)
        const context =
            (this.props && this.props.action && this.props.action.context) ||
            this.props.context ||
            {};

        const month = context.default_month || new Date().getMonth() + 1;
        const year = context.default_year || new Date().getFullYear();
        const department_id = context.default_department_id || false;
        const monthly_sheet_id = context.default_monthly_sheet_id || false;
        const sheetState = context.default_state || "draft";  // Lấy state từ context

        this.state.month = month;
        this.state.year = year;
        this.state.department_id = department_id;

        // Cập nhật state từ context nếu có
        if (sheetState) {
            this.state.sheetState = sheetState;
            this.state.isReadonly = sheetState === "approved";
        }

        if (monthly_sheet_id) {
            this.state.monthly_sheet_id = monthly_sheet_id;
        }

        // Tính số ngày trong tháng
        const daysInMonth = new Date(year, month, 0).getDate();
        this.state.days = Array.from({ length: daysInMonth }, (_, i) => i + 1);

        // Load grid records từ database
        const domain = [
            ["month", "=", String(month)],
            ["year", "=", year],
        ];

        if (department_id) {
            domain.push(["department_id", "=", department_id]);
        }

        this.state.records = await this.orm.searchRead(
            "hr.monthly.attendance.grid",
            domain,
            [
                "id",
                "employee_id",
                "employee_name",
                "x_manhanvien",
                "department_id",
                "monthly_sheet_id",
                ...this.state.days.map(d => `day_${String(d).padStart(2, "0")}`),
                "worked_days",
                "paid_leave_days",
                "unpaid_leave_days",
                "maternity_days",
                "holiday_days",
                "bereavement_days",
                "wedding_days",
                "overtime_hours",
                "total_paid_days",
            ],
            { order: "x_manhanvien, employee_name" }
        );

        // Lấy monthly_sheet_id từ record đầu tiên (tất cả record trong cùng tháng có cùng sheet)
        if (this.state.records.length > 0 && this.state.records[0].monthly_sheet_id) {
            this.state.monthly_sheet_id = this.state.records[0].monthly_sheet_id[0] || this.state.records[0].monthly_sheet_id;
        }

        // Load trạng thái của monthly sheet
        if (this.state.monthly_sheet_id) {
            try {
                const sheetData = await this.orm.read(
                    "hr.monthly.attendance",
                    [this.state.monthly_sheet_id],
                    ["state"]
                );
                if (sheetData && sheetData.length > 0) {
                    this.state.sheetState = sheetData[0].state || "draft";
                    this.state.isReadonly = this.state.sheetState === "approved";

                    if (this.state.isReadonly) {
                        this.env.services.notification.add(
                            "Bảng công đã được duyệt. Bạn chỉ có thể xem, không thể chỉnh sửa.",
                            { type: "warning" }
                        );
                    }
                }
            } catch (error) {
                console.error("Error loading sheet state:", error);
            }
        }

        this.state.loading = false;

        // Tính toán width động cho cột MANS sau khi render
        setTimeout(() => this.adjustMansColumnWidth(), 100);
    }

    adjustMansColumnWidth() {
        // Tìm tất cả các cell trong cột MANS
        const mansCells = document.querySelectorAll('.o_attendance_grid_table .sticky-col:nth-child(2)');
        if (mansCells.length === 0) return;

        // Tìm width lớn nhất
        let maxWidth = 80; // Min width
        mansCells.forEach(cell => {
            const textWidth = cell.scrollWidth;
            if (textWidth > maxWidth) {
                maxWidth = Math.min(textWidth + 20, 150); // +20 cho padding, max 150
            }
        });

        // Set CSS variable cho dynamic width
        document.documentElement.style.setProperty('--mans-width', `${maxWidth}px`);

        // Cập nhật left position của cột Họ tên
        const nameCells = document.querySelectorAll('.o_attendance_grid_table .sticky-col:nth-child(3)');
        nameCells.forEach(cell => {
            cell.style.left = `${50 + maxWidth}px`;
        });
    }

    async onRefresh() {
        this.state.loading = true;
        await this.loadData();
    }

    async onInitData() {
        // Khởi tạo dữ liệu tự động từ hr.attendance
        if (this.state.isReadonly) {
            this.env.services.notification.add(
                "Bảng công đã được duyệt. Không thể khởi tạo dữ liệu!",
                { type: "warning" }
            );
            return;
        }

        if (!this.state.monthly_sheet_id) {
            this.env.services.notification.add(
                "Chưa có bảng chấm công tháng. Vui lòng lưu trước khi khởi tạo dữ liệu!",
                { type: "warning" }
            );
            return;
        }

        const confirmed = confirm(
            "Bạn có chắc muốn khởi tạo dữ liệu lên bảng chấm công?\n" +
            "Dữ liệu cũ trên bảng chấm công có thể sẽ bị ghi đè và mất đi."
        );

        if (!confirmed) return;

        this.state.loading = true;

        try {
            // Gọi API để khởi tạo dữ liệu
            const result = await this.orm.call(
                "hr.monthly.attendance",
                "action_load_from_hr_attendance",
                [[this.state.monthly_sheet_id]],
                {}
            );

            // Reload data
            await this.loadData();

            this.env.services.notification.add(
                "Đã khởi tạo dữ liệu thành công từ máy chấm công!",
                { type: "success" }
            );
        } catch (error) {
            console.error("Error initializing data:", error);
            this.env.services.notification.add(
                "Lỗi khi khởi tạo dữ liệu: " + (error.message || "Unknown error"),
                { type: "danger" }
            );
        }

        this.state.loading = false;
    }

    async onApprove() {
        // Duyệt bảng công - Gọi action_approve từ monthly sheet
        if (!this.state.monthly_sheet_id) {
            this.env.services.notification.add(
                "Không tìm thấy bảng chấm công!",
                { type: "danger" }
            );
            return;
        }

        // Confirm với user
        const confirmed = window.confirm(
            "Bạn có chắc muốn DUYỆT bảng công?\n\n" +
            "Sau khi duyệt:\n" +
            "- Dữ liệu sẽ được lưu lại và dùng để tính lương\n" +
            "- Bảng công sẽ KHÔNG THỂ chỉnh sửa\n\n" +
            "Tiếp tục?"
        );

        if (!confirmed) return;

        this.state.loading = true;

        try {
            // BƯỚC 1: Nếu có thay đổi chưa lưu -> Lưu vào grid trước
            if (this.state.hasChanges) {
                console.log("💾 Lưu changes vào grid trước khi duyệt...");
                await this.saveChangesToGrid();
            }

            // BƯỚC 2: Gọi action_approve từ monthly sheet để sync vào hr.attendance
            const result = await this.orm.call(
                "hr.monthly.attendance",
                "action_approve",
                [[this.state.monthly_sheet_id]],
                {}
            );

            // Hiển thị notification
            this.env.services.notification.add(
                "Đã duyệt bảng công thành công!",
                { type: "success" }
            );

            // Quay lại form view (KHÔNG reload data vì sẽ chuyển trang)
            this.action.doAction({
                type: "ir.actions.act_window",
                res_model: "hr.monthly.attendance",
                res_id: this.state.monthly_sheet_id,
                views: [[false, "form"]],
                target: "current",
            });
            // KHÔNG set loading = false vì component sẽ bị destroy
        } catch (error) {
            console.error("Error approving:", error);
            this.env.services.notification.add(
                error.message || "Lỗi khi duyệt bảng công!",
                { type: "danger" }
            );
            this.state.loading = false; // Chỉ reset loading khi có lỗi
        }
    }

    async saveChangesToGrid() {
        // Helper method: Lưu changes vào grid (không sync hr.attendance)
        if (!this.state.hasChanges) return;

        this.state.loading = true;

        try {
            console.log("=== LƯU CHANGED DATA VÀO DATABASE ===");

            // Chuẩn bị dữ liệu để lưu
            const recordsToSave = this.state.records.filter(rec => this.state.changedRecords.has(rec.id));

            // Gọi API để lưu tất cả thay đổi
            const result = await this.orm.call(
                "hr.monthly.attendance.grid",
                "save_grid_changes",
                [recordsToSave, this.state.month, this.state.year, this.state.department_id],
                {}
            );

            console.log("Kết quả từ server:", result);

            if (result.success) {
                // Reset flags
                this.state.hasChanges = false;
                this.state.changedRecords.clear();

                // Reload data từ database để đồng bộ
                await this.loadData();

                // Hiển thị thông báo thành công
                this.env.services.notification.add(
                    result.message || "Lưu thành công!",
                    { type: "success" }
                );
            } else {
                throw new Error(result.message || "Lỗi không xác định");
            }
        } catch (error) {
            console.error("Error saving changes:", error);
            this.env.services.notification.add(
                "Lỗi khi lưu dữ liệu: " + (error.message || "Unknown error"),
                {
                    type: "danger",
                    sticky: true
                }
            );
        }

        this.state.loading = false;
    }

    async onAddNewRow() {
        // Kiểm tra trạng thái readonly (đã duyệt)
        if (this.state.isReadonly) {
            this.env.services.notification.add(
                "Bảng công đã được duyệt. Không thể thêm nhân viên!",
                { type: "warning" }
            );
            return;
        }

        // Chỉ cho thêm nhân viên từ danh sách nhân viên đã có
        const action = {
            type: "ir.actions.act_window",
            name: "Thêm nhân viên",
            res_model: "hr.monthly.attendance.grid.add.employee.wizard",
            view_mode: "form",
            views: [[false, "form"]],
            target: "new",
            context: {
                default_month: String(this.state.month),
                default_year: this.state.year,
                default_department_id: this.state.department_id || false,
                default_monthly_sheet_id: this.state.monthly_sheet_id || false,
            },
        };

        await this.action.doAction(action, {
            onClose: async () => {
                this.state.loading = true;
                await this.loadData();
                this.state.loading = false;
            },
        });
    }

    async onCellClick(event, record, day) {
        // Kiểm tra trạng thái readonly (đã duyệt)
        if (this.state.isReadonly) {
            this.env.services.notification.add(
                "Bảng công đã được duyệt. Không thể chỉnh sửa!",
                { type: "warning" }
            );
            return;
        }

        // Hiển thị dropdown để chọn loại (công hoặc phép)
        event.stopPropagation();

        const cellRect = event.currentTarget.getBoundingClientRect();
        const dropdownHeight = 400; // Chiều cao ước tính của dropdown
        const viewportHeight = window.innerHeight;
        const spaceBelow = viewportHeight - cellRect.bottom;
        const spaceAbove = cellRect.top;

        // Quyết định hiển thị dropdown ở trên hay dưới
        let top, openUpward = false;

        if (spaceBelow < dropdownHeight && spaceAbove > spaceBelow) {
            // Không đủ chỗ bên dưới và trên có nhiều chỗ hơn -> hiển thị lên trên
            top = cellRect.top + window.scrollY - dropdownHeight;
            openUpward = true;
        } else {
            // Hiển thị xuống dưới (mặc định)
            top = cellRect.bottom + window.scrollY;
            openUpward = false;
        }

        // Hỗ trợ cả record có ID thực (từ DB) và _temp_id (imported data)
        const recordIdentifier = record.id || record._temp_id;
        this.state.editingCell = { recordId: recordIdentifier, day: day, record: record };
        this.state.showDropdown = true;
        this.state.dropdownType = 'menu'; // Hiển thị menu chọn loại trước
        this.state.dropdownPosition = {
            top: top,
            left: cellRect.left + window.scrollX,
            openUpward: openUpward,
        };
    }

    onSelectDropdownType(type) {
        // Chuyển sang hiển thị danh sách tương ứng
        this.state.dropdownType = type; // 'work' hoặc 'leave'
    }

    async onCodeSelect(code) {
        if (!this.state.editingCell) return;

        const { recordId, day, record } = this.state.editingCell;

        // Tìm record theo ID hoặc _temp_id
        const targetRecord = record || this.state.records.find(r =>
            r.id === recordId || r._temp_id === recordId
        );

        if (!targetRecord) return;

        // Đóng dropdown trước
        this.state.showDropdown = false;
        this.state.dropdownType = null;
        this.state.editingCell = null;

        // Nếu là IMPORTED DATA (chưa có ID thực) -> CHỈ cập nhật state
        if (!targetRecord.id || targetRecord._is_pending) {
            const field = `day_${String(day).padStart(2, "0")}`;
            targetRecord[field] = code;

            // Tính lại totals
            this.recalculateTotals(targetRecord);

            // Đánh dấu có thay đổi
            this.state.hasChanges = true;

            console.log(`✓ [IMPORTED] Cập nhật ${field} = "${code}" cho ${targetRecord.employee_name}`);
            return;
        }

        // Cập nhật state local
        const field = `day_${String(day).padStart(2, "0")}`;
        targetRecord[field] = code;
        this.recalculateTotals(targetRecord);

        // LƯU NGAY VÀO DATABASE (không đợi bấm Duyệt)
        try {
            await this.orm.write(
                "hr.monthly.attendance.grid",
                [targetRecord.id],
                {
                    [field]: code,
                    worked_days: targetRecord.worked_days,
                    paid_leave_days: targetRecord.paid_leave_days,
                    unpaid_leave_days: targetRecord.unpaid_leave_days,
                    maternity_days: targetRecord.maternity_days,
                    holiday_days: targetRecord.holiday_days,
                    bereavement_days: targetRecord.bereavement_days,
                    wedding_days: targetRecord.wedding_days,
                    overtime_hours: targetRecord.overtime_hours,
                    total_paid_days: targetRecord.total_paid_days,
                }
            );
            console.log(`✓ Đã lưu ${field} = "${code}" vào database cho ${targetRecord.employee_name}`);
        } catch (error) {
            console.error("Error saving to database:", error);
            this.env.services.notification.add(
                "Lỗi khi lưu: " + (error.message || "Unknown error"),
                { type: "danger" }
            );
        }
    }

    async onOpenLeaveDetail() {
        if (!this.state.editingCell) return;

        const { record, day } = this.state.editingCell;

        // Đóng dropdown
        this.state.showDropdown = false;
        this.state.dropdownType = null;

        if (!record || !record.employee_id) {
            this.env.services.notification.add(
                "Không tìm thấy thông tin nhân viên",
                { type: "warning" }
            );
            return;
        }

        // ✅ FIX: Tạo ngày đúng (tránh lệch timezone)
        // Dùng format YYYY-MM-DD trực tiếp thay vì new Date()
        const year = this.state.year;
        const month = String(this.state.month).padStart(2, '0');
        const dayStr = String(day).padStart(2, '0');
        const selectedDate = `${year}-${month}-${dayStr}`;

        console.log(`📅 Opening leave detail for: ${selectedDate} (day ${day})`);

        // Mở form hr.leave với context mặc định
        try {
            const employeeId = Array.isArray(record.employee_id)
                ? record.employee_id[0]
                : record.employee_id;

            // ✅ Kiểm tra xem ngày này đã có đơn nghỉ phép chưa
            const existingLeaves = await this.orm.searchRead(
                'hr.leave',
                [
                    ['employee_id', '=', employeeId],
                    ['request_date_from', '<=', selectedDate],
                    ['request_date_to', '>=', selectedDate],
                ],
                ['id', 'state', 'holiday_status_id', 'request_date_from', 'request_date_to', 'number_of_days'],
                { order: 'id desc' }
            );

            if (existingLeaves && existingLeaves.length > 0) {
                // Đã có đơn nghỉ phép -> Mở form đơn đó
                const leave = existingLeaves[0];

                console.log(`✅ Found existing leave: ID=${leave.id}, State=${leave.state}`);

                await this.action.doAction({
                    type: 'ir.actions.act_window',
                    res_model: 'hr.leave',
                    res_id: leave.id,
                    views: [[false, 'form']],
                    target: 'new',
                    context: {
                        form_view_initial_mode: 'edit',
                    },
                }, {
                    onClose: async () => {
                        console.log("🔄 Reloading grid after leave form closed...");
                        await this.loadData();
                    }
                });
            } else {
                // Chưa có đơn nghỉ phép -> Tạo mới
                console.log(`➕ No existing leave found, creating new...`);

                await this.action.doAction({
                    type: 'ir.actions.act_window',
                    res_model: 'hr.leave',
                    views: [[false, 'form']],
                    target: 'new',
                    context: {
                        default_employee_id: employeeId,
                        default_request_date_from: selectedDate,
                        default_request_date_to: selectedDate,
                    },
                }, {
                    onClose: async () => {
                        console.log("🔄 Reloading grid after leave form closed...");
                        await this.loadData();
                    }
                });
            }
        } catch (error) {
            console.error("Error opening leave form:", error);
            this.env.services.notification.add(
                "Lỗi khi mở form đơn nghỉ: " + (error.message || "Unknown error"),
                { type: "danger" }
            );
        }
    }

    async onLeaveTypeSelect(leaveTypeId, leaveTypeCode) {
        if (!this.state.editingCell) return;

        const { recordId, day, record } = this.state.editingCell;

        // Tìm record theo ID hoặc _temp_id
        const targetRecord = record || this.state.records.find(r =>
            r.id === recordId || r._temp_id === recordId
        );

        if (!targetRecord) return;

        // Đóng dropdown trước
        this.state.showDropdown = false;
        this.state.dropdownType = null;
        this.state.editingCell = null;

        const dayField = `day_${String(day).padStart(2, '0')}`;

        // Nếu là IMPORTED DATA (chưa có ID thực) -> CHỈ cập nhật state
        if (!targetRecord.id || targetRecord._is_pending) {
            targetRecord[dayField] = leaveTypeCode; // Lưu code loại phép (ÔM, P, KO...)

            // Tính lại totals
            this.recalculateTotals(targetRecord);

            // Đánh dấu có thay đổi
            this.state.hasChanges = true;

            console.log(`✓ [IMPORTED] Cập nhật ${dayField} = "${leaveTypeCode}" cho ${targetRecord.employee_name}`);
            return;
        }

        // Nếu là DATA TỪ DB -> Cập nhật trực tiếp vào grid
        try {
            // Cập nhật vào database
            await this.orm.write(
                "hr.monthly.attendance.grid",
                [targetRecord.id],
                { [dayField]: leaveTypeCode }
            );

            // Cập nhật local state
            targetRecord[dayField] = leaveTypeCode;

            // Tính lại totals
            this.recalculateTotals(targetRecord);

            // Đánh dấu có thay đổi
            this.state.hasChanges = true;
            this.state.changedRecords.add(targetRecord.id);

            console.log(`✓ Cập nhật ${dayField} = "${leaveTypeCode}" cho ${targetRecord.employee_name}`);
        } catch (error) {
            this.env.services.notification.add(
                "Lỗi khi cập nhật: " + (error.message || "Unknown error"),
                { type: "danger" }
            );
        }
    }

    onClickOutside() {
        // Đóng dropdown khi click bên ngoài
        if (this.state.showDropdown) {
            this.state.showDropdown = false;
            this.state.dropdownType = null;
            this.state.editingCell = null;
        }
        // Đóng context menu
        if (this.state.showContextMenu) {
            this.state.showContextMenu = false;
            this.state.contextMenuRecord = null;
        }
    }

    async onImportExcel() {
        // Kiểm tra trạng thái readonly (đã duyệt)
        if (this.state.isReadonly) {
            this.env.services.notification.add(
                "Bảng công đã được duyệt. Không thể import!",
                { type: "warning" }
            );
            return;
        }

        // Mở wizard import Excel
        if (!this.state.monthly_sheet_id) {
            this.env.services.notification.add(
                "Chưa có bảng chấm công tháng. Vui lòng lưu trước khi import!",
                { type: "warning" }
            );
            return;
        }

        await this.action.doAction(
            {
                type: "ir.actions.act_window",
                name: "Import Excel (Ma trận)",
                res_model: "hr.monthly.attendance.import.wizard",
                view_mode: "form",
                views: [[false, "form"]],
                target: "new",
                context: {
                    default_sheet_id: this.state.monthly_sheet_id,
                },
            },
            {
                // Callback khi wizard đóng
                onClose: async () => {
                    console.log("=== WIZARD ĐÓNG - RELOAD DATA ===");
                    this.state.loading = true;
                    await this.loadData(); // Reload để load imported data từ config
                    this.state.loading = false;
                },
            }
        );
    }

    onBackToMonthlySheet() {
        // Dùng window.history.back() để quay lại trang trước
        window.history.back();
    }

    getCellValue(record, day) {
        const field = `day_${String(day).padStart(2, "0")}`;
        return record[field] || "";
    }

    shouldShowCellValue(record, day) {
        // Kiểm tra xem có phải chủ nhật không
        const date = new Date(this.state.year, this.state.month - 1, day);
        const isSunday = date.getDay() === 0;

        // Nếu là chủ nhật và giá trị là X hoặc W hoặc rỗng thì không hiển thị
        if (isSunday) {
            const value = this.getCellValue(record, day);
            const normalizedValue = (value || "").trim().toUpperCase();

            // Chỉ ẩn nếu là X, W hoặc rỗng (nghỉ bình thường)
            if (!normalizedValue || normalizedValue === "X" || normalizedValue === "W") {
                return false;
            }
        }

        return true;
    }

    getCellClass(record, day) {
        const field = `day_${String(day).padStart(2, "0")}`;
        const rawValue = record[field] || "";

        if (!rawValue) return "cell-empty";

        // Phân loại theo code
        if (rawValue.includes("P")) return "cell-leave";
        if (rawValue.includes("KO")) return "cell-unpaid";
        if (rawValue.includes("OFF")) return "cell-off";

        // Nếu là X hoặc X/2 thì cell-work
        if (rawValue.includes("X")) return "cell-work";

        // Các giá trị khác (tên loại phép từ hr.leave) -> cell-leave
        return "cell-leave";
    }

    getWeekday(day) {
        const date = new Date(this.state.year, this.state.month - 1, day);
        const weekdays = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
        return weekdays[date.getDay()];
    }

    isWeekend(day) {
        const date = new Date(this.state.year, this.state.month - 1, day);
        return date.getDay() === 0 || date.getDay() === 6;
    }

    isSunday(day) {
        const date = new Date(this.state.year, this.state.month - 1, day);
        return date.getDay() === 0; // chỉ Chủ nhật
    }


    isSaturday(day) {
        const date = new Date(this.state.year, this.state.month - 1, day);
        return date.getDay() === 6;
    }

    onRowRightClick(event, record) {
        event.preventDefault();
        event.stopPropagation();

        this.state.contextMenuRecord = record;
        this.state.showContextMenu = true;
        this.state.contextMenuPosition = {
            top: event.pageY,
            left: event.pageX,
        };
    }

    async onDeleteEmployee() {
        if (!this.state.contextMenuRecord) return;

        if (!confirm(`Xóa dòng "${this.state.contextMenuRecord.employee_name}" khỏi Grid?`)) {
            this.state.showContextMenu = false;
            return;
        }

        // Xóa ngay trên server để tránh UI "xóa nhưng không lưu"
        this.state.loading = true;
        try {
            if (this.state.contextMenuRecord.id > 0) {
                await this.orm.unlink("hr.monthly.attendance.grid", [this.state.contextMenuRecord.id]);
            }
            await this.loadData();
            this.env.services.notification.add("Đã xóa dòng khỏi Grid.", { type: "success" });
        } catch (error) {
            console.error("Error deleting row:", error);
            this.env.services.notification.add(
                "Lỗi khi xóa dòng: " + (error.message || "Unknown error"),
                { type: "danger" }
            );
        }
        this.state.loading = false;

        this.state.showContextMenu = false;
        this.state.contextMenuRecord = null;
    }

    recalculateTotals(record) {
        // Tính lại totals cho record dựa trên các ngày đã nhập
        const codeToValue = {
            "P": 1.0, "P2": 0.5, "P/2": 0.5,
            "KO": 1.0, "KO2": 0.5, "KO/2": 0.5,
            "TS": 1.0, "TS2": 0.5, "TS/2": 0.5,
            "L": 1.0, "L2": 0.5, "L/2": 0.5,
            "H": 1.0, "H2": 0.5, "H/2": 0.5,
            "HY": 1.0, "HY2": 0.5, "HY/2": 0.5,
            "OFF": 0.0,
        };

        let worked = 0, leave = 0, unpaid = 0, maternity = 0;
        let holiday = 0, bereavement = 0, wedding = 0;

        this.state.days.forEach(day => {
            const field = `day_${String(day).padStart(2, "0")}`;
            const value = record[field] || "";
            const code = value.split(/[\s(]/)[0].trim().toUpperCase();

            if (!code || code === "OFF") return;

            const date = new Date(this.state.year, this.state.month - 1, day);
            const isSat = date.getDay() === 5;
            const isSun = date.getDay() === 6;

            if (code === "W" || code === "X") {
                if (isSun) worked += 0;
                else if (isSat) worked += 0.5;
                else worked += 1.0;
            } else if (code.startsWith("P")) {
                leave += codeToValue[code] || 1.0;
            } else if (code.startsWith("KO")) {
                unpaid += codeToValue[code] || 1.0;
            } else if (code.startsWith("TS")) {
                maternity += codeToValue[code] || 1.0;
            } else if (code.startsWith("L")) {
                holiday += codeToValue[code] || 1.0;
            } else if (code.startsWith("H") && !code.startsWith("HY")) {
                bereavement += codeToValue[code] || 1.0;
            } else if (code.startsWith("HY")) {
                wedding += codeToValue[code] || 1.0;
            }
        });

        record.worked_days = worked;
        record.paid_leave_days = leave;
        record.unpaid_leave_days = unpaid;
        record.maternity_days = maternity;
        record.holiday_days = holiday;
        record.bereavement_days = bereavement;
        record.wedding_days = wedding;
        record.total_paid_days = worked + leave + maternity + holiday + bereavement + wedding;
    }
}

MonthlyAttendanceGrid.template = "xxbrc_attendance_sheet.MonthlyAttendanceGrid";

// Register widget
registry.category("actions").add("monthly_attendance_grid", MonthlyAttendanceGrid);
