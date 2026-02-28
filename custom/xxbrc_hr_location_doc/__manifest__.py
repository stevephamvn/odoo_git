# -*- coding: utf-8 -*-
{
    "name": "XXBRC HR Document Location",
    "summary": "Quản lý vị trí hồ sơ tài liệu nhân sự",
    "description": """
        Module quản lý vị trí lưu trữ hồ sơ tài liệu của nhân viên.
        - Quản lý vị trí lưu trữ theo công ty, phòng ban, nhân viên
        - Theo dõi số lượng hồ sơ tại mỗi vị trí
    """,
    "version": "18.0.1.0.0",
    "category": "Human Resources",
    "author": "XXBRC",
    "license": "LGPL-3",
    "depends": ["hr", "xxbrc_category"],
    "data": [
        "security/ir.model.access.csv",
        "views/hr_location_doc_views.xml",
        "views/hr_employee_views.xml",
    ],
    "application": False,
    "installable": True,
}
