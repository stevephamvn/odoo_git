{
    'name': 'Tỷ lệ năng suất công ty',
    'version': '1.0',
    'summary': 'Quản lý tỷ lệ năng suất hàng tháng của công ty',
    'author': 'Linh Hoang Kim', # 
    
    'depends': [
        'hr'  # Phụ thuộc vào 'hr' để lấy menu Cấu hình và nhóm bảo mật
    ],
    
    'data': [
        'security/ir.model.access.csv',
        'views/company_productivity_views.xml',
    ],
    
    'installable': True,
    'application': True, # Đặt là True để dễ tìm thấy trong danh sách Apps
    'auto_install': False,
}