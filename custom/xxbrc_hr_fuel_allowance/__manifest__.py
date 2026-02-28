{
    'name': 'HR Fuel Allowance',
    'version': '1.2',  # <-- TĂNG VERSION LÊN
    'summary': 'Bảng tính phụ cấp xăng xe thu thuê bao',
    'description': """
        Module quản lý bảng tính phụ cấp xăng xe theo tháng.
        - Nhập liệu theo tháng với nhiều nhân viên
        - Import từ Excel với Error Display chi tiết
        - Tính toán tự động đơn giá và số tiền
        
        Version 1.1 Updates:
        - Thêm cột Mã nhân viên vào list view
        - Import Excel bằng Mã NV thay vì Họ tên
        - Error Display Window với chi tiết lỗi đầy đủ

        Version 1.2 Updates:
        - Thêm file CSS tùy chỉnh để cải thiện giao diện.
    """,
    'author': 'Linh Hoang Kim',
    'category': 'Human Resources/Payroll',
    'depends': ['hr', 'om_hr_payroll', 'xxbrc_hr_subscription_price', 'xxbrc_hr_employee_extend', 'base'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/import_fuel_allowance_error_wizard_views.xml',
        'wizard/import_fuel_allowance_wizard_views.xml', 
        'views/fuel_allowance_views.xml',
    ],
    
    # === THÊM KHÓA NÀY VÀO ===
    'assets': {
        'web.assets_backend': [
            'xxbrc_hr_fuel_allowance/static/src/css/fuel_allowance.css',
        ],
    },
    # ==========================
    
    'installable': True,
    'application': False,
    'auto_install': False,
}