# -*- coding: utf-8 -*-
{
    'name': 'Shift Duty Payroll',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Bảng lương - Phụ cấp trực ca',
    'description': """
        Bảng lương - Phụ cấp trực ca
        =============================
        * Quản lý bảng lương phụ cấp trực ca theo kỳ
        * Tính toán tự động lương trực và phụ cấp xăng xe
        * Hỗ trợ import từ Excel
        * Tổng hợp chi tiết theo nhân viên và toàn bộ
    """,
    'author': 'Linh Hoang Kim',
    'depends': ['base', 'hr', 'mail', 'xxbrc_shift_duty_pricing'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/import_shift_payroll_wizard_views.xml',
        'wizard/export_shift_payroll_wizard_views.xml',
        'views/shift_duty_payroll_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}