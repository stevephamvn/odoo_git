{
    'name': 'My Custom HR Fields',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Add new identification fields to employee form',
    'author': 'Linh Hoang Kim',
    'depends': [
        'hr',  # Rất quan trọng, vì bạn kế thừa module này
        'xxbrc_category',  # Cần để dùng model xxbrc.category.detail
        'hr_employee_updation',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/res_address_views.xml',
        'views/hr_employee_view.xml', # Khai báo file view
    ],
    'assets': {
        'web.assets_backend': [
            'my_custom_hr/static/src/js/selection_placeholder.js',
        ],
    },
    'installable': True,
    'application': True,
}