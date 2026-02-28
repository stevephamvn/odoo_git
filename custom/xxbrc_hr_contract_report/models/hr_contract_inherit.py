# -*- coding: utf-8 -*-
"""
Module xuất hợp đồng lao động ra file Word
Tham khảo từ hr_employee_2c98_export.py
"""
from odoo import models, fields, api
from odoo.exceptions import UserError
import os
import base64
import tempfile
import re


class HrContractReport(models.Model):
    """Kế thừa hr.contract để bổ sung chức năng in hợp đồng theo mẫu Word"""
    _inherit = 'hr.contract'

    # ============================================
    # THÔNG TIN BỔ SUNG CHO HỢP ĐỒNG
    # ============================================
    
    # Bậc lương - liên kết đến danh mục
    salary_grade_id = fields.Many2one(
        'hr.salary.grade',
        string="Bậc lương",
        help="Chọn bậc lương từ danh mục"
    )
    
    # Giữ lại field cũ để tương thích (deprecated)
    salary_grade = fields.Char(
        string="Bậc lương (cũ)",
        help="Trường này đã được thay thế bởi salary_grade_id"
    )

    # ============================================
    # XUẤT HỢP ĐỒNG RA FILE WORD THEO MẪU
    # ============================================

    def action_export_contract_word(self):
        """
        Xuất hợp đồng lao động ra file Word theo template nhân viên
        """
        return self._export_contract_with_template('hop_dong_phong_ban_no_table.docx')

    def action_export_contract_word_leader(self):
        """
        Xuất hợp đồng lao động ra file Word theo template lãnh đạo (Phó phòng)
        """
        return self._export_contract_with_template('hop_dong_phong_ban_PhoPhong.docx')

    def _export_contract_with_template(self, template_name):
        """
        Xuất hợp đồng lao động ra file Word theo template được chỉ định
        Sử dụng các placeholder trong template docx
        """
        self.ensure_one()

        try:
            from docx import Document
        except ImportError:
            raise UserError("Vui lòng cài đặt thư viện python-docx: pip install python-docx")

        # Tìm file template
        template_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'static', 'src', 'template', template_name
        )

        if not os.path.exists(template_path):
            raise UserError(f"Không tìm thấy file mẫu hợp đồng tại: {template_path}")

        doc = Document(template_path)

        # =========================
        # HELPER FUNCTIONS - XỬ LÝ RUNS BỊ TÁCH
        # =========================
        
        def replace_text_in_runs(runs, search_text, replace_text):
            """
            Thay thế text trong danh sách runs, xử lý trường hợp text bị tách qua nhiều runs
            """
            if not runs:
                return False
            
            # Ghép tất cả text từ các runs
            full_text = ''.join(run.text for run in runs)
            
            if search_text not in full_text:
                return False
            
            # Thay thế
            new_text = full_text.replace(search_text, replace_text or '')
            
            # Xóa text trong tất cả runs
            for run in runs:
                run.text = ''
            
            # Đặt text mới vào run đầu tiên
            if runs:
                runs[0].text = new_text
            
            return True
        
        def replace_in_paragraph(paragraph, search_text, replace_text):
            """Thay thế trong paragraph"""
            return replace_text_in_runs(paragraph.runs, search_text, replace_text)
        
        def replace_in_table(table, search_text, replace_text):
            """Thay thế trong table"""
            replaced = False
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if replace_in_paragraph(paragraph, search_text, replace_text):
                            replaced = True
            return replaced
        
        def replace(search_text, replace_text):
            """Thay thế trong toàn bộ document"""
            # Thay trong paragraphs
            for paragraph in doc.paragraphs:
                replace_in_paragraph(paragraph, search_text, replace_text)
            
            # Thay trong tables
            for table in doc.tables:
                replace_in_table(table, search_text, replace_text)
            
            # Thay trong headers
            for section in doc.sections:
                for paragraph in section.header.paragraphs:
                    replace_in_paragraph(paragraph, search_text, replace_text)
                for paragraph in section.footer.paragraphs:
                    replace_in_paragraph(paragraph, search_text, replace_text)

        employee = self.employee_id

        # =========================
        # THÔNG TIN NHÂN VIÊN (BÊN B)
        # =========================
        replace("{{HO_TEN}}", employee.name)
        
        replace(
            "{{NGAY_SINH}}",
            employee.birthday and employee.birthday.strftime("%d/%m/%Y")
        )
        replace(
            "{{NGAY_SINH_NGAY}}",
            str(employee.birthday.day) if employee.birthday else ''
        )
        replace(
            "{{NGAY_SINH_THANG}}",
            str(employee.birthday.month) if employee.birthday else ''
        )
        replace(
            "{{NGAY_SINH_NAM}}",
            str(employee.birthday.year) if employee.birthday else ''
        )
        
        replace("{{NOI_SINH}}", employee.place_of_birth)
        
        # Địa chỉ thường trú - ghép từ các trường private address
        address_parts = []
        if employee.private_street:
            address_parts.append(employee.private_street)
        if employee.private_street2:
            address_parts.append(employee.private_street2)
        if employee.private_city:
            address_parts.append(employee.private_city)
        if employee.private_state_id:
            address_parts.append(employee.private_state_id.name)
        if employee.private_country_id:
            address_parts.append(employee.private_country_id.name)
        permanent_address = ', '.join(address_parts) if address_parts else ''
        
        replace("{{DIA_CHI_THUONG_TRU}}", permanent_address)
        replace("{{DIA_CHI_DUONG}}", employee.private_street)
        replace("{{DIA_CHI_DUONG2}}", employee.private_street2)
        replace("{{DIA_CHI_THANH_PHO}}", employee.private_city)
        replace("{{DIA_CHI_TINH}}", employee.private_state_id and employee.private_state_id.name)
        replace("{{DIA_CHI_QUOC_GIA}}", employee.private_country_id and employee.private_country_id.name)

        # =========================
        # GIẤY TỜ PHÁP LÝ (LẤY TỪ NHÂN VIÊN)
        # =========================
        replace("{{CCCD}}", employee.identification_id)
        replace("{{SO_CCCD}}", employee.identification_id)
        
        # Nơi cấp và ngày cấp CCCD - lấy từ hr.employee (my_custom_hr)
        cccd_issue_place = getattr(employee, 'x_identification_issue_place', None)
        cccd_issue_date = getattr(employee, 'x_identification_issue_date', None)
        
        replace("{{NOI_CAP_CCCD}}", cccd_issue_place)
        replace(
            "{{NGAY_CAP_CCCD}}",
            cccd_issue_date and cccd_issue_date.strftime("%d/%m/%Y")
        )
        replace(
            "{{NGAY_CAP_CCCD_NGAY}}",
            str(cccd_issue_date.day) if cccd_issue_date else ''
        )
        replace(
            "{{NGAY_CAP_CCCD_THANG}}",
            str(cccd_issue_date.month) if cccd_issue_date else ''
        )
        replace(
            "{{NGAY_CAP_CCCD_NAM}}",
            str(cccd_issue_date.year) if cccd_issue_date else ''
        )

        # =========================
        # THÔNG TIN CÁ NHÂN KHÁC
        # =========================
        # Giới tính
        gender_label = None
        if employee.gender:
            gender_selection = employee._fields['gender'].get_description(employee.env).get('selection', [])
            gender_label = dict(gender_selection).get(employee.gender)
        replace("{{GIOI_TINH}}", gender_label)
        
        replace("{{QUOC_TICH}}", employee.country_id and employee.country_id.name or 'Việt Nam')
        replace("{{DAN_TOC}}", getattr(employee, 'x_dan_toc', None))
        replace("{{DIEN_THOAI}}", employee.private_phone or employee.mobile_phone)
        replace("{{EMAIL}}", employee.private_email or employee.work_email)
        replace("{{MA_NHAN_VIEN}}", getattr(employee, 'x_manhanvien', None))

        # =========================
        # THÔNG TIN HỢP ĐỒNG
        # =========================
        replace("{{SO_HOP_DONG}}", self.name)
        replace("{{MA_HOP_DONG}}", self.name)
        replace("{{LOAI_HOP_DONG}}", self.contract_type_id2 and self.contract_type_id2.name)

        # Ngày bắt đầu
        replace(
            "{{NGAY_BAT_DAU}}",
            self.date_start and self.date_start.strftime("%d/%m/%Y")
        )
        replace(
            "{{TU_NGAY}}",
            self.date_start and self.date_start.strftime("%d/%m/%Y")
        )
        replace(
            "{{TU_NGAY_NGAY}}",
            str(self.date_start.day) if self.date_start else ''
        )
        replace(
            "{{TU_NGAY_THANG}}",
            str(self.date_start.month) if self.date_start else ''
        )
        replace(
            "{{TU_NGAY_NAM}}",
            str(self.date_start.year) if self.date_start else ''
        )

        # Ngày kết thúc
        replace(
            "{{NGAY_KET_THUC}}",
            self.date_end and self.date_end.strftime("%d/%m/%Y") or 'Không xác định'
        )
        replace(
            "{{DEN_NGAY}}",
            self.date_end and self.date_end.strftime("%d/%m/%Y") or 'Không xác định'
        )
        replace(
            "{{DEN_NGAY_NGAY}}",
            str(self.date_end.day) if self.date_end else '...'
        )
        replace(
            "{{DEN_NGAY_THANG}}",
            str(self.date_end.month) if self.date_end else '...'
        )
        replace(
            "{{DEN_NGAY_NAM}}",
            str(self.date_end.year) if self.date_end else '...'
        )

        # Ngày ký hợp đồng (ngày hiện tại)
        from datetime import date
        today = date.today()
        replace("{{NGAY_KY}}", today.strftime("%d/%m/%Y"))
        replace("{{NGAY_KY_NGAY}}", str(today.day))
        replace("{{NGAY_KY_THANG}}", str(today.month))
        replace("{{NGAY_KY_NAM}}", str(today.year))

        # Thử việc
        replace(
            "{{NGAY_HET_THU_VIEC}}",
            self.trial_date_end and self.trial_date_end.strftime("%d/%m/%Y")
        )

        # =========================
        # THÔNG TIN CÔNG VIỆC
        # =========================
        replace("{{CHUC_VU}}", self.job_id and self.job_id.name)
        replace("{{VI_TRI}}", self.job_id and self.job_id.name)
        replace("{{PHONG_BAN}}", self.department_id and self.department_id.name)
        replace("{{DON_VI}}", self.department_id and self.department_id.name)
        replace("{{CONG_TY}}", self.company_id and self.company_id.name)
        work_location = getattr(self, 'work_location', None) or (self.company_id and self.company_id.name)
        replace("{{DIA_DIEM_LAM_VIEC}}", work_location)

        # =========================
        # THÔNG TIN LƯƠNG
        # =========================
        replace("{{MUC_LUONG}}", '{:,.0f}'.format(self.wage or 0))
        replace("{{LUONG_CO_BAN}}", '{:,.0f}'.format(self.wage or 0))
        
        # Lương từ module xxbrc_hr_contract
        luong_hien_huong = getattr(self, 'luong_hien_huong', 0) or 0
        luong_khoan = getattr(self, 'luong_khoan', 0) or 0
        luong_ttv = getattr(self, 'luong_ttv', 0) or 0
        he_so_k = getattr(self, 'he_so_k', 0) or 0
        
        replace("{{LUONG_HIEN_HUONG}}", '{:,.0f}'.format(luong_hien_huong))
        replace("{{LUONG_KHOAN}}", '{:,.0f}'.format(luong_khoan))
        replace("{{LUONG_TTV}}", '{:,.0f}'.format(luong_ttv))
        replace("{{HE_SO_K}}", str(he_so_k) if he_so_k else '')
        
        # Thông tin bậc lương từ danh mục
        grade_info = self.salary_grade_id
        replace("{{BAC_LUONG}}", grade_info.grade if grade_info else self.salary_grade)
        replace("{{BAC}}", grade_info.grade if grade_info else self.salary_grade)
        replace("{{MA_BAC}}", grade_info.code if grade_info else '')
        replace("{{CHUC_VU_BAC}}", grade_info.position if grade_info else '')
        
        # Tính hệ số bậc dạng "bậc/tổng số bậc cùng chức vụ" (ví dụ: 1/6, 1/8)
        he_so_bac_value = ''
        if grade_info and grade_info.grade and grade_info.position:
            # Đếm tổng số bậc có cùng chức vụ (position)
            total_grades = self.env['hr.salary.grade'].search_count([
                ('position', '=', grade_info.position),
                ('active', '=', True)
            ])
            if total_grades > 0:
                he_so_bac_value = f"{grade_info.grade}/{total_grades}"
        replace("{{HE_SO_BAC}}", he_so_bac_value)

        # Lương bằng chữ
        replace("{{LUONG_BANG_CHU}}", '{:,.0f} đồng'.format(self.wage or 0))

        # =========================
        # THÔNG TIN CÔNG TY (BÊN A)
        # =========================
        replace("{{TEN_CONG_TY}}", self.company_id and self.company_id.name)
        replace("{{DIA_CHI_CONG_TY}}", self.company_id and self.company_id.street)
        replace("{{DIEN_THOAI_CONG_TY}}", self.company_id and self.company_id.phone)
        replace("{{EMAIL_CONG_TY}}", self.company_id and self.company_id.email)
        replace("{{MA_SO_THUE}}", self.company_id and self.company_id.vat)

        # Người đại diện công ty
        replace("{{NGUOI_DAI_DIEN}}", self.hr_responsible_id and self.hr_responsible_id.name)

        # =========================
        # LƯU FILE VÀ TRẢ VỀ
        # =========================
        return self._save_and_return_attachment(doc, f"Hop_dong_{employee.name}_{self.name}.docx")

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
            'res_model': 'hr.contract',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
