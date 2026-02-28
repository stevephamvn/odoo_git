# -*- coding: utf-8 -*-
{
    'name': 'OM Payroll Attendance Link (Custom)',
    'version': '18.0.3.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Tính OT từ attendance, tách Structure cho lương OT, chi tiết từng ngày.',
    'description': """
        Module tính lương làm thêm giờ từ dữ liệu chấm công:
        
        Tính năng:
        - Tự động lấy dữ liệu chấm công từ hr_attendance
        - Phân loại OT: Ngày thường (150%), Ngày nghỉ (200%), Ngày lễ (300%)
        - Structure "Lương làm thêm giờ" riêng để tách phiếu lương OT
        - Tab "Chi tiết chấm công": Xem attendance từng ngày
        - Tab "Chi tiết tính lương": Phân tích lương theo ngày
        
        Cách dùng:
        1. Tạo Payslip Batch cho lương chính (Structure mặc định)
        2. Tạo Payslip Batch riêng cho OT:
           - Chọn Structure = "Lương làm thêm giờ"
           - Compute → tự động tính OT
        3. Xem chi tiết trong 2 tabs mới
    """,
    'author': 'Linh Hoang Kim',  
    
    'depends': [
        'om_hr_payroll',
        'hr_attendance',
    ],
    
    'data': [
        # Security
        'security/ir.model.access.csv',
        
        # Data
        'data/hr_work_entry_type_data.xml',
        'data/hr_payroll_structure_overtime.xml',
        
        
        # Views
        'views/hr_payslip_detail_views.xml',
    ],
    
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}