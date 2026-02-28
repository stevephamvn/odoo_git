# -*- coding: utf-8 -*-
{
    'name': 'HR Payslip Batch Generator',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Batch create and compute payslips for multiple employees',
    'description': """
        HR Payslip Batch Generator
        ===========================
        
        Features:
        ---------
        * Batch create payslips for multiple employees
        * Auto-compute payslips after creation
        * Filter by company, structure, and date range
        * Select specific employees or generate for all
        * Support for multi-company environment
        
        Usage:
        ------
        1. Go to Payroll > Generate Payslips (Batch)
        2. Select company, structure, and period
        3. Optionally select specific employees
        4. Choose whether to auto-compute
        5. Click "Generate Payslips"
    """,
    'author': 'Linh Hoang Kim',
    'website': 'https://brightcloud.com.vn',
    'depends': [
        'om_hr_payroll',
        'hr_contract',
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizards/hr_payslip_batch_generate_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}