{
    'name': 'My Custom HR Fields',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Add new identification fields to employee form',
    'author': 'DUCPC',
    'depends': [
        'hr',  # Rất quan trọng, vì bạn kế thừa module này
        'xxbrc_category',  # Cần để dùng model xxbrc.category.detail
        'hr_employee_updation',
        'hr_gamification',
        'xxbrc_hr_contract',  # Cần để override so_nguoi_phu_thuoc
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        # 'data/hr_employee_relation_data.xml',  # Không cần vì dùng Selection field
        'views/hr_employee_tab_general.xml',
        'views/hr_employee_tab_other_layout.xml',
        'views/res_address_views.xml',
        'views/hr_employee_view.xml', # Khai báo file view
        'views/hr_department_views.xml',
        'views/bank_views.xml',
        'views/hr_report_wizard_views.xml',
        'views/hr_dashboard_views.xml',
        'data/bank_data.xml',
        'report/hr_employee_cv_templates.xml',
        'report/hr_other_report_templates.xml',
        'views/hr_employee_tab_general_layout.xml',
        'views/hr_employee_tab_work_layout.xml',
        'views/res_partner_bank_views.xml',
        'views/res_partner_bank_branch_inherit.xml',
        'views/hr_employee_hide_updation_family.xml',  # Ẩn family từ module gốc
        'views/hr_employee_dependent_views.xml',
        'wizard/hr_children_report_wizard_views.xml',
        'wizard/hr_dependent_report_wizard_views.xml',
        'wizard/hr_employee_import_template_wizard_views.xml',
        'wizard/hr_employee_import_wizard_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'my_custom_hr/static/src/js/selection_placeholder.js',
            'my_custom_hr/static/src/scss/hr_employee_form.css',
            'my_custom_hr/static/src/scss/hr_grid_bordered.css',
        ],
    },
    'external_dependencies': {
        'python': ['xlsxwriter', 'python-docx', 'openpyxl'],
    },
    'installable': True,
    'application': True,
}