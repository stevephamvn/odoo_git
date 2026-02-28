{
    'name': 'Quỹ lương tháng Bảo trì (CC-KS)',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Quản lý quỹ lương khoán bảo trì (BT) và CC-KS hàng tháng',
    'author': 'Linh Hoang Kim',
    'website': '',
    'depends': [
        'hr',
        'om_hr_payroll', # Phụ thuộc để lấy menu "Bảng lương"
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/import_maintenance_fund_views.xml', # Tải wizard trước
        'views/maintenance_fund_views.xml', # Tải view chính sau
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}