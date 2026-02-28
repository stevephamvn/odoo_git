# -*- coding: utf-8 -*-
{
    'name': 'Báo cáo Thống kê Chi tiết HĐLĐ',
    'version': '18.0.1.0.1',
    'category': 'Human Resources',
    'summary': 'Báo cáo thâm niên công tác và thống kê chi tiết hợp đồng lao động',
    'description': """
Báo cáo Thống kê Chi tiết HĐLĐ
==============================
Module này tạo thêm trong Nhân sự menu Báo cáo Thống kê Chi tiết HĐLĐ:
- Báo cáo Thâm niên công tác
- Báo cáo Thống kê theo Chức danh
- Xuất Excel với các trường: Mã bộ phận, Tên bộ phận, Mã nhân viên, Họ tên, 
  Chức danh, Giới tính, Ngày sinh, Bằng cấp chuyên môn, Ghi chú
    """,
    'author': 'XXBRC',
    'website': '',
    'depends': [
        'hr',
        'hr_contract',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_seniority_report_views.xml',
        'wizard/hr_seniority_report_wizard_views.xml',
        'wizard/hr_job_position_report_wizard_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
