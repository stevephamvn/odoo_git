{
    'name': 'HR Subscription Price',
    'version': '1.0',
    'summary': 'Đơn giá trợ cấp thuê bao',
    'description': """
        Module quản lý đơn giá trợ cấp thuê bao theo công ty và thời gian hiệu lực.
        Bảng giá theo tỷ lệ % số hộ với các khoản: THC, NET, KTS, Xăng.
    """,
    'author': 'Linh Hoang Kim',
    'category': 'Human Resources/Payroll',
    'depends': ['hr', 'om_hr_payroll', 'base'],
    'data': [
        'security/ir.model.access.csv',
        'views/subscription_price_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}