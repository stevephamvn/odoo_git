{
    'name': 'Báo cáo Lương Tổng hợp',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Xem tổng hợp lương Thuê bao, Lắp đặt, và Bảo trì theo nhân viên và tháng.',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'om_hr_payroll',
        'xxbrc_hr_employee_extend',
        'xxbrc_hr_subscription_salary', # Lương Thuê Bao
        'xxbrc_hr_installation_salary', # Lương Lắp Đặt
        'xxbrc_hr_maintenance_salary', # Lương Bảo Trì
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/salary_report_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'xxbrc_hr_salary_report/static/src/css/salary_report.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
