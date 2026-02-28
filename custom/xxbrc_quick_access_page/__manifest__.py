# -*- coding: utf-8 -*-
{
    "name": "HR & Payroll Quick Access (Enterprise Dashboard)",
    "summary": "Enterprise-style dashboard for quick access to HR/Payroll menus.",
    "version": "18.0.1.1.0",
    "category": "Human Resources",
    "license": "LGPL-3",
    "depends": ["web", "hr", "hr_contract"],
    "data": [
        "security/ir.model.access.csv",
        "views/hr_dashboard_card_views.xml",
        "views/hr_payroll_quick_access.xml",
        "data/hr_dashboard_card_data.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "xxbrc_quick_access_page/static/src/js/hr_payroll_dashboard.js",
            "xxbrc_quick_access_page/static/src/xml/hr_payroll_dashboard.xml",
            "xxbrc_quick_access_page/static/src/scss/hr_payroll_dashboard.scss",
        ],
    },
    "application": True,
    "installable": True,
}
