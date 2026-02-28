Cấu trúc thư mục module
Bạn hãy tạo thư mục và các file theo cấu trúc sau:

Plaintext
xxbrc_bhxh_report/
├── __init__.py
├── __manifest__.py
├── reports/
│   ├── __init__.py
│   └── report_bhxh_xlsx.py
├── wizard/
│   ├── __init__.py
│   ├── bhxh_wizard.py
│   └── bhxh_wizard_view.xml
└── views/
    └── report_action.xml
1. File __manifest__.py
Khai báo module và các phụ thuộc. Lưu ý module này cần om_hr_payroll (theo yêu cầu menu của bạn) và report_xlsx.

Python
# -*- coding: utf-8 -*-
{
    'name': 'XXBRC BHXH Report',
    'version': '18.0.1.0.0',
    'summary': 'Báo cáo chi tiết trích nộp BHXH, BHYT, BHTN (Mẫu CN6)',
    'category': 'Human Resources/Payroll',
    'author': 'Your Name',
    'depends': ['base', 'hr', 'hr_contract', 'om_hr_payroll', 'report_xlsx'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/bhxh_wizard_view.xml',
        'views/report_action.xml',
    ],
    'installable': True,
    'application': False,
}
2. File __init__.py (Root)
Python
from . import wizard
from . import reports
3. Phân hệ Wizard (Hộp thoại chọn tháng/năm)
File wizard/__init__.py

Python
from . import bhxh_wizard
File wizard/bhxh_wizard.py Chúng ta cần một bảng tạm để người dùng chọn tháng và năm muốn xuất báo cáo.

Python
from odoo import fields, models, _
from datetime import date

class BhxhReportWizard(models.TransientModel):
    _name = 'xxbrc.bhxh.report.wizard'
    _description = 'Wizard xuất báo cáo BHXH'

    date_from = fields.Date(string='Từ ngày', required=True, default=lambda self: fields.Date.today().replace(day=1))
    date_to = fields.Date(string='Đến ngày', required=True, default=fields.Date.today())
    company_id = fields.Many2one('res.company', string='Công ty', default=lambda self: self.env.company)

    def action_print_excel(self):
        self.ensure_one()
        # Gọi action report xlsx
        return self.env.ref('xxbrc_bhxh_report.action_report_bhxh_xlsx').report_action(self)
File wizard/bhxh_wizard_view.xml Giao diện popup chọn ngày.

XML
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_xxbrc_bhxh_wizard_form" model="ir.ui.view">
        <field name="name">xxbrc.bhxh.report.wizard.form</field>
        <field name="model">xxbrc.bhxh.report.wizard</field>
        <field name="arch" type="xml">
            <form string="Xuất báo cáo BHXH">
                <group>
                    <group>
                        <field name="date_from"/>
                        <field name="date_to"/>
                    </group>
                    <group>
                        <field name="company_id" invisible="1"/>
                    </group>
                </group>
                <footer>
                    <button name="action_print_excel" string="Xuất Excel" type="object" class="btn-primary"/>
                    <button string="Hủy" class="btn-secondary" special="cancel"/>
                </footer>
            </form>
        </field>
    </record>

    <record id="action_xxbrc_bhxh_wizard" model="ir.actions.act_window">
        <field name="name">Báo cáo trích nộp BHXH</field>
        <field name="res_model">xxbrc.bhxh.report.wizard</field>
        <field name="view_mode">form</field>
        <field name="target">new</field>
    </record>

    <menuitem id="menu_xxbrc_bhxh_report"
              name="Báo cáo BHXH (CN6)"
              parent="om_hr_payroll.menu_hr_payroll_root"
              action="action_xxbrc_bhxh_wizard"
              sequence="50"/>
</odoo>
4. Phân hệ Report (Xử lý Excel)
Đây là phần quan trọng nhất để map dữ liệu theo yêu cầu của bạn.

File reports/__init__.py

Python
from . import report_bhxh_xlsx
File reports/report_bhxh_xlsx.py

Python
from odoo import models
import logging

_logger = logging.getLogger(__name__)

