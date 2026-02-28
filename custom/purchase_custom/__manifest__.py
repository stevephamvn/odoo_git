# -*- coding: utf-8 -*-
{
    'name': "Tùy chỉnh Đơn Mua Hàng",
    'summary': "Thêm cột Ghi chú dòng vào PO",
    'version': '1.0',
    'author': "Linh Hoang Kim",
    'category': 'Purchases',
    
    # Rất quan trọng: Module của bạn phụ thuộc vào 'purchase'
    'depends': ['purchase'],
    
    # Nạp file XML và file security (nếu có)
    'data': [
        'security/ir.model.access.csv', 
        'views/purchase_order_view.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}