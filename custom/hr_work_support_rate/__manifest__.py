{
    'name': 'HR Work Support Rate',
    'version': '1.0',
    'summary': 'Quản lý tỷ lệ hoàn thành công việc cho nhân viên',
    'description': """
        Module này thêm một form mới để cấu hình tỷ lệ hoàn thành công việc trực tiếp
        và tính toán tỷ lệ hoàn thành ngày phép cho nhân viên theo từng kỳ.
    """,
    'author': 'Linh Hoang Kim',
    'category': 'Human Resources',
    'depends': ['hr', 'om_hr_payroll', 'base'],  # Thêm om_hr_payroll dependency
    'data': [
        'security/ir.model.access.csv',
        'views/work_support_rate_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}