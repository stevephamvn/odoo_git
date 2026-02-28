# -*- coding: utf-8 -*-
{
    'name': 'Báo cáo Hợp đồng Lao động',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Contracts',
    'summary': 'In hợp đồng lao động theo mẫu Word',
    'description': """
Báo cáo Hợp đồng Lao động
=========================
Module này dùng để:
- In các hợp đồng lao động theo mẫu Word (.docx)
- Tự động điền thông tin từ hệ thống vào template

Yêu cầu: pip install python-docx
    """,
    'author': 'XXBRC',
    'website': '',
    'depends': [
        'hr',
        'hr_contract',
        'xxbrc_hr_contract',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_salary_grade_views.xml',
        'views/hr_contract_report_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
