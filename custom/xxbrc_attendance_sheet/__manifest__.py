{
    "name": "Monthly Attendance Sheet",
    "version": "1.0",
    "summary": "Bảng chấm công tháng phục vụ tính lương",
    "description": """
        Bảng chấm công tháng cho nhân viên
        - Import / Export Excel dạng ma trận (giống file thực tế)
        - Chuẩn hoá dữ liệu ngày công theo mã (X, P, P2, KO, KO2…)
        - Load trực tiếp từ hr.attendance (module chuẩn Odoo)
        - Chuẩn bị dữ liệu cho tính lương
    """,
    "author": "Your Name",
    "depends": [
        "hr",
        "hr_attendance",
        "mail",
        "xxbrc_hr_employee_extend",
    ],
    "data": [
        "security/ir.model.access.csv",

        "views/hr_daily_attendance_views.xml",  # Tạm giữ để upgrade, sẽ xóa sau
        "views/hr_monthly_attendance_import_wizard_views.xml",
        "views/hr_monthly_attendance_add_employee_wizard_views.xml",
        "views/hr_monthly_attendance_views.xml",
        "views/hr_monthly_attendance_grid_views.xml",

    ],
    "assets": {
        "web.assets_backend": [
            "xxbrc_attendance_sheet/static/src/js/monthly_attendance_grid.js",
            "xxbrc_attendance_sheet/static/src/xml/monthly_attendance_grid.xml",
            "xxbrc_attendance_sheet/static/src/css/monthly_attendance_grid.css",
        ],
    },
    "installable": True,
    "application": False,
}
