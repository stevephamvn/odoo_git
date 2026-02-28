from odoo import models, fields, api
from odoo.exceptions import ValidationError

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
    
    # Trường Vị trí hồ sơ tài liệu
    x_vi_tri_ho_so_id = fields.Many2one(
        'xxbrc.category.detail',
        string="Vị trí hồ sơ tài liệu",
        domain=[('category_id.code', '=', 'DANH_MUC_VI_TRI')],
        help="Vị trí lưu trữ hồ sơ tài liệu của nhân viên"
    )
    
    # Trường Mã lưu hồ sơ nhân viên
    x_ma_luu_ho_so = fields.Char(
        string="Mã lưu hồ sơ nhân viên",
        help="Mã lưu trữ hồ sơ nhân viên"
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

    x_thanhphangiadinh = fields.Selection([
        ('tu_san', 'Tư sản'),
        ('tieu_tu_san', 'Tiểu tư sản'),
        ('cong_nhan', 'Công nhân'),
        ('dia_chu', 'Địa chủ'),
        ('trung_nong', 'Trung nông'),
        ('ban_nong', 'Bần nông'),
        ('tri_thuc', 'Trí thức'),
        ('can_bo', 'Cán bộ'),
        ('nong_dan', 'Nông dân'),
        ('tieu_thuong', 'Tiểu thương'),
        ('buon_ban', 'Buôn bán'),
        ('tieu_chu', 'Tiểu chủ'),
        ('dan_ngheo_thanh_thi', 'Dân nghèo thành thị'),
        ('co_nong', 'Cố nông'),
        ('phu_nong', 'Phú nông'),
        ('khac', 'Khác')
    ], string='Thành phần gia đình')

    x_nghenghieptruoc = fields.Selection([
        ('hoc_sinh_ptth', 'Học sinh phổ thông trung học'),
        ('dai_hoc_ra_truong', 'Đại học ra trường'),
        ('trung_cap_hoc_nghe', 'Trung cấp, học nghề ra trường'),
        ('bo_doi_chuyen_nganh', 'Bộ đội chuyển ngành'),
        ('don_vi_khac_nganh', 'Đơn vị khác Ngành chuyển đến'),
        ('that_nghiep', 'Thất nghiệp'),
        ('noi_tro', 'Nội trợ'),
        ('lao_dong_tu_do', 'Lao động tự do'),
        ('khac', 'Khác'),
        ('cao_dang_ra_truong', 'Cao đẳng ra trường'),
        ('cnkt_ra_truong', 'CNKT ra trường'),
        ('hoc_sinh_ptcs', 'Học sinh phổ thông cơ sở'),
        ('hoc_sinh_tieu_hoc', 'Học sinh tiểu học'),
        ('don_vi_trong_nganh', 'Đơn vị trong Ngành chuyển đến'),
        ('cong_an_chuyen_nganh', 'Công an chuyển ngành'),
        ('thac_si_ra_truong', 'Thạc sĩ ra trường'),
        ('tien_si_ra_truong', 'Tiến sĩ ra trường')
    ], string='Nghề nghiệp trước khi tuyển dụng')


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
    bank_acc_number = fields.Char(
        string="Số TK ngân hàng",
        related="bank_account_id.acc_number",
        readonly=True,
        store=False,
    )

    bank_name = fields.Many2one(
        "res.bank",
        string="Tên ngân hàng",
        related="bank_account_id.bank_id",
        readonly=True,
        store=False,
    )

    bank_branch = fields.Char(
        string="Chi nhánh",
        related="bank_account_id.branch_name",
        readonly=True,
        store=False,
    )

    bank_acc_holder_name = fields.Char(
        string="Chủ tài khoản",
        related="bank_account_id.acc_holder_name",
        readonly=True,
        store=False,
    )

    x_ngay_vao_dang = fields.Date(string='Ngày vào Đảng')
    x_ngay_vao_cong_doan = fields.Date(string='Ngày vào Công đoàn')
    x_ngay_vao_doan = fields.Date(string='Ngày vào Đoàn TNCSHCM')
    x_ngay_chinh_thuc = fields.Date(string='Ngày chính thức')
    x_ngay_nhap_ngu = fields.Date(string='Ngày nhập ngũ')
    x_ngay_xuat_ngu_ly_do = fields.Char(string='Ngày xuất ngũ (lý do)')

    # Method action_export_2c_98_word đã được chuyển sang file hr_employee_2c98_export.py
