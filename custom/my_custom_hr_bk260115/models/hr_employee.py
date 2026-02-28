from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
import os
import base64
from docx import Document

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    
    # 1. Thêm trường Nơi cấp (kiểu văn bản)
    x_identification_issue_place = fields.Char(string="Nơi cấp CCCD")

    # 2. Thêm trường Ngày cấp (kiểu ngày tháng)
    x_identification_issue_date = fields.Date(string="Ngày cấp CCCD")

    # 3. Thêm trường Nơi cấp SSNID (kiểu văn bản)
    x_ssnid_issue_place = fields.Char(string="Nơi cấp BHXH")

    # 4. Thêm trường Ngày cấp SSNID (kiểu ngày tháng)
    x_ssnid_issue_date = fields.Date(string="Ngày cấp BHXH")
    
    # Trường Chức vụ Đảng: chọn từ chi tiết danh mục thuộc header có code 'chuc_vu_dang'
    x_chuc_vu_dang_id = fields.Many2one(
        'xxbrc.category.detail',
        string="Chức vụ Đảng",
        domain=[('category_id.code', '=', 'CHUC_VU_DANG')],
    )
    # Chức vụ Công đoàn: chọn từ chi tiết danh mục thuộc header có code 'CHUC_VU_CONG_DOAN'
    x_chuc_vu_cong_doan_id = fields.Many2one(
        'xxbrc.category.detail',
        string="Chức vụ Công đoàn",
        domain=[('category_id.code', '=', 'CHUC_VU_CONG_DOAN')],
    )
    x_chuc_vu_doan_tncs_hcm = fields.Selection(
        [
            ('bi_thu', 'Bí thư'),
            ('pho_bi_thu', 'Phó bí thư'),
            ('uy_vien_btv', 'Ủy viên BTV'),
            ('uy_vien_bch', 'Ủy viên BCH'),
            ('doan_vien', 'Đoàn viên'),
        ],
        string="Chức vụ Đoàn TNCS Hồ Chí Minh",
    )

    # Trường Chức vụ Hội CCB: chọn từ chi tiết danh mục thuộc header có code 'CHUC_VU_HOI_CCB'
    x_chuc_vu_hoi_ccb = fields.Selection(
        [
            ('chu_tich', 'Chủ tịch'),
            ('pho_chu_tich', 'Phó Chủ tịch'),
        ],
        string="Chức vụ Hội CCB",
    )

    # Trường trạng thái: chọn từ chi tiết danh mục thuộc header có code 'LIST_TRANG_THAI'
    x_trang_thai_id = fields.Many2one(
        'xxbrc.category.detail',
        string="Trạng thái",
        domain=[('category_id.code', '=', 'LIST_TRANG_THAI')],
    )
    # Trường Nguyên quán
    x_nguyen_quan = fields.Char(string="Nguyên quán")

    # Trường Tôn giáo
    x_ton_giao = fields.Char(string="Tôn giáo")

    # Trường Dân tộc
    x_dan_toc = fields.Char(string="Dân tộc")

    # Trường trình độ văn hóa (Selection)
    x_trinh_do_van_hoa = fields.Selection(
        [
            ('12_12', '12/12'),
            ('10_12', '10/12'),
            ('9_12', '9/12'),
            ('khac', 'Khác'),
        ],
        string='Trình độ văn hóa'
    )

    # Trình độ chuyên môn nghiệp vụ (Selection)
    x_trinh_do_chuyen_mon = fields.Selection(
        [
            ('tien_sy', 'Tiến sĩ'),
            ('thac_sy', 'Thạc sĩ'),
            ('dai_hoc', 'Đại học'),
            ('cao_dang', 'Cao đẳng'),
            ('trung_cap', 'Trung cấp'),
            ('cong_nhan_lanh_nghe', 'Công nhân lành nghề'),
            ('so_cap', 'Sơ cấp'),
            ('khac', 'Khác'),
        ],
        string="Trình độ chuyên môn nghiệp vụ"
    )

    # Loại hình đào tạo (Selection)
    x_loai_hinh_dao_tao = fields.Selection(
        [
            ('chinh_quy', 'Chính quy'),
            ('tai_chuc', 'Tại chức'),
            ('du_hoc', 'Du học'),
            ('tu_hoc', 'Tự học'),
            ('khac', 'Khác'),
        ],
        string="Loại hình đào tạo"
    )

    # Loại tốt nghiệp (Selection)
    x_loai_tot_nghiep = fields.Selection(
        [
            ('gioi', 'Giỏi'),
            ('kha', 'Khá'),
            ('trung_binh', 'Trung bình'),
            ('dat', 'Đạt'),
            ('khac', 'Khác'),
        ],
        string="Loại tốt nghiệp"
    )

    # Trình độ chính trị (Selection)
    x_trinh_do_chinh_tri = fields.Selection(
        [
            ('cao_cap', 'Cao cấp'),
            ('cu_nhan', 'Cử nhân'),
            ('trung_cap', 'Trung cấp'),
            ('so_cap', 'Sơ cấp'),
            ('khac', 'Khác'),
        ],
        string="Trình độ chính trị"
    )

    # Học hàm (Selection)
    x_hoc_ham = fields.Selection(
        [
            ('giao_su', 'Giáo sư'),
            ('pho_giao_su', 'Phó Giáo sư'),
            ('khong', 'Không'),
        ],
        string="Học hàm"
    )
     # Bổ sung lại field certificate
    certificate = fields.Selection(
        [
            
            ('graduate', 'Cử nhân'),
            ('engineer', 'Kỹ sư'),
            ('master', 'Thạc sĩ'),
            ('doctor', 'Tiến sĩ'),
            ('intermediate', 'Trung cấp'),
            ('college', 'Cao đẳng'),
            ('high_school', 'Phổ thông'),
            ('other', 'Khác'),
        ],
        string="Bằng cấp"
    )

    # trình độ ngoại ngữ nhập text
    x_trinh_do_ngoai_ngu = fields.Char(string="Trình độ ngoại ngữ")

    # chuyên ngành nhập text
    x_chuyen_nganh = fields.Char(string="Chuyên ngành")

    # --- ĐỊA CHỈ THƯỜNG TRÚ (HKTT) ---
    x_hk_street = fields.Char(string='Số nhà, Đường (HKTT)')
    x_hk_country_id = fields.Many2one(
        'res.country',
        string='Quốc gia (HKTT)',
        default=lambda self: self.env.ref('base.vn', raise_if_not_found=False),
    )
    x_hk_city_id = fields.Many2one(
        'res.country.state',
        string='Tỉnh/Thành phố (HKTT)',
        domain="[('country_id', '=', x_hk_country_id), ('is_active', '=', True)]",
        context="{'default_country_id': x_hk_country_id}",
    )
    x_hk_district_id = fields.Many2one('res.district', string='Quận/Huyện (HKTT)')
    x_hk_ward_id = fields.Many2one('res.ward', string='Phường/Xã (HKTT)')

    # --- ĐỊA CHỈ TẠM TRÚ ---
    x_tt_street = fields.Char(string='Số nhà, Đường (Tạm trú)')
    x_tt_country_id = fields.Many2one(
        'res.country',
        string='Quốc gia (Tạm trú)',
        default=lambda self: self.env.ref('base.vn', raise_if_not_found=False),
    )
    x_tt_city_id = fields.Many2one(
        'res.country.state',
        string='Tỉnh/Thành phố (Tạm trú)',
        domain="[('country_id', '=', x_tt_country_id), ('is_active', '=', True)]",
        context="{'default_country_id': x_tt_country_id}",
    )
    x_tt_district_id = fields.Many2one('res.district', string='Quận/Huyện (Tạm trú)')
    x_tt_ward_id = fields.Many2one('res.ward', string='Phường/Xã (Tạm trú)')
    x_is_temporary_residence = fields.Boolean(string='Có tạm trú', default=False)

    #fix x_identification giới hạn 12 số
    @api.constrains('x_identification')
    def _check_x_identification(self):
        for rec in self:
            if rec.x_identification and len(rec.x_identification) != 12:
                raise ValidationError("Mã CCCD phải có 12 số")
                
    @api.onchange('x_is_temporary_residence')
    def _onchange_temporary_residence(self):
        if not self.x_is_temporary_residence:
            self.x_tt_street = False
            self.x_tt_country_id = False
            self.x_tt_city_id = False
            self.x_tt_ward_id = False
    @api.constrains('x_is_temporary_residence')
    def _check_temporary_residence(self):
        for rec in self:
            if rec.x_is_temporary_residence and not rec.x_tt_street:
                raise ValidationError(
                    'Vui lòng nhập địa chỉ tạm trú khi đã chọn "Có tạm trú".'
                )

    x_bank_id = fields.Many2one(
        'res.bank',
        string='Tên ngân hàng'
    )
    x_ngay_vao_dang = fields.Date(string='Ngày vào Đảng')
    x_ngay_vao_cong_doan = fields.Date(string='Ngày vào Công đoàn')
    x_ngay_vao_doan = fields.Date(string='Ngày vào Đoàn TNCSHCM')

    def action_export_2c_98_word(self):
        self.ensure_one()

        template_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'static', 'template', '2C-TCTW-98.docx'
        )

        if not os.path.exists(template_path):
            raise UserError("Không tìm thấy file mẫu 2C-98.")

        doc = Document(template_path)

        # helper replace
        def replace(text_old, text_new):
            for p in doc.paragraphs:
                if text_old in p.text:
                    p.text = p.text.replace(text_old, text_new or '')
        
        # helper to get selection label
        def get_selection_label(field_name, field_value):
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
        # Bổ sung certificate
        
        replace(
            "{{HOC_VI}}",
            get_selection_label('certificate', self.certificate)
        )

        # Bổ sung trình độ ngoại ngữ
        replace(
            "{{NGOAI_NGU}}",
            self.x_trinh_do_ngoai_ngu or ""
        )

        # Bổ sung chuyên ngành
        replace(
            "{{CHUYEN_NGANH}}",
            self.x_chuyen_nganh or ""
        )
        # =========================
        # CÔNG TÁC – ĐƠN VỊ
        # =========================
        replace(
            "{{CHUC_VU_HIEN_NAY}}",
            self.job_id and self.job_id.name
        )
        replace("{{NGHE_NGHIEP}}", self.job_title)

        replace(
            "{{DON_VI_CONG_TAC}}",
            self.department_id and self.department_id.complete_name
        )

        replace(
            "{{NGAY_VAO_LAM}}",
            self.joining_date and self.joining_date.strftime("%d/%m/%Y")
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


        # save temp - sử dụng tempfile để tương thích đa nền tảng
        import tempfile
        output = f"2C_98_{self.name}.docx"
        tmp_dir = tempfile.gettempdir()
        tmp_path = os.path.join(tmp_dir, output)
        doc.save(tmp_path)

        with open(tmp_path, "rb") as f:
            data = base64.b64encode(f.read())

        attachment = self.env['ir.attachment'].create({
            'name': output,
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