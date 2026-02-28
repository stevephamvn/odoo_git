# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import base64
import io
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class HrEmployeeImportTemplateWizard(models.TransientModel):
    _name = 'hr.employee.import.template.wizard'
    _description = 'Wizard xuất mẫu nhập thông tin nhân viên'

    include_sample_data = fields.Boolean(
        string='Bao gồm dữ liệu mẫu',
        default=True,
        help='Thêm 1 dòng dữ liệu mẫu để tham khảo cách nhập'
    )
    
    include_data_validation = fields.Boolean(
        string='Bao gồm gợi ý nhập liệu',
        default=True,
        help='Thêm sheet hướng dẫn các giá trị hợp lệ cho các trường selection'
    )

    def _get_header_fields(self):
        """Các trường ở header form (thông tin cơ bản)"""
        return [
            ('name', 'Họ và tên (*)', 'text', True),
            ('x_manhanvien', 'Mã nhân viên', 'text', False),
            ('company_id', 'Công ty', 'many2one', False),
            ('department_id', 'Phòng ban', 'many2one', False),
            ('job_id', 'Chức vụ chính quyền', 'many2one', False),
            ('joining_date', 'Ngày vào làm', 'date', False),
            ('x_trang_thai_id', 'Trạng thái', 'many2one', False),
            ('x_vi_tri_ho_so_id', 'Vị trí hồ sơ tài liệu', 'many2one', False),
            ('x_ma_luu_ho_so', 'Mã lưu hồ sơ nhân viên', 'text', False),
            ('work_email', 'Email công việc', 'text', False),
            ('mobile_phone', 'Điện thoại di động', 'text', False),
            ('work_phone', 'Điện thoại công việc', 'text', False),
        ]

    def _get_general_info_fields(self):
        """Các trường ở tab Thông tin chung"""
        return [
            ('identification_id', 'Số CCCD (*)', 'text', True),
            ('x_identification_issue_date', 'Ngày cấp CCCD', 'date', False),
            ('x_identification_issue_place', 'Nơi cấp CCCD', 'text', False),
            ('birthday', 'Ngày sinh', 'date', False),
            ('place_of_birth', 'Nơi sinh', 'text', False),
            ('gender', 'Giới tính', 'selection', False),
            ('country_id', 'Quốc tịch', 'many2one', False),
            ('x_nguyen_quan', 'Quê quán', 'text', False),
            ('x_dan_toc', 'Dân tộc', 'text', False),
            ('x_ton_giao', 'Tôn giáo', 'text', False),
            ('private_street', 'Địa chỉ thường trú', 'text', False),
            ('x_tt_street', 'Địa chỉ tạm trú', 'text', False),
            ('x_thanhphangiadinh', 'Thành phần gia đình', 'selection', False),
            ('x_nghenghieptruoc', 'Nghề nghiệp trước khi tuyển dụng', 'selection', False),
            ('x_trinh_do_van_hoa', 'Trình độ văn hóa', 'selection', False),
            ('certificate', 'Học hàm, học vị cao nhất', 'selection', False),
            ('x_chuyen_nganh', 'Chuyên ngành chính', 'text', False),
            ('x_trinh_do_ngoai_ngu', 'Trình độ ngoại ngữ', 'text', False),
        ]

    def _get_work_info_fields(self):
        """Các trường ở tab Thông tin công việc"""
        return [
            ('x_chuc_vu_dang_id', 'Chức vụ Đảng', 'many2one', False),
            ('x_ngay_vao_dang', 'Ngày vào Đảng', 'date', False),
            ('x_ngay_chinh_thuc', 'Ngày chính thức (Đảng)', 'date', False),
            ('x_trinh_do_chinh_tri', 'Trình độ chính trị', 'selection', False),
            ('x_chuc_vu_cong_doan_id', 'Chức vụ Công đoàn', 'many2one', False),
            ('x_ngay_vao_cong_doan', 'Ngày vào Công đoàn', 'date', False),
            ('x_chuc_vu_doan_tncs_hcm', 'Chức vụ Đoàn TNCS HCM', 'selection', False),
            ('x_ngay_vao_doan', 'Ngày vào Đoàn', 'date', False),
            ('x_chuc_vu_hoi_ccb', 'Chức vụ Hội CCB', 'selection', False),
            ('x_ngay_nhap_ngu', 'Ngày nhập ngũ', 'date', False),
            ('x_ngay_xuat_ngu_ly_do', 'Ngày xuất ngũ (lý do)', 'text', False),
            ('ssnid', 'Số sổ BHXH', 'text', False),
            ('x_ssnid_issue_date', 'Ngày cấp BHXH', 'date', False),
            ('x_ssnid_issue_place', 'Nơi cấp BHXH', 'text', False),
            ('bank_acc_number', 'Số tài khoản ngân hàng', 'text', False),
            ('bank_name', 'Tên ngân hàng', 'text', False),
            ('bank_branch', 'Chi nhánh ngân hàng', 'text', False),
            ('bank_acc_holder_name', 'Chủ tài khoản', 'text', False),
        ]

    def _get_selection_values(self):
        """Lấy các giá trị selection để hướng dẫn nhập liệu"""
        Employee = self.env['hr.employee']
        return {
            'gender': [
                ('male', 'Nam'),
                ('female', 'Nữ'),
                ('other', 'Khác'),
            ],
            'x_trinh_do_van_hoa': Employee._fields['x_trinh_do_van_hoa'].selection or [],
            'x_thanhphangiadinh': Employee._fields['x_thanhphangiadinh'].selection or [],
            'x_nghenghieptruoc': Employee._fields['x_nghenghieptruoc'].selection or [],
            'x_trinh_do_chinh_tri': Employee._fields['x_trinh_do_chinh_tri'].selection or [],
            'x_chuc_vu_doan_tncs_hcm': Employee._fields['x_chuc_vu_doan_tncs_hcm'].selection or [],
            'x_chuc_vu_hoi_ccb': Employee._fields['x_chuc_vu_hoi_ccb'].selection or [],
            'certificate': Employee._fields['certificate'].selection or [],
        }

    def _get_sample_data(self):
        """Dữ liệu mẫu để tham khảo"""
        return {
            # Header
            'name': 'Nguyễn Văn A',
            'x_manhanvien': 'NV001',
            'company_id': 'Công ty ABC',
            'department_id': 'Phòng Nhân sự',
            'job_id': 'Nhân viên',
            'joining_date': '01/01/2024',
            'x_trang_thai_id': 'Đang làm việc',
            'x_vi_tri_ho_so_id': 'Tủ A - Ngăn 1',
            'x_ma_luu_ho_so': 'HS-001',
            'work_email': 'nguyenvana@company.com',
            'mobile_phone': '0901234567',
            'work_phone': '02412345678',
            # Thông tin chung
            'identification_id': '001234567890',
            'x_identification_issue_date': '15/06/2020',
            'x_identification_issue_place': 'Cục QLHC về TTXH',
            'birthday': '15/05/1990',
            'place_of_birth': 'Hà Nội',
            'gender': 'Nam',
            'country_id': 'Việt Nam',
            'x_nguyen_quan': 'Xã ABC, Huyện XYZ, Tỉnh Hà Nội',
            'x_dan_toc': 'Kinh',
            'x_ton_giao': 'Không',
            'private_street': '123 Đường ABC, Quận 1, TP. Hồ Chí Minh',
            'x_tt_street': '',
            'x_thanhphangiadinh': 'Công nhân',
            'x_nghenghieptruoc': 'Đại học ra trường',
            'x_trinh_do_van_hoa': '12/12',
            'certificate': 'Cử nhân',
            'x_chuyen_nganh': 'Quản trị kinh doanh',
            'x_trinh_do_ngoai_ngu': 'Tiếng Anh B2',
            # Thông tin công việc
            'x_chuc_vu_dang_id': 'Đảng viên',
            'x_ngay_vao_dang': '01/06/2018',
            'x_ngay_chinh_thuc': '01/06/2019',
            'x_trinh_do_chinh_tri': 'Trung cấp',
            'x_chuc_vu_cong_doan_id': 'Đoàn viên',
            'x_ngay_vao_cong_doan': '01/01/2020',
            'x_chuc_vu_doan_tncs_hcm': '',
            'x_ngay_vao_doan': '',
            'x_chuc_vu_hoi_ccb': '',
            'x_ngay_nhap_ngu': '',
            'x_ngay_xuat_ngu_ly_do': '',
            'ssnid': '1234567890',
            'x_ssnid_issue_date': '01/01/2015',
            'x_ssnid_issue_place': 'BHXH TP. Hồ Chí Minh',
            'bank_acc_number': '123456789012',
            'bank_name': 'Vietcombank',
            'bank_branch': 'Chi nhánh Hồ Chí Minh',
            'bank_acc_holder_name': 'NGUYEN VAN A',
        }

    def action_export_template(self):
        """Xuất mẫu nhập thông tin nhân viên Excel"""
        self.ensure_one()
        
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # ===== ĐỊNH DẠNG =====
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 16,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#1F4E79',
            'font_color': 'white',
        })
        
        section_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'bg_color': '#2E75B6',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
        })
        
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#BDD7EE',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        
        required_header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
            'font_color': '#C00000',
        })
        
        cell_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter',
        })
        
        date_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter',
            'num_format': 'dd/mm/yyyy',
        })
        
        note_format = workbook.add_format({
            'italic': True,
            'font_color': '#666666',
            'text_wrap': True,
        })
        
        guide_header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1,
        })
        
        guide_cell_format = workbook.add_format({
            'border': 1,
        })
        
        # ===== SHEET 1: MẪU NHẬP LIỆU =====
        ws = workbook.add_worksheet('Mẫu nhập nhân viên')
        
        # Lấy tất cả các trường
        header_fields = self._get_header_fields()
        general_fields = self._get_general_info_fields()
        work_fields = self._get_work_info_fields()
        
        all_fields = header_fields + general_fields + work_fields
        total_cols = len(all_fields)
        
        # Tiêu đề chính
        ws.merge_range(0, 0, 0, total_cols - 1, 'MẪU NHẬP THÔNG TIN NHÂN VIÊN', title_format)
        ws.set_row(0, 30)
        
        # Ghi chú
        ws.merge_range(1, 0, 1, total_cols - 1, 
            'Lưu ý: (*) là trường bắt buộc. Định dạng ngày: dd/mm/yyyy. Xem sheet "Hướng dẫn" để biết các giá trị hợp lệ.',
            note_format)
        ws.set_row(1, 20)
        
        # Phần header thông tin cơ bản
        col = 0
        ws.merge_range(2, col, 2, col + len(header_fields) - 1, 'THÔNG TIN CƠ BẢN', section_format)
        ws.set_row(2, 20)
        
        col = len(header_fields)
        ws.merge_range(2, col, 2, col + len(general_fields) - 1, 'THÔNG TIN CHUNG', section_format)
        
        col = len(header_fields) + len(general_fields)
        ws.merge_range(2, col, 2, col + len(work_fields) - 1, 'THÔNG TIN CÔNG VIỆC', section_format)
        
        # Header row
        row = 3
        for col, (field_name, label, field_type, required) in enumerate(all_fields):
            fmt = required_header_format if required else header_format
            ws.write(row, col, label, fmt)
        ws.set_row(row, 35)
        
        # Sample data row
        if self.include_sample_data:
            row = 4
            sample_data = self._get_sample_data()
            for col, (field_name, label, field_type, required) in enumerate(all_fields):
                value = sample_data.get(field_name, '')
                ws.write(row, col, value, cell_format)
        
        # Đặt độ rộng cột
        for col, (field_name, label, field_type, required) in enumerate(all_fields):
            # Tính độ rộng dựa trên độ dài label
            width = max(len(label) + 2, 15)
            if field_type == 'date':
                width = 15
            elif 'email' in field_name.lower():
                width = 30
            elif 'address' in field_name.lower() or 'street' in field_name.lower():
                width = 35
            ws.set_column(col, col, width)
        
        # ===== SHEET 2: HƯỚNG DẪN =====
        if self.include_data_validation:
            ws_guide = workbook.add_worksheet('Hướng dẫn')
            
            ws_guide.write(0, 0, 'HƯỚNG DẪN CÁC GIÁ TRỊ HỢP LỆ', title_format)
            ws_guide.merge_range(0, 0, 0, 2, 'HƯỚNG DẪN CÁC GIÁ TRỊ HỢP LỆ', title_format)
            ws_guide.set_row(0, 25)
            
            selection_values = self._get_selection_values()
            
            row = 2
            for field_name, values in selection_values.items():
                if not values:
                    continue
                    
                # Tìm label của field
                field_label = field_name
                for fn, lbl, ft, req in all_fields:
                    if fn == field_name:
                        field_label = lbl.replace(' (*)', '')
                        break
                
                ws_guide.write(row, 0, field_label, guide_header_format)
                ws_guide.write(row, 1, 'Mã', guide_header_format)
                ws_guide.write(row, 2, 'Giá trị hiển thị', guide_header_format)
                row += 1
                
                for code, display in values:
                    ws_guide.write(row, 0, '', guide_cell_format)
                    ws_guide.write(row, 1, code, guide_cell_format)
                    ws_guide.write(row, 2, display, guide_cell_format)
                    row += 1
                
                row += 1  # Dòng trống giữa các section
            
            # Hướng dẫn các trường Many2one
            row += 1
            ws_guide.merge_range(row, 0, row, 2, 'HƯỚNG DẪN CÁC TRƯỜNG LIÊN KẾT', section_format)
            row += 1
            
            m2o_guides = [
                ('company_id', 'Công ty', 'Nhập tên công ty đúng như trong hệ thống'),
                ('department_id', 'Phòng ban', 'Nhập tên phòng ban đúng như trong hệ thống'),
                ('job_id', 'Chức vụ', 'Nhập tên chức vụ đúng như trong hệ thống'),
                ('country_id', 'Quốc tịch', 'Nhập tên quốc gia (VD: Việt Nam)'),
                ('x_trang_thai_id', 'Trạng thái', 'Nhập tên trạng thái từ danh mục'),
                ('x_vi_tri_ho_so_id', 'Vị trí hồ sơ', 'Nhập vị trí lưu hồ sơ từ danh mục'),
                ('x_chuc_vu_dang_id', 'Chức vụ Đảng', 'Nhập chức vụ Đảng từ danh mục'),
                ('x_chuc_vu_cong_doan_id', 'Chức vụ Công đoàn', 'Nhập chức vụ Công đoàn từ danh mục'),
            ]
            
            ws_guide.write(row, 0, 'Tên trường', guide_header_format)
            ws_guide.write(row, 1, 'Mô tả', guide_header_format)
            ws_guide.write(row, 2, 'Hướng dẫn nhập', guide_header_format)
            row += 1
            
            for field_name, label, guide in m2o_guides:
                ws_guide.write(row, 0, label, guide_cell_format)
                ws_guide.write(row, 1, field_name, guide_cell_format)
                ws_guide.write(row, 2, guide, guide_cell_format)
                row += 1
            
            ws_guide.set_column('A:A', 25)
            ws_guide.set_column('B:B', 30)
            ws_guide.set_column('C:C', 50)
        
        workbook.close()
        output.seek(0)
        
        # Tạo attachment
        excel_file = base64.b64encode(output.read())
        output.close()
        
        filename = 'Mau_nhap_thong_tin_nhan_vien.xlsx'
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': excel_file,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
