from odoo import models, fields

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # 1. Thêm trường Nơi cấp (kiểu văn bản)
    x_identification_issue_place = fields.Char(string="Nơi cấp CMND/ CCCD")

    # 2. Thêm trường Ngày cấp (kiểu ngày tháng)
    x_identification_issue_date = fields.Date(string="Ngày cấp CMND/ CCCD")

    # 3. Thêm trường Nơi cấp SSNID (kiểu văn bản)
    x_ssnid_issue_place = fields.Char(string="Nơi cấp SSNID")

    # 4. Thêm trường Ngày cấp SSNID (kiểu ngày tháng)
    x_ssnid_issue_date = fields.Date(string="Ngày cấp SSNID")
    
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

    x_bank_id = fields.Many2one(
        'res.bank',
        string='Tên ngân hàng'
    )
    x_ngay_vao_dang = fields.Date(string='Ngày vào Đảng')
    x_ngay_vao_cong_doan = fields.Date(string='Ngày vào Công đoàn')
    x_ngay_vao_doan = fields.Date(string='Ngày vào Đoàn TNCSHCM')