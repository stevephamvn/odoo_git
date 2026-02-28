# -*- coding: utf-8 -*-
{
    'name': "Hóa đơn Tùy chỉnh (Header/Lines)",
    'version': '1.0',
    'summary': 'Tạo form nhập liệu có Header và Lines (One2many)',
    'author': 'Linh Hoang Kim',
    'depends': [
        'base',
        'contacts',   # Dùng res.partner (Khách hàng)
        'product',    # Dùng product.product (Sản phẩm)
    ],

    'data': [
        'data/custom_invoice_sequence.xml',
        'security/ir.model.access.csv',
        'views/custom_invoice_views.xml',
        'wizard/unpost_confirm_wizard_views.xml',
    ],
    
    'installable': True,
    'application': True,
    'auto_install': False,
}
