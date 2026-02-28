{
    'name': 'HR Department Extension - Decision History',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Manage department decision history',
    'author': 'DUCPC',
    'depends': [
        'hr',  # Base HR module
        'my_custom_hr',  # Custom HR module
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_department_decision_views.xml',
        'views/hr_department_views.xml',
        'views/hr_staffing_plan_views.xml',
    ],
    'installable': True,
    'application': False,
}
