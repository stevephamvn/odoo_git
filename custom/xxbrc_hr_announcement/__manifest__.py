# -*- coding: utf-8 -*-
{
    'name': 'Quản lý Thi đua - Khen thưởng',
    'version': '1.0',
    'summary': 'Quản lý thông báo, tờ trình và quyết định khen thưởng',
    'description': """
        Module mở rộng giúp quản lý:
        - Thông báo nội bộ (Announcement).
        - Hồ sơ thi đua khen thưởng.
        - Lưu trữ tờ trình, quyết định, và báo cáo thành tích.
    """,
    'category': 'Human Resources',
    'author': 'Your Name',
    'depends': ['hr_reward_warning'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_announcement_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}