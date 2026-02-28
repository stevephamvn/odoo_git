{
    'name': 'Bảng tính lương theo ngày công',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Tạo một bảng tính tùy chỉnh để tính lương theo ngày công thực tế',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'hr',
        'om_hr_payroll', # Hoặc 'hr_payroll'
        'hr_contract',
        'hr_holidays',
        'hr_attendance',
        'xxbrc_hr_employee_extend' ,
         'hr_work_support_rate', # <-- Phụ thuộc quan trọng vì bạn dùng hr.attendance
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/payroll_worksheet_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}