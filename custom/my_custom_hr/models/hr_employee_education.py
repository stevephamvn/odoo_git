from odoo import fields, models

class HrEmployee(models.Model):
    _inherit = "hr.employee"

    x_education_line_ids = fields.One2many(
        comodel_name="hr.employee.education.line",
        inverse_name="employee_id",
        string="Quá trình học tập",
    )


class HrEmployeeEducationLine(models.Model):
    _name = "hr.employee.education.line"
    _description = "HR Employee Education Line"
    _order = "id asc"

    employee_id = fields.Many2one("hr.employee", required=True, ondelete="cascade", index=True)

    

    # Nội dung chính
    school_name = fields.Char(string="Trường đào tạo", required=True)
    major = fields.Char(string="Ngành đào tạo")

    # Danh mục/selection (bền + dễ nhập)
    level = fields.Selection(
        [
            ("pt", "Phổ thông"),
            ("tc", "Trung cấp"),
            ("cd", "Cao đẳng"),
            ("dh", "Đại học"),
            ("ths", "Thạc sĩ"),
            ("ts", "Tiến sĩ"),
            ("khac", "Khác"),
        ],
        string="Trình độ",
    )
    
    degree = fields.Selection(
        [
            ("ts_kh", "Tiến sĩ KH"),
            ("ts", "Tiến sĩ"),
            ("ths", "Thạc sĩ"),
            ("ks", "Kỹ sư"),
            ("cn", "Cử nhân"),
            ("cn_cd", "Cử nhân Cao đẳng"),
            ("bs", "Bác sĩ"),
            ("ds", "Dược sĩ"),
            ("tu_tai", "Tú tài"),
            ("cong_nhan", "Công nhân"),
            ("khac", "Khác"),
            ("tc", "Trung cấp"),
            ("ks_th", "Kỹ sư thực hành"),
        ],
        string="Học vị",
    )
    study_form = fields.Selection(
        [
            ("chinh_quy", "Chính quy"),
            ("tai_chuc", "Tại chức"),
            ("tu_xa", "Từ xa"),
            ("vua_hoc_vua_lam", "Vừa học vừa làm"),
            ("khac", "Khác"),
        ],
        string="Hình thức",
    )

    graduation_year = fields.Integer(string="Năm tốt nghiệp")
    certificate_type = fields.Selection(
        [
            ("bang_tot_nghiep", "Bằng tốt nghiệp"),
            ("chung_chi", "Chứng chỉ"),
            ("bang_cap_khac", "Bằng cấp khác"),
        ],
        string="Loại bằng",
    )

    # File đính kèm
    attachment_ids = fields.Many2many(
        "ir.attachment",
        "hr_edu_line_ir_attachment_rel",
        "edu_line_id",
        "attachment_id",
        string="File",
    )
