# -*- coding: utf-8 -*-
{
    'name': 'HR Installation Bonus Calculation',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý chi phí lắp đặt tăng cường',
    'description': """
        Module tính toán chi phí lắp đặt tăng cường cho nhân viên
        - Quản lý theo khu vực và đội tiếp thị
        - Tự động tính hệ số và tiền lương
    """,
    'author': 'Linh Hoang Kim',
    'depends': ['base', 'hr'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/hr_installation_bonus_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
