{
    'name': 'HR Pre-Tax Allowance',
    'version': '1.0',
    'summary': 'Quản lý lương thu trước thuế bao',
    'description': """
        Module này quản lý các khoản lương thu trước thuế bao theo khoảng thời gian:
        - THC (Tiền hỗ trợ công việc)
        - Internet (Phụ cấp Internet)
        - DV GTGT (Dịch vụ gia tăng truyền hình: VTS, VOD, DVB-T2, OTT..)
        
        Cấu hình áp dụng chung, hiệu lực từ ngày đến ngày.
    """,
    'author': 'Linh Hoang Kim',
    'category': 'Human Resources/Payroll',
    'depends': ['hr', 'om_hr_payroll', 'base'],
    'data': [
        'security/ir.model.access.csv',
        'views/pre_tax_allowance_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}