{
    'name': 'Bảng tính lương khoán thuê bao',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý bảng tính lương khoán thuê bao theo tháng',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'hr',
        'xxbrc_hr_subscription_price', 
        'xxbrc_hr_employee_extend', # <-- THÊM DÒNG NÀY
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/import_subscription_salary_wizard_views.xml', # Tải wizard trước
        'views/subscription_salary_views.xml', # Tải view chính sau
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}