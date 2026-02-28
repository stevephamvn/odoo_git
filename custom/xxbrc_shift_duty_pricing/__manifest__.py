# -*- coding: utf-8 -*-
{
    'name': 'Shift Duty Pricing Management',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý đơn giá ca trực',
    'description': """
        Quản lý đơn giá ca trực
        ========================
        * Quản lý đơn giá theo ca trực
        * Hỗ trợ 4 loại ca: Ca tối 17h-21h, Ca ngày CN, Ca tối 21h-7h30, Ca tối 17h-7h
        * Quản lý đơn giá phụ cấp xăng xe và đơn giá trực
        * Theo dõi theo công ty và thời gian hiệu lực
    """,
    'author': 'Linh Hoang Kim',
    'depends': ['base', 'hr'],
    'data': [
        'security/ir.model.access.csv',
        'views/shift_duty_pricing_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'xxbrc_shift_duty_pricing/static/src/css/shift_duty_pricing.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
