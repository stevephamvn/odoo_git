{
    'name': 'HR Overtime Custom',
    'version': '18.0',
    'summary': 'Module quản lý làm thêm giờ (OT) + báo cáo tổng hợp và tích hợp Payroll',
    'description': """
HR Overtime Custom
- Form nhập OT linh động (loại OT có thể quản lý từ master data / import)
- Quy trình phê duyệt: Draft -> Submitted -> Manager Approved -> Posted to Payroll
- Lưu chứng từ xác nhận (attachment)
- Export / báo cáo QWeb tổng hợp OT
""",
    'author': 'DUCPC',
    'category': 'Human Resources',
    'depends': ['base', 'hr', 'hr_work_support_rate', 'xxbrc_category'],
    'icon': '/xxbrc_hr_overtime_custom/static/description/icon.png',
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ot_types_data.xml',
        'data/payroll_period_data.xml',
        'data/ot_phim_data.xml',
        'data/ot_sport_data.xml',
        'views/hr_overtime_actions.xml',
        'views/hr_overtime_department_config_views.xml',
        'views/hr_overtime_views.xml',
        'views/hr_overtime_department_batch_views.xml',
        'views/hr_overtime_payment_voucher_views.xml',
        'report/ot_report_action.xml',
        'report/ot_report_templates.xml',
        'wizard/export_ot_wizard_views.xml',
        'wizard/export_ot_m_wizard_views.xml',
        'wizard/ot_summary_wizard_views.xml',
        'wizard/ot_summary_m_wizard_views.xml',
        'wizard/ot_import_wizard_actions.xml',
        'wizard/ot_import_wizard_views.xml',
        'views/hr_overtime_menus.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'xxbrc_hr_overtime_custom/static/src/scss/overtime_line_tree.scss',
            'xxbrc_hr_overtime_custom/static/src/scss/hr_overtime_list.scss',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
