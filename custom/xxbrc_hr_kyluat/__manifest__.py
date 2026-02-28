# -*- coding: utf-8 -*-
{
    "name": "XXBRC HR Kỷ luật",
    "summary": "Quản lý quyết định kỷ luật nhân sự",
    "description": """
        Module quản lý quyết định kỷ luật:
        - Tạo quyết định kỷ luật cho cá nhân hoặc tập thể
        - Đính kèm bản scan quyết định
        - Theo dõi lịch sử kỷ luật của nhân viên
    """,
    "version": "18.0.1.0.0",
    "category": "Human Resources",
    "author": "XXBRC",
    "license": "LGPL-3",
    "depends": ["hr", "xxbrc_hr_decision"],
    "data": [
        "security/ir.model.access.csv",
        "data/sequence_data.xml",
        "data/discipline_type_data.xml",
        "views/hr_discipline_views.xml",
        "views/hr_employee_views.xml",
    ],
    "application": False,
    "installable": True,
}
