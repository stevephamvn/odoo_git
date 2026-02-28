{
    'name': 'Bảng tính lương Lắp đặt',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Quản lý bảng tính lương lắp đặt cho nhân viên',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'hr',
        'om_hr_payroll', # Menu gốc
        'xxbrc_hr_installation_price', # Để tra cứu đơn giá
        'xxbrc_hr_employee_extend', 
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/import_installation_salary_views.xml', # Tải wizard trước
        'views/installation_salary_views.xml', # Tải view chính sau
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}