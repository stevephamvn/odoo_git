# -*- coding: utf-8 -*-
{
    'name': 'XXBRC BHXH Report',
    'version': '18.0.1.0.0',
    'summary': 'Báo cáo chi tiết trích nộp BHXH, BHYT, BHTN (Mẫu CN6)',
    'category': 'Human Resources/Payroll',
    'author': 'Linh Hoang Kim',
    'depends': ['base', 'hr', 'hr_contract', 'om_hr_payroll'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/bhxh_wizard_view.xml',
    ],
    'external_dependencies': {
        'python': ['xlsxwriter'],
    },
    'installable': True,
    'application': False,
}
