# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import base64
import io
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter

try:
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    Document = None


class HrEmployeeCvReportWizard(models.TransientModel):
    _name = 'hr.employee.cv.report.wizard'
    _description = 'Wizard để in lý lịch nhân viên'

    employee_ids = fields.Many2many(
        'hr.employee',
        string='Nhân viên',
        required=True,
        help='Chọn nhân viên cần in lý lịch'
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        help='Lọc theo phòng ban'
    )
    report_type = fields.Selection([
        ('horizontal', 'Lý lịch trích ngang'),
        ('form_2c98', 'Lý lịch mẫu 2C-98'),
    ], string='Loại báo cáo', default='horizontal', required=True)
    
    export_format = fields.Selection([
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('word', 'Word'),
    ], string='Định dạng xuất', default='pdf', required=True)

    @api.onchange('department_id')
    def _onchange_department_id(self):
        """Lọc nhân viên theo phòng ban"""
        if self.department_id:
            return {'domain': {'employee_ids': [('department_id', '=', self.department_id.id)]}}
        return {'domain': {'employee_ids': []}}

    def action_print_report(self):
        """In báo cáo PDF"""
        self.ensure_one()
        if not self.employee_ids:
            raise UserError(_('Vui lòng chọn ít nhất một nhân viên!'))
        
        if self.export_format == 'excel':
            return self.action_export_excel()
        elif self.export_format == 'word':
            return self.action_export_word_2c98()
        
        if self.report_type == 'horizontal':
            return self.env.ref('my_custom_hr.action_report_employee_cv_horizontal').report_action(self.employee_ids)
        else:
            return self.env.ref('my_custom_hr.action_report_employee_cv_2c98').report_action(self.employee_ids)

    def action_export_excel(self):
        """Xuất báo cáo Excel"""
        self.ensure_one()
        
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # Định dạng
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'center',
            'valign': 'vcenter'
        })
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D3D3D3',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        cell_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter'
        })
        
        for employee in self.employee_ids:
            sheet_name = employee.name[:31]  # Excel giới hạn 31 ký tự cho tên sheet
            worksheet = workbook.add_worksheet(sheet_name)
            
            # Tiêu đề
            worksheet.merge_range('A1:D1', 'LÝ LỊCH TRÍCH NGANG', title_format)
            worksheet.set_row(0, 30)
            
            row = 2
            # Thông tin cơ bản
            worksheet.write(row, 0, 'Họ và tên:', header_format)
            worksheet.write(row, 1, employee.name or '', cell_format)
            worksheet.write(row, 2, 'Mã NV:', header_format)
            worksheet.write(row, 3, employee.x_manhanvien or '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Ngày sinh:', header_format)
            worksheet.write(row, 1, employee.birthday.strftime('%d/%m/%Y') if employee.birthday else '', cell_format)
            worksheet.write(row, 2, 'Giới tính:', header_format)
            worksheet.write(row, 3, dict(employee._fields['gender'].selection).get(employee.gender, '') if employee.gender else '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Số CMND/CCCD:', header_format)
            worksheet.write(row, 1, employee.identification_id or '', cell_format)
            worksheet.write(row, 2, 'Ngày cấp:', header_format)
            worksheet.write(row, 3, employee.issue_date.strftime('%d/%m/%Y') if hasattr(employee, 'issue_date') and employee.issue_date else '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Nơi sinh:', header_format)
            worksheet.write(row, 1, employee.place_of_birth or '', cell_format)
            worksheet.write(row, 2, 'Quê quán:', header_format)
            worksheet.write(row, 3, employee.country_of_birth.name if employee.country_of_birth else '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Dân tộc:', header_format)
            worksheet.write(row, 1, employee.x_dan_toc or '', cell_format)
            worksheet.write(row, 2, 'Tôn giáo:', header_format)
            worksheet.write(row, 3, employee.x_ton_giao or '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Phòng ban:', header_format)
            worksheet.write(row, 1, employee.department_id.name if employee.department_id else '', cell_format)
            worksheet.write(row, 2, 'Chức vụ:', header_format)
            worksheet.write(row, 3, employee.job_id.name if employee.job_id else '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Địa chỉ thường trú:', header_format)
            worksheet.merge_range(row, 1, row, 3, employee.private_street or '', cell_format)
            row += 1
            
            worksheet.write(row, 0, 'Số điện thoại:', header_format)
            worksheet.write(row, 1, employee.mobile_phone or employee.work_phone or '', cell_format)
            worksheet.write(row, 2, 'Email:', header_format)
            worksheet.write(row, 3, employee.work_email or '', cell_format)
            row += 1
            
            # Thông tin học vấn
            row += 1
            worksheet.merge_range(row, 0, row, 3, 'TRÌNH ĐỘ HỌC VẤN', header_format)
            row += 1
            
            worksheet.write(row, 0, 'Trình độ:', header_format)
            worksheet.write(row, 1, employee.x_trinh_do_van_hoa or '', cell_format)
            worksheet.write(row, 2, 'Chuyên ngành:', header_format)
            worksheet.write(row, 3, employee.x_trinh_do_chuyen_mon or '', cell_format)
            row += 1
            
            # Thông tin công việc
            row += 1
            worksheet.merge_range(row, 0, row, 3, 'THÔNG TIN CÔNG VIỆC', header_format)
            row += 1
            
            worksheet.write(row, 0, 'Ngày vào làm:', header_format)
            worksheet.write(row, 1, employee.first_contract_date.strftime('%d/%m/%Y') if employee.first_contract_date else '', cell_format)
            worksheet.write(row, 2, 'Trạng thái:', header_format)
            worksheet.write(row, 3, dict(employee._fields['employee_type'].selection).get(employee.employee_type, '') if employee.employee_type else '', cell_format)
            row += 1
            
            # Tự động điều chỉnh độ rộng cột
            worksheet.set_column('A:A', 20)
            worksheet.set_column('B:B', 25)
            worksheet.set_column('C:C', 20)
            worksheet.set_column('D:D', 25)
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        excel_file = base64.b64encode(output.read())
        output.close()
        
        attachment = self.env['ir.attachment'].create({
            'name': 'Ly_lich_nhan_vien.xlsx',
            'type': 'binary',
            'datas': excel_file,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }

    def action_export_word_2c98(self):
        """Xuất báo cáo Word mẫu 2C/TCTW-98"""
        self.ensure_one()
        
        if Document is None:
            raise UserError(_('Thư viện python-docx chưa được cài đặt. Vui lòng liên hệ quản trị viên.'))
        
        # Tạo document Word mới
        doc = Document()
        
        # Thiết lập font mặc định cho toàn bộ document
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Times New Roman'
        font.size = Pt(13)
        
        for employee in self.employee_ids:
            # Header - Thông tin cơ quan
            header_para = doc.add_paragraph()
            header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = header_para.add_run('CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            header_para2 = doc.add_paragraph()
            header_para2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = header_para2.add_run('Độc lập - Tự do - Hạnh phúc')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            divider = doc.add_paragraph()
            divider.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = divider.add_run('------------oOo------------')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # Tiêu đề chính
            doc.add_paragraph()
            title = doc.add_paragraph()
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = title.add_run('SƠ YẾU LÝ LỊCH CÁN BỘ, CÔNG CHỨC')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(16)
            run.font.bold = True
            
            subtitle = doc.add_paragraph()
            subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = subtitle.add_run('(Ban hành kèm theo Thông tư số 07/2005/TT-BNV ngày 25/7/2005 của Bộ Nội vụ)')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(11)
            run.font.italic = True
            
            doc.add_paragraph()
            
            # I. THÔNG TIN CÁ NHÂN
            section1 = doc.add_paragraph()
            run = section1.add_run('I. THÔNG TIN CÁ NHÂN')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            # 1. Họ và tên
            p = doc.add_paragraph()
            run = p.add_run('1. Họ và tên khai sinh (viết chữ IN HOA): ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.name.upper() if employee.name else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            # 2. Tên gọi khác
            p = doc.add_paragraph()
            run = p.add_run('2. Tên gọi khác: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run('')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 3. Ngày tháng năm sinh
            p = doc.add_paragraph()
            run = p.add_run('3. Ngày, tháng, năm sinh: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            birthday_str = employee.birthday.strftime('%d/%m/%Y') if employee.birthday else ''
            run = p.add_run(birthday_str)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 4. Giới tính
            p = doc.add_paragraph()
            run = p.add_run('4. Giới tính: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            gender_dict = {'male': 'Nam', 'female': 'Nữ', 'other': 'Khác'}
            gender_str = gender_dict.get(employee.gender, '') if employee.gender else ''
            run = p.add_run(gender_str)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 5. Nơi sinh
            p = doc.add_paragraph()
            run = p.add_run('5. Nơi sinh: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.place_of_birth if employee.place_of_birth else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 6. Quê quán
            p = doc.add_paragraph()
            run = p.add_run('6. Quê quán (xã, huyện, tỉnh): ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.x_nguyen_quan if employee.x_nguyen_quan else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 7. Dân tộc
            p = doc.add_paragraph()
            run = p.add_run('7. Dân tộc: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.x_dan_toc if employee.x_dan_toc else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 8. Tôn giáo
            p = doc.add_paragraph()
            run = p.add_run('8. Tôn giáo: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.x_ton_giao if employee.x_ton_giao else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 9. Số CMND/CCCD
            p = doc.add_paragraph()
            run = p.add_run('9. Số chứng minh nhân dân/Căn cước công dân: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.identification_id if employee.identification_id else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 10. Ngày cấp
            p = doc.add_paragraph()
            run = p.add_run('    Ngày cấp: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            issue_date_str = employee.x_identification_issue_date.strftime('%d/%m/%Y') if employee.x_identification_issue_date else ''
            run = p.add_run(issue_date_str)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 11. Nơi cấp
            p = doc.add_paragraph()
            run = p.add_run('    Nơi cấp: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.x_identification_issue_place if employee.x_identification_issue_place else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            doc.add_paragraph()
            
            # II. TRÌNH ĐỘ HỌC VẤN, CHUYÊN MÔN
            section2 = doc.add_paragraph()
            run = section2.add_run('II. TRÌNH ĐỘ HỌC VẤN, CHUYÊN MÔN')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            # 10. Trình độ văn hóa
            p = doc.add_paragraph()
            run = p.add_run('10. Trình độ văn hóa: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            trinh_do_vh_dict = {
                '12_12': '12/12',
                '10_12': '10/12',
                '9_12': '9/12',
                'khac': 'Khác'
            }
            trinh_do_vh = trinh_do_vh_dict.get(employee.x_trinh_do_van_hoa, '') if employee.x_trinh_do_van_hoa else ''
            run = p.add_run(trinh_do_vh)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 11. Trình độ chuyên môn cao nhất
            p = doc.add_paragraph()
            run = p.add_run('11. Trình độ chuyên môn cao nhất: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            trinh_do_cm_dict = {
                'tien_sy': 'Tiến sĩ',
                'thac_sy': 'Thạc sĩ',
                'dai_hoc': 'Đại học',
                'cao_dang': 'Cao đẳng',
                'trung_cap': 'Trung cấp',
                'cong_nhan_lanh_nghe': 'Công nhân lành nghề',
                'so_cap': 'Sơ cấp',
                'khac': 'Khác'
            }
            trinh_do_cm = trinh_do_cm_dict.get(employee.x_trinh_do_chuyen_mon, '') if employee.x_trinh_do_chuyen_mon else ''
            run = p.add_run(trinh_do_cm)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 12. Chuyên ngành đào tạo
            p = doc.add_paragraph()
            run = p.add_run('12. Chuyên ngành đào tạo: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.study_field if hasattr(employee, 'study_field') and employee.study_field else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 13. Hình thức đào tạo
            p = doc.add_paragraph()
            run = p.add_run('13. Hình thức đào tạo: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            hinh_thuc_dt_dict = {
                'chinh_quy': 'Chính quy',
                'tai_chuc': 'Tại chức',
                'du_hoc': 'Du học',
                'tu_hoc': 'Tự học',
                'khac': 'Khác'
            }
            hinh_thuc_dt = hinh_thuc_dt_dict.get(employee.x_loai_hinh_dao_tao, '') if employee.x_loai_hinh_dao_tao else ''
            run = p.add_run(hinh_thuc_dt)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 14. Trình độ chính trị
            p = doc.add_paragraph()
            run = p.add_run('14. Trình độ chính trị: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            trinh_do_ct_dict = {
                'cao_cap': 'Cao cấp',
                'cu_nhan': 'Cử nhân',
                'trung_cap': 'Trung cấp',
                'so_cap': 'Sơ cấp',
                'khac': 'Khác'
            }
            trinh_do_ct = trinh_do_ct_dict.get(employee.x_trinh_do_chinh_tri, '') if employee.x_trinh_do_chinh_tri else ''
            run = p.add_run(trinh_do_ct)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 15. Học hàm, học vị
            p = doc.add_paragraph()
            run = p.add_run('15. Học hàm, học vị: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            hoc_ham_dict = {
                'giao_su': 'Giáo sư',
                'pho_giao_su': 'Phó Giáo sư',
                'khong': ''
            }
            hoc_ham = hoc_ham_dict.get(employee.x_hoc_ham, '') if employee.x_hoc_ham else ''
            run = p.add_run(hoc_ham)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            doc.add_paragraph()
            
            # III. CÔNG TÁC HIỆN NAY
            section3 = doc.add_paragraph()
            run = section3.add_run('III. CÔNG TÁC HIỆN NAY')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            # 16. Chức vụ
            p = doc.add_paragraph()
            run = p.add_run('16. Chức vụ: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.job_id.name if employee.job_id else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 17. Đơn vị công tác
            p = doc.add_paragraph()
            run = p.add_run('17. Đơn vị công tác: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.department_id.name if employee.department_id else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 18. Ngày vào làm việc
            p = doc.add_paragraph()
            run = p.add_run('18. Ngày vào làm việc tại đơn vị: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            work_date = employee.first_contract_date.strftime('%d/%m/%Y') if employee.first_contract_date else ''
            run = p.add_run(work_date)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            doc.add_paragraph()
            
            # IV. ĐẢNG, ĐOÀN THỂ
            section4 = doc.add_paragraph()
            run = section4.add_run('IV. ĐẢNG, ĐOÀN THỂ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            # 19. Ngày vào Đảng Cộng sản Việt Nam
            p = doc.add_paragraph()
            run = p.add_run('19. Ngày vào Đảng Cộng sản Việt Nam: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            ngay_vao_dang = employee.x_ngay_vao_dang.strftime('%d/%m/%Y') if employee.x_ngay_vao_dang else ''
            run = p.add_run(ngay_vao_dang)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # Chức vụ Đảng
            p = doc.add_paragraph()
            run = p.add_run('    Chức vụ Đảng: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.x_chuc_vu_dang_id.name if employee.x_chuc_vu_dang_id else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 20. Công đoàn
            p = doc.add_paragraph()
            run = p.add_run('20. Ngày vào Công đoàn: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            ngay_vao_cd = employee.x_ngay_vao_cong_doan.strftime('%d/%m/%Y') if employee.x_ngay_vao_cong_doan else ''
            run = p.add_run(ngay_vao_cd)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # Chức vụ Công đoàn
            p = doc.add_paragraph()
            run = p.add_run('    Chức vụ Công đoàn: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.x_chuc_vu_cong_doan_id.name if employee.x_chuc_vu_cong_doan_id else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 21. Đoàn TNCS HCM
            p = doc.add_paragraph()
            run = p.add_run('21. Ngày vào Đoàn TNCS Hồ Chí Minh: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            ngay_vao_doan = employee.x_ngay_vao_doan.strftime('%d/%m/%Y') if employee.x_ngay_vao_doan else ''
            run = p.add_run(ngay_vao_doan)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            doc.add_paragraph()
            
            # V. THÔNG TIN LIÊN HỆ
            section5 = doc.add_paragraph()
            run = section5.add_run('V. THÔNG TIN LIÊN HỆ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            # 22. Nơi đăng ký hộ khẩu thường trú
            p = doc.add_paragraph()
            run = p.add_run('22. Nơi đăng ký hộ khẩu thường trú: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            # Ghép địa chỉ HKTT
            hk_address = employee.x_hk_street if employee.x_hk_street else ''
            if employee.x_hk_ward_id:
                hk_address += (', ' if hk_address else '') + employee.x_hk_ward_id.name
            if employee.x_hk_district_id:
                hk_address += (', ' if hk_address else '') + employee.x_hk_district_id.name
            if employee.x_hk_city_id:
                hk_address += (', ' if hk_address else '') + employee.x_hk_city_id.name
            run = p.add_run(hk_address)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 23. Nơi ở hiện nay
            p = doc.add_paragraph()
            run = p.add_run('23. Nơi ở hiện nay: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            # Ghép địa chỉ tạm trú
            tt_address = employee.x_tt_street if employee.x_tt_street else ''
            if employee.x_tt_ward_id:
                tt_address += (', ' if tt_address else '') + employee.x_tt_ward_id.name
            if employee.x_tt_district_id:
                tt_address += (', ' if tt_address else '') + employee.x_tt_district_id.name
            if employee.x_tt_city_id:
                tt_address += (', ' if tt_address else '') + employee.x_tt_city_id.name
            run = p.add_run(tt_address)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 24. Điện thoại
            p = doc.add_paragraph()
            run = p.add_run('24. Điện thoại: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            phone = employee.mobile_phone if employee.mobile_phone else (employee.work_phone if employee.work_phone else '')
            run = p.add_run(phone)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            # 25. Email
            p = doc.add_paragraph()
            run = p.add_run('25. Email: ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run = p.add_run(employee.work_email if employee.work_email else '')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            
            doc.add_paragraph()
            doc.add_paragraph()
            
            # Phần ký
            # Tạo table 1x2 cho phần ký
            table = doc.add_table(rows=1, cols=2)
            table.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Cột trái - Người khai
            left_cell = table.rows[0].cells[0]
            p1 = left_cell.paragraphs[0]
            p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p1.add_run('Ngày ... tháng ... năm ...')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.italic = True
            
            p2 = left_cell.add_paragraph()
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p2.add_run('NGƯỜI KHAI')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            p3 = left_cell.add_paragraph()
            p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p3.add_run('(Ký, ghi rõ họ tên)')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.italic = True
            
            for _ in range(3):
                left_cell.add_paragraph()
            
            # Cột phải - Thủ trưởng đơn vị
            right_cell = table.rows[0].cells[1]
            p1 = right_cell.paragraphs[0]
            p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p1.add_run('Ngày ... tháng ... năm ...')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.italic = True
            
            p2 = right_cell.add_paragraph()
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p2.add_run('THỦ TRƯỞNG ĐỚN VỊ')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.bold = True
            
            p3 = right_cell.add_paragraph()
            p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p3.add_run('(Ký, đóng dấu)')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(13)
            run.font.italic = True
            
            for _ in range(3):
                right_cell.add_paragraph()
            
            # Ngắt trang nếu còn nhiều nhân viên
            if employee != self.employee_ids[-1]:
                doc.add_page_break()
        
        # Lưu file
        output = io.BytesIO()
        doc.save(output)
        output.seek(0)
        
        # Tạo attachment
        word_file = base64.b64encode(output.read())
        output.close()
        
        filename = 'So_yeu_ly_lich_2C_TCTW_98.docx'
        if len(self.employee_ids) == 1:
            filename = f'So_yeu_ly_lich_2C_TCTW_98_{self.employee_ids[0].name.replace(" ", "_")}.docx'
        
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': word_file,
            'mimetype': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