class BhxhReportXlsx(models.AbstractModel):
    _name = 'report.xxbrc_bhxh_report.bhxh_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Báo cáo BHXH Excel'

    def generate_xlsx_report(self, workbook, data, wizard):
        # 1. Chuẩn bị định dạng (Styles)
        sheet = workbook.add_worksheet('CN6-TPHCM')
        
        # Định dạng tiêu đề lớn
        f_title = workbook.add_format({'bold': True, 'align': 'center', 'font_size': 12, 'text_wrap': True})
        f_header = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#D3D3D3', 'text_wrap': True})
        
        # Định dạng dữ liệu
        f_data_center = workbook.add_format({'align': 'center', 'border': 1, 'valign': 'vcenter'})
        f_data_left = workbook.add_format({'align': 'left', 'border': 1, 'valign': 'vcenter'})
        f_number = workbook.add_format({'num_format': '#,##0', 'border': 1, 'align': 'right', 'valign': 'vcenter'})
        f_date = workbook.add_format({'num_format': 'dd/mm/yyyy', 'border': 1, 'align': 'center', 'valign': 'vcenter'})

        # 2. Thiết lập Header (Mô phỏng mẫu Sheet CN6-TPHCM)
        sheet.set_column('A:A', 5)   # STT
        sheet.set_column('B:B', 25)  # Họ tên
        sheet.set_column('C:C', 15)  # Số sổ
        sheet.set_column('D:D', 5)   # Nữ
        sheet.set_column('E:E', 12)  # Ngày sinh
        sheet.set_column('F:F', 15)  # Tiền lương

        # Tiêu đề Công ty
        sheet.merge_range('A1:F1', "CTY TNHH TRUYỀN HÌNH CÁP SAIGONTOURIST - CHI NHÁNH 6", f_title)
        sheet.merge_range('A3:F3', f"BẢNG CHI TIẾT TRÍCH NỘP BHXH THÁNG {wizard.date_from.month}/{wizard.date_from.year}", f_title)

        # Dòng Header bảng (Bắt đầu từ dòng 6)
        row = 5
        # Merge các ô tiêu đề phức tạp
        sheet.merge_range(row, 0, row+1, 0, 'STT', f_header)
        sheet.merge_range(row, 1, row+1, 1, 'Họ và tên', f_header)
        sheet.merge_range(row, 2, row+1, 2, 'Số sổ BHXH', f_header)
        sheet.merge_range(row, 3, row+1, 3, 'Nữ (X)', f_header)
        sheet.merge_range(row, 4, row+1, 4, 'Ngày Sinh', f_header)
        sheet.merge_range(row, 5, row+1, 5, 'Tiền lương\nBHXH', f_header)
        
        # Các cột tính toán (BHXH, BHYT, BHTN...)
        # Lưu ý: Cấu trúc Header trong file mẫu khá phức tạp, tôi sẽ đơn giản hóa để hiển thị rõ các cột chính
        col_idx = 6
        headers_calc = ['BHXH (17%)', 'BHXH (8%)', 'BHYT (3%)', 'BHYT (1.5%)', 'BHTN (1%)', 'BHTN (1%)', 'BHTNLD (0.5%)', 'Tổng trừ NV']
        for h in headers_calc:
            sheet.set_column(col_idx, col_idx, 12)
            sheet.merge_range(row, col_idx, row+1, col_idx, h, f_header)
            col_idx += 1

        # 3. Lấy dữ liệu
        # Tìm các hợp đồng đang chạy trong khoảng thời gian chọn
        contracts = self.env['hr.contract'].search([
            ('state', '=', 'open'),
            ('date_start', '<=', wizard.date_to),
            '|', ('date_end', '=', False), ('date_end', '>=', wizard.date_from)
        ])

        data_row = 7
        stt = 1
        
        # Tỷ lệ trích nộp (Hardcode theo file mẫu hoặc lấy từ Salary Rule nếu cần dynamic)
        RATE_BHXH_CTY = 0.17
        RATE_BHXH_NV = 0.08
        RATE_BHYT_CTY = 0.03
        RATE_BHYT_NV = 0.015
        RATE_BHTN_CTY = 0.01
        RATE_BHTN_NV = 0.01
        RATE_BHTNLD_CTY = 0.005

        for contract in contracts:
            emp = contract.employee_id
            
            # Mapping dữ liệu
            # 1. STT
            sheet.write(data_row, 0, stt, f_data_center)
            
            # 2. Họ tên nhân viên: name
            sheet.write(data_row, 1, emp.name or '', f_data_left)
            
            # 3. Số sổ BHXH: hr_employee.ssnid
            sheet.write(data_row, 2, emp.ssnid or '', f_data_center)
            
            # 4. Giới tính: hr_employee.gender (Nữ đánh dấu X)
            gender_mark = 'X' if emp.gender == 'female' else ''
            sheet.write(data_row, 3, gender_mark, f_data_center)
            
            # 5. Ngày Sinh: hr_employee.birthday
            sheet.write(data_row, 4, emp.birthday or '', f_date)
            
            # 6. Tiền lương: hr_contract.wage
            wage = contract.wage or 0
            sheet.write(data_row, 5, wage, f_number)
            
            # --- Tính toán các cột ---
            # BHXH
            sheet.write(data_row, 6, wage * RATE_BHXH_CTY, f_number)
            sheet.write(data_row, 7, wage * RATE_BHXH_NV, f_number)
            
            # BHYT
            sheet.write(data_row, 8, wage * RATE_BHYT_CTY, f_number)
            sheet.write(data_row, 9, wage * RATE_BHYT_NV, f_number)
            
            # BHTN
            sheet.write(data_row, 10, wage * RATE_BHTN_CTY, f_number)
            sheet.write(data_row, 11, wage * RATE_BHTN_NV, f_number)

            # BHTNLD
            sheet.write(data_row, 12, wage * RATE_BHTNLD_CTY, f_number)
            
            # Tổng tiền phải thu NV (8% + 1.5% + 1%)
            total_nv = wage * (RATE_BHXH_NV + RATE_BHYT_NV + RATE_BHTN_NV)
            sheet.write(data_row, 13, total_nv, f_number)

            # 7. Mã nhân viên (Custom field) - Ghi chú: Field này phải tồn tại
            # Nếu field x_manhanvien chưa tạo, dòng này sẽ lỗi. Tôi dùng getattr để an toàn.
            x_code = getattr(emp, 'x_manhanvien', '')
            # Ghi vào cột ẩn hoặc cột cuối để tham chiếu nếu cần
            # sheet.write(data_row, 14, x_code, f_data_left) 

            data_row += 1
            stt += 1

        # Dòng Tổng cộng
        sheet.write(data_row, 1, "TỔNG CỘNG", f_header)
        # Dùng công thức Excel SUM cho các cột số
        for i in range(5, 14):
            col_char = chr(65 + i) # Chuyển số thành chữ cái cột (F, G, H...)
            formula = f'=SUM({col_char}8:{col_char}{data_row})'
            sheet.write_formula(data_row, i, formula, f_number)
Lưu ý quan trọng về x_manhanvien: Trong đoạn code trên, tôi đã xử lý an toàn. Nếu trong database của bạn chưa có field x_manhanvien trong model hr.employee, code sẽ không bị lỗi (nó sẽ trả về rỗng). Nếu đã có, bạn có thể uncomment hoặc map nó vào cột tương ứng (ví dụ chèn thêm cột Mã NV trước cột Tên).

5. File views/report_action.xml
Đăng ký report engine với Odoo.

XML
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="action_report_bhxh_xlsx" model="ir.actions.report">
        <field name="name">Báo cáo BHXH Excel</field>
        <field name="model">xxbrc.bhxh.report.wizard</field>
        <field name="report_type">xlsx</field>
        <field name="report_name">xxbrc_bhxh_report.bhxh_xlsx</field>
        <field name="report_file">BaoCaoBHXH_CN6.xlsx</field>
        <field name="binding_type">report</field>
    </record>
</odoo>
6. File security/ir.model.access.csv
Cấp quyền truy cập cho wizard.

Đoạn mã
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_xxbrc_bhxh_wizard,xxbrc.bhxh.report.wizard,model_xxbrc_bhxh_report_wizard,ba