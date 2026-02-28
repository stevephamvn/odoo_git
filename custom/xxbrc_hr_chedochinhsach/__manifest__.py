# -*- coding: utf-8 -*-
{
    'name': 'Quản lý Chế độ Chính sách',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý chế độ chính sách thai sản, ốm đau, hiếu hỷ',
    'description': """
        Module Quản lý chế độ chính sách áp dụng cho thai sản, ốm đau, hiếu hỷ
        =====================================================================
        
        Tính năng:
        - Danh mục chính sách chế độ (thời gian áp dụng, loại chế độ, chức vụ, giá trị)
        - Tạo phiếu Chính sách chế độ của nhân viên
        - Báo cáo theo dõi lịch sử chế độ chính sách
        - Lọc, xem, trích xuất, in danh sách từng loại chế độ
        - Lưu các file hồ sơ liên quan
    """,
    'author': 'XXBRC',
    'website': '',
    'depends': ['hr', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_policy_category_views.xml',
        'views/hr_employee_policy_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
