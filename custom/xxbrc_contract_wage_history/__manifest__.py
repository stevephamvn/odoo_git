# -*- coding: utf-8 -*-
{
    'name': 'XXBRC Contract Wage History',
    'version': '18.0.1.0.0',
    'summary': 'Quản lý lịch sử thay đổi lương và cập nhật lương qua Wizard',
    'category': 'Human Resources/Contracts',
    'author': 'Linh Hoang Kim',
    'depends': ['hr_contract'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_contract_views.xml',
        'wizard/wage_update_wizard.xml',
        
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}