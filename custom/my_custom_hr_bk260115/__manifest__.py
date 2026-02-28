{
    'name': 'My Custom HR Fields',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Add new identification fields to employee form',
    'author': 'DUCPC',
    'depends': [
        'hr',  # Rất quan trọng, vì bạn kế thừa module này
        'xxbrc_category',  # Cần để dùng model xxbrc.category.detail
        'hr_employee_updation',
        'hr_gamification',
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/res_address_views.xml',
        'views/hr_employee_view.xml', # Khai báo file view
        'views/hr_department_views.xml',
        'views/bank_views.xml',
        'views/hr_report_wizard_views.xml',
        'views/hr_dashboard_views.xml',
        'data/bank_data.xml',
        'report/hr_employee_cv_templates.xml',
        'report/hr_other_report_templates.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'my_custom_hr/static/src/js/selection_placeholder.js',
        ],
    },
    'external_dependencies': {
        'python': ['xlsxwriter', 'python-docx'],
    },
    'installable': True,
    'application': True,
}