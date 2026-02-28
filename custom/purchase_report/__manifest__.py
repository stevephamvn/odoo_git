{
    'name': 'Báo Cáo Mua Hàng Custom',
    'version': '1.0',
    'summary': 'Thêm báo cáo PDF tùy chỉnh cho đơn mua hàng.',
    'author': 'Linh Hoang Kim',
    'category': 'Purchases',

    # Module này cần "purchase" để chạy (vì ta lấy model purchase.order)
    'depends': ['purchase'],

    # Các file XML sẽ được tải
    # (Chúng ta sẽ tạo các file này ở bước tiếp theo)
    'data': [
        'report/report_actions.xml',
        'report/report_templates.xml',
    ],

    'installable': True,
    'application': False,
    'auto_install': False,
}