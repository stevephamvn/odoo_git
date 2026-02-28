{
    'name': 'Quản lý Hệ số CV & KSP',
    'version': '1.0',
    'summary': 'Quản lý Hệ số CV và KSP theo Vị trí Công việc và Công ty', # Cập nhật
    'author': 'Linh Hoang Kim',
    
    'depends': [
        'hr' 
    ],
    
    'data': [
        'security/ir.model.access.csv',
        'views/hr_coefficient_views.xml',
    ],
    
    'installable': True,
    'application': True,
    'auto_install': False,
}