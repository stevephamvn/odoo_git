{
    'name': 'Đơn giá lắp đặt',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Quản lý bảng đơn giá lắp đặt cho nhân viên',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'base',
        'om_hr_payroll', # Phụ thuộc vào module Payroll để lấy menu gốc
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/installation_price_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}