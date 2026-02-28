{
    "name": "XXBRC HR Decision Management",
    "summary": "Quản lý các quyết định liên quan đến nhân sự và phòng ban",
    "version": "18.0.1.0.0",
    "category": "Human Resources",
    "author": "DUCPC",
    "license": "LGPL-3",
    "depends": ["hr"],
    "data": [
        "security/ir.model.access.csv",
        "data/sequence_data.xml",
        "data/decision_type_data.xml",
        "views/hr_decision_views.xml",
        "views/hr_decision_menus.xml",
        "views/hr_job_views.xml",
        "views/hr_employee_views.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "xxbrc_hr_decision/static/src/css/decision_attachment.css",
        ],
    },
    "application": True,
    "installable": True,
}
