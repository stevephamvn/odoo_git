# -*- coding: utf-8 -*-
"""
Module xuất báo cáo 2C-TCTW-98 ra file Word
Tách riêng từ hr_employee.py để dễ bảo trì
"""
from odoo import models, api
from odoo.exceptions import UserError
import os
import base64
import tempfile
from docx import Document


class HrEmployee2C98Export(models.Model):
    _inherit = 'hr.employee'

    def action_export_2c_98_word(self):
        """
        Xuất thông tin nhân viên theo mẫu 2C-TCTW-98 ra file Word
        """
        self.ensure_one()

        template_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'static', 'template', '2C-TCTW-98.docx'
        )

        if not os.path.exists(template_path):
            raise UserError("Không tìm thấy file mẫu 2C-TCTW-98.docx")

        doc = Document(template_path)

        # =========================
        # HELPER FUNCTIONS
        # =========================
        def replace(text_old, text_new):
            """Thay thế placeholder trong paragraphs"""
            for p in doc.paragraphs:
                if text_old in p.text:
                    p.text = p.text.replace(text_old, text_new or '')
        
        def get_selection_label(field_name, field_value):
            """Lấy label của selection field"""
            if not field_value:
                return None
            field = self._fields.get(field_name)
            if not field:
                return None
            selection = field.selection
            if callable(selection):
                selection = selection(self)
            if isinstance(selection, str):
                selection = getattr(self, selection)()
            return dict(selection).get(field_value)

        # =========================
        # THÔNG TIN CÁ NHÂN
        # =========================
        replace("{{HO_TEN}}", self.name)
        replace("{{TEN_PHAP_LY}}", self.legal_name)

        replace(
            "{{NGAY_SINH}}",
            self.birthday and self.birthday.strftime("%d/%m/%Y")
        )
        replace(
            "{{GIOI_TINH}}",
            dict(self._fields['gender'].get_description(self.env)['selection']).get(self.gender) if self.gender else None
        )

        replace("{{NOI_SINH}}", self.place_of_birth)
        replace("{{NGUYEN_QUAN}}", self.x_nguyen_quan)
        replace("{{DIEN_THOAI}}", self.private_phone)

        # Nơi ở hiện nay: ưu tiên tạm trú, không có thì HKTT
        replace(
            "{{NOI_O_HIEN_NAY}}",
            self.x_tt_street or self.x_hk_street
        )
        replace(
            "{{NOI_O_HIEN_NAY_xa_phuong}}",
            (self.x_tt_ward_id or self.x_hk_ward_id).name if (self.x_tt_ward_id or self.x_hk_ward_id) else None
        )
        replace(
            "{{NOI_O_HIEN_NAY_huyen_quan}}",
            (self.x_tt_district_id or self.x_hk_district_id).name if (self.x_tt_district_id or self.x_hk_district_id) else None
        )
        replace(
            "{{NOI_O_HIEN_NAY_tinh_tp}}",
            (self.x_tt_city_id or self.x_hk_city_id).name if (self.x_tt_city_id or self.x_hk_city_id) else None
        )

        replace("{{DAN_TOC}}", self.x_dan_toc)
        replace("{{TON_GIAO}}", self.x_ton_giao)
        replace("{{QUOC_TICH}}", self.country_id and self.country_id.name)

        replace(
            "{{TINH_TRANG_HON_NHAN}}",
            get_selection_label('marital', self.marital)
        )

        # Thành phần gia đình xuất thân
        replace(
            "{{THANH_PHAN_GIA_DINH}}",
            get_selection_label('x_thanhphangiadinh', self.x_thanhphangiadinh)
        )

        # Nghề nghiệp bản thân trước khi được tuyển dụng
        replace(
            "{{NGHE_NGHIEP_TRUOC}}",
            get_selection_label('x_nghenghieptruoc', self.x_nghenghieptruoc)
        )

        # =========================
        # GIẤY TỜ PHÁP LÝ
        # =========================
        replace("{{CCCD}}", self.identification_id)
        replace("{{NOI_CAP_CCCD}}", self.x_identification_issue_place)
        replace(
            "{{NGAY_CAP_CCCD}}",
            self.x_identification_issue_date and self.x_identification_issue_date.strftime("%d/%m/%Y")
        )
        replace(
            "{{HAN_CCCD}}",
            self.id_expiry_date and self.id_expiry_date.strftime("%d/%m/%Y")
        )

        replace("{{SO_BHXH}}", self.ssnid)
        replace("{{NOI_CAP_BHXH}}", self.x_ssnid_issue_place)
        replace(
            "{{NGAY_CAP_BHXH}}",
            self.x_ssnid_issue_date and self.x_ssnid_issue_date.strftime("%d/%m/%Y")
        )

        replace("{{PASSPORT}}", self.passport_id)
        replace(
            "{{HAN_PASSPORT}}",
            self.passport_expiry_date and self.passport_expiry_date.strftime("%d/%m/%Y")
        )

        # =========================
        # TỔ CHỨC CHÍNH TRỊ – ĐOÀN THỂ
        # =========================
        replace("{{MANV}}", self.x_manhanvien)
        replace(
            "{{CHUC_VU_DANG}}",
            self.x_chuc_vu_dang_id and self.x_chuc_vu_dang_id.name
        )
        replace(
            "{{NGAY_VAO_DANG}}",
            self.x_ngay_vao_dang and self.x_ngay_vao_dang.strftime("%d/%m/%Y")
        )

        replace(
            "{{CHUC_VU_CONG_DOAN}}",
            self.x_chuc_vu_cong_doan_id and self.x_chuc_vu_cong_doan_id.name
        )
        replace(
            "{{NGAY_VAO_CONG_DOAN}}",
            self.x_ngay_vao_cong_doan and self.x_ngay_vao_cong_doan.strftime("%d/%m/%Y")
        )

        replace(
            "{{CHUC_VU_DOAN}}",
            get_selection_label('x_chuc_vu_doan_tncs_hcm', self.x_chuc_vu_doan_tncs_hcm)
        )
        replace(
            "{{NGAY_VAO_DOAN}}",
            self.x_ngay_vao_doan and self.x_ngay_vao_doan.strftime("%d/%m/%Y")
        )

        replace(
            "{{CHUC_VU_HOI_CCB}}",
            get_selection_label('x_chuc_vu_hoi_ccb', self.x_chuc_vu_hoi_ccb)
        )

        # =========================
        # TRÌNH ĐỘ – ĐÀO TẠO
        # =========================
        replace(
            "{{TRINH_DO_VAN_HOA}}",
            get_selection_label('x_trinh_do_van_hoa', self.x_trinh_do_van_hoa)
        )

        replace(
            "{{TRINH_DO_CHUYEN_MON}}",
            get_selection_label('x_trinh_do_chuyen_mon', self.x_trinh_do_chuyen_mon)
        )

        replace(
            "{{LOAI_HINH_DAO_TAO}}",
            get_selection_label('x_loai_hinh_dao_tao', self.x_loai_hinh_dao_tao)
        )

        replace(
            "{{LOAI_TOT_NGHIEP}}",
            get_selection_label('x_loai_tot_nghiep', self.x_loai_tot_nghiep)
        )

        replace(
            "{{TRINH_DO_CHINH_TRI}}",
            get_selection_label('x_trinh_do_chinh_tri', self.x_trinh_do_chinh_tri)
        )

        replace(
            "{{HOC_HAM}}",
            get_selection_label('x_hoc_ham', self.x_hoc_ham)
        )

        replace(
            "{{HOC_VI}}",
            get_selection_label('certificate', self.certificate)
        )

        replace("{{NGOAI_NGU}}", self.x_trinh_do_ngoai_ngu or "")
        replace("{{CHUYEN_NGANH}}", self.x_chuyen_nganh or "")

        # =========================
        # CÔNG TÁC – ĐƠN VỊ
        # =========================
        replace(
            "{{CHUC_VU_HIEN_NAY}}",
            self.job_id and self.job_id.name
        )
        replace("{{NGHE_NGHIEP}}", self.job_title)

        # Đơn vị công tác - chỉ tên phòng ban (không bao gồm parent)
        replace(
            "{{DON_VI_CONG_TAC}}",
            self.department_id and self.department_id.name
        )

        # Đơn vị công tác đầy đủ (bao gồm parent: Công ty / Phòng ban)
        

        replace(
            "{{NGAY_VAO_LAM}}",
            self.joining_date and self.joining_date.strftime("%d/%m/%Y")
        )

        # Ngày tuyển dụng - lấy từ hợp đồng đầu tiên
        replace(
            "{{NGAY_TUYEN_DUNG}}",
            self.ngay_tuyen_dung and self.ngay_tuyen_dung.strftime("%d/%m/%Y")
        )

        # Cơ quan đầu tiên khi được tuyển dụng
        replace(
            "{{CO_QUAN_DAU_TIEN}}",
            self.co_quan_dau_tien or ''
        )

        # Ngày chính thức
        replace(
            "{{NGAY_CHINH_THUC}}",
            self.x_ngay_chinh_thuc and self.x_ngay_chinh_thuc.strftime("%d/%m/%Y")
        )

        # Ngày nhập ngũ
        replace(
            "{{NGAY_NHAP_NGU}}",
            self.x_ngay_nhap_ngu and self.x_ngay_nhap_ngu.strftime("%d/%m/%Y")
        )

        # =========================
        # TRẠNG THÁI – NGÂN HÀNG
        # =========================
        replace(
            "{{TRANG_THAI}}",
            self.x_trang_thai_id and self.x_trang_thai_id.name
        )

        replace(
            "{{NGAN_HANG}}",
            self.x_bank_id and self.x_bank_id.name
        )

        replace(
            "{{SO_TAI_KHOAN}}",
            self.bank_account_id and self.bank_account_id.acc_number
        )

        # =========================
        # NGHỈ VIỆC (NẾU CÓ)
        # =========================
        replace(
            "{{NGAY_NGHI_VIEC}}",
            self.resign_date and self.resign_date.strftime("%d/%m/%Y")
        )

        replace(
            "{{LY_DO_NGHI_VIEC}}",
            self.departure_description
        )

        # =========================
        # BẢNG ĐÀO TẠO
        # =========================
        try:
            self._fill_education_table(doc, get_selection_label)
        except Exception:
            pass  # Bỏ qua nếu không có field hoặc lỗi

        # =========================
        # BẢNG QUAN HỆ GIA ĐÌNH
        # =========================
        self._fill_family_table(doc)

        # =========================
        # BẢNG TÓM TẮT QUÁ TRÌNH CÔNG TÁC
        # =========================
        self._fill_work_history_table(doc)

        # =========================
        # LƯU FILE VÀ TRẢ VỀ
        # =========================
        return self._save_and_return_attachment(doc, f"2C_98_{self.name}.docx")

    def _fill_education_table(self, doc, get_selection_label):
        """
        Điền dữ liệu vào bảng đào tạo trong document Word
        Các cột: Tên trường | Ngành học | Thời gian học | Hình thức học | Văn bằng
        """
        # Tìm bảng đào tạo trong template
        education_table = None
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if "Tên trường" in cell.text or "Ngành học" in cell.text:
                        education_table = table
                        break
                if education_table:
                    break
            if education_table:
                break
        
        # Điền dữ liệu - kiểm tra an toàn field tồn tại
        if education_table and 'x_education_line_ids' in self._fields and self.x_education_line_ids:
            start_row = 1  # Dòng 0 là header
            
            for idx, edu in enumerate(self.x_education_line_ids):
                row_idx = start_row + idx
                
                # Thêm dòng nếu cần
                if row_idx >= len(education_table.rows):
                    education_table.add_row()
                
                row = education_table.rows[row_idx]
                
                # Cột 0: Tên trường
                if len(row.cells) > 0:
                    row.cells[0].text = edu.school_name or ''
                
                # Cột 1: Ngành học
                if len(row.cells) > 1:
                    row.cells[1].text = edu.major or ''
                
                # Cột 2: Thời gian học (năm TN)
                if len(row.cells) > 2:
                    row.cells[2].text = str(edu.graduation_year) if edu.graduation_year else ''
                
                # Cột 3: Hình thức học
                if len(row.cells) > 3:
                    study_form_map = {
                        'chinh_quy': 'Chính quy',
                        'tai_chuc': 'Tại chức',
                        'tu_xa': 'Từ xa',
                        'vua_hoc_vua_lam': 'Vừa học vừa làm',
                        'khac': 'Khác',
                    }
                    row.cells[3].text = study_form_map.get(edu.study_form, '') if edu.study_form else ''
                
                # Cột 4: Văn bằng, chứng chỉ
                if len(row.cells) > 4:
                    cert_type_map = {
                        'bang_tot_nghiep': 'Bằng tốt nghiệp',
                        'chung_chi': 'Chứng chỉ',
                        'bang_cap_khac': 'Bằng cấp khác',
                    }
                    row.cells[4].text = cert_type_map.get(edu.certificate_type, '') if edu.certificate_type else ''

    def _fill_family_table(self, doc):
        """
        Điền dữ liệu vào bảng quan hệ gia đình trong document Word
        Các cột: Quan hệ | Họ và tên | Năm sinh | Nơi ở - nghề nghiệp chức danh
        """
        # Mapping quan hệ gia đình
        relation_map = {
            'bo': 'Bố',
            'me': 'Mẹ',
            'anh': 'Anh',
            'chi': 'Chị',
            'em_trai': 'Em trai',
            'em_gai': 'Em gái',
            'vo': 'Vợ',
            'chong': 'Chồng',
            'bo_vo_chong': 'Bố vợ (chồng)',
            'me_vo_chong': 'Mẹ vợ (chồng)',
            'con_trai': 'Con trai',
            'con_gai': 'Con gái',
            'anh_vo_chong': 'Anh vợ (chồng)',
            'chi_vo_chong': 'Chị vợ (chồng)',
            'em_trai_vo_chong': 'Em trai vợ (chồng)',
            'em_gai_vo_chong': 'Em gái vợ (chồng)',
            'bo_duong': 'Bố dượng',
            'me_ke': 'Mẹ kế',
            'bo_duong_vo_chong': 'Bố dượng vợ (chồng)',
            'me_ke_vo_chong': 'Mẹ kế vợ (chồng)',
        }
        
        # Tìm bảng quan hệ gia đình trong template
        # Tìm theo nhiều từ khóa khác nhau
        family_keywords = [
            "Quan hệ",
            "Mối quan hệ", 
            "Họ tên",
            "Họ và tên",
            "gia đình",
            "thân nhân",
        ]
        
        family_table = None
        for table in doc.tables:
            for row in table.rows:
                row_text = ' '.join([cell.text for cell in row.cells])
                # Kiểm tra xem dòng có chứa ít nhất 2 từ khóa không
                keyword_count = sum(1 for kw in family_keywords if kw.lower() in row_text.lower())
                if keyword_count >= 2:
                    family_table = table
                    break
            if family_table:
                break
        
        # Điền dữ liệu - kiểm tra an toàn field tồn tại
        if family_table and 'family_info_ids' in self._fields and self.family_info_ids:
            start_row = 1  # Dòng 0 là header
            
            for idx, member in enumerate(self.family_info_ids):
                row_idx = start_row + idx
                
                # Thêm dòng nếu cần
                if row_idx >= len(family_table.rows):
                    family_table.add_row()
                
                row = family_table.rows[row_idx]
                
                # Cột 0: Quan hệ - sử dụng relation (Selection field)
                if len(row.cells) > 0:
                    relation_label = ''
                    if hasattr(member, 'relation') and member.relation:
                        relation_label = relation_map.get(member.relation, member.relation or '')
                    row.cells[0].text = relation_label
                
                # Cột 1: Họ và tên
                if len(row.cells) > 1:
                    row.cells[1].text = member.member_name or ''
                
                # Cột 2: Năm sinh
                if len(row.cells) > 2:
                    birth_year = ''
                    if member.birth_date:
                        birth_year = str(member.birth_date.year)
                    row.cells[2].text = birth_year
                
                # Cột 3: Nơi ở - nghề nghiệp chức danh
                if len(row.cells) > 3:
                    address_job = []
                    if member.address:
                        address_job.append(member.address)
                    if member.job_title_workplace:
                        address_job.append(member.job_title_workplace)
                    row.cells[3].text = ' - '.join(address_job) if address_job else ''

    def _fill_work_history_table(self, doc):
        """
        Điền dữ liệu vào bảng tóm tắt quá trình công tác trong document Word
        Các cột: Từ tháng, năm đến tháng, năm | Chức danh, chức vụ, đơn vị công tác
        Dữ liệu lấy từ contract_ids
        """
        # Tìm bảng quá trình công tác trong template
        work_keywords = [
            "quá trình",
            "công tác",
            "từ tháng",
            "đến tháng",
            "chức danh",
            "chức vụ",
        ]
        
        work_table = None
        for table in doc.tables:
            for row in table.rows:
                row_text = ' '.join([cell.text for cell in row.cells])
                # Kiểm tra xem dòng có chứa ít nhất 2 từ khóa không
                keyword_count = sum(1 for kw in work_keywords if kw.lower() in row_text.lower())
                if keyword_count >= 2:
                    work_table = table
                    break
            if work_table:
                break
        
        # Điền dữ liệu từ contract_ids
        if work_table and self.contract_ids:
            # Sắp xếp hợp đồng theo ngày bắt đầu
            contracts = self.contract_ids.sorted(key=lambda c: c.date_start or fields.Date.today())
            start_row = 1  # Dòng 0 là header
            
            for idx, contract in enumerate(contracts):
                row_idx = start_row + idx
                
                # Thêm dòng nếu cần
                if row_idx >= len(work_table.rows):
                    work_table.add_row()
                
                row = work_table.rows[row_idx]
                
                # Cột 0: Từ tháng, năm đến tháng, năm
                if len(row.cells) > 0:
                    date_range = ''
                    if contract.date_start:
                        start_str = contract.date_start.strftime("%m/%Y")
                        if contract.date_end:
                            end_str = contract.date_end.strftime("%m/%Y")
                            date_range = f"{start_str} - {end_str}"
                        else:
                            date_range = f"{start_str} - Nay"
                    row.cells[0].text = date_range
                
                # Cột 1: Chức danh, chức vụ, đơn vị công tác
                if len(row.cells) > 1:
                    job_dept = []
                    if contract.job_id:
                        job_dept.append(contract.job_id.name)
                    if contract.department_id:
                        job_dept.append(contract.department_id.name)
                    row.cells[1].text = ', '.join(job_dept) if job_dept else ''

    def _save_and_return_attachment(self, doc, filename):
        """
        Lưu document Word và trả về action download
        """
        tmp_dir = tempfile.gettempdir()
        tmp_path = os.path.join(tmp_dir, filename)
        doc.save(tmp_path)

        with open(tmp_path, "rb") as f:
            data = base64.b64encode(f.read())

        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': data,
            'res_model': 'hr.employee',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
