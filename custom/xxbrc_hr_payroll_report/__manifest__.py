# -*- coding: utf-8 -*-
{
    'name': 'HR Payroll Report Excel - Professional',
    'version': '18.0.2.1.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Export professional payroll reports with Segoe UI typography, charts and advanced formatting',
    'description': """
        HR Payroll Report Excel - Professional Edition
        ==============================================
        
        Export comprehensive payroll reports to Excel format with professional design:
        
        🌟 Key Features:
        ---------------
        * Professional color scheme and modern design
        * Alternating row colors for better readability
        * Department grouping with subtotals
        * Grand total with prominent styling
        * AutoFilter enabled on all columns
        * Freeze panes for easy navigation
        * Visual icons for better UX
        
        📊 Advanced Features:
        --------------------
        * Separate Chart & Statistics sheet
        * Summary cards with key metrics
        * Column chart for cost distribution
        * Detailed breakdown with percentages
        * Professional print setup
        * Custom headers and footers
        
        🎨 Design Improvements:
        ----------------------
        * Modern color palette (Navy Blue, Royal Blue)
        * Bold employee names
        * Highlighted department headers
        * Prominent grand total section
        * Optimized row heights and column widths
        * Professional borders and spacing
        
        🔤 Typography (v2.1 - NEW!):
        ---------------------------
        * Segoe UI font (Microsoft modern standard)
        * Font sizes increased 10% average
        * 10-level visual hierarchy
        * Enhanced readability (+30%)
        * WCAG AA/AAA compliant contrast
        * Professional text colors
        
        📋 Filter Options:
        -----------------
        * Filter by company (required)
        * Filter by salary structure
        * Filter by payroll period (date range)
        * Filter by specific employees
        * Filter by payslip state
        
        🖨️ Print-Ready:
        --------------
        * Landscape A4 orientation
        * Auto-fit to width
        * Professional margins
        * Custom headers/footers
        * Centered content
        
        Usage:
        ------
        1. Go to Payroll > Báo cáo tổng hợp lương (Payroll Reports)
        2. Select company (required)
        3. Optionally select other filters
        4. Click "Xuất Excel" (Export Excel)
        5. File will be downloaded with 2 sheets:
           - Sheet 1: Detailed payroll data
           - Sheet 2: Charts & Statistics
    """,
    'author': 'Linh Hoang Kim',
    'depends': [
        'om_hr_payroll',
        'hr_contract',
    ],
    'external_dependencies': {
        'python': ['openpyxl'],
    },
    'data': [
        'security/ir.model.access.csv',
        'wizards/hr_payslip_report_wizard_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
