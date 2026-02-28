# -*- coding: utf-8 -*-
{
    'name': "XXBRC - Quản lý Tiền ăn giữa ca",
    'summary': """
        Quản lý và theo dõi tiền ăn giữa ca cho nhân viên theo tháng, năm và công ty.""",
    'description': """
        Module này cho phép nhập liệu và quản lý các khoản tiền ăn giữa ca.
        - Nhập liệu theo Tháng, Năm, Công ty
        - Theo dõi các chỉ số: Ngày cơm tiêu chuẩn, Ngày công thực tế, Ngày cơm
        - Quản lý tổng tiền ăn giữa ca
    """,
    'author': "Linh Hoang Kim",
    'category': 'Human Resources/Payroll',
    'version': '18.0.1.0.0',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'views/meal_allowance_views.xml',
        # 'views/assets.xml',  # ← XÓA HOẶC COMMENT dòng này
    ],
    
    # ← THÊM PHẦN NÀY cho Odoo 18
    'assets': {
        'web.assets_backend': [
            'xxbrc_meal_allowance/static/src/css/meal_allowance.css',
        ],
    },
    
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}