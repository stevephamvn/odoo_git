{
    'name': 'Bảng tính lương khoán Bảo trì',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Quản lý bảng tính lương khoán bảo trì (BT) và CC-KS hàng tháng',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'hr',
        'om_hr_payroll',
        'hr_contract',
        'xxbrc_hr_employee_extend',
        'xxbrc_hr_maintenance_fund',
        'hr_attendance', # <-- THÊM DÒNG NÀY
        'hr_holidays', # <-- THÊM DÒNG NÀY
    ],
    'data': [
        'security/ir.model.access.csv',
        # 'views/hr_contract_views.xml', # Đã xóa ở bước trước
        'views/import_maintenance_salary_views.xml',
        'views/maintenance_salary_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}