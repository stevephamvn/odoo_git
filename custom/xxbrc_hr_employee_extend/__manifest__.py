{
    'name': 'Mở rộng tính năng module Nhân viên',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Thêm trường Mã Nhân Viên (x_manhanvien) vào form Nhân viên.',
    'author': 'Linh Hoang Kim',
    'depends': [
        'hr', # Bắt buộc phải phụ thuộc vào module 'hr'
    ],
    'data': [
        'views/hr_employee_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}