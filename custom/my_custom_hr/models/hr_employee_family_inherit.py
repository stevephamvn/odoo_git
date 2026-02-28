from odoo import fields, models

class HrEmployeeFamily(models.Model):
    _inherit = "hr.employee.family"

    # Quan hệ gia đình
    relation = fields.Selection([
        ('bo', 'Bố'),
        ('me', 'Mẹ'),
        ('anh', 'Anh'),
        ('chi', 'Chị'),
        ('em_trai', 'Em trai'),
        ('em_gai', 'Em gái'),
        ('vo', 'Vợ'),
        ('chong', 'Chồng'),
        ('bo_vo_chong', 'Bố vợ (chồng)'),
        ('me_vo_chong', 'Mẹ vợ (chồng)'),
        ('con_trai', 'Con trai'),
        ('con_gai', 'Con gái'),
        ('anh_vo_chong', 'Anh vợ (chồng)'),
        ('chi_vo_chong', 'Chị vợ (chồng)'),
        ('em_trai_vo_chong', 'Em trai vợ (chồng)'),
        ('em_gai_vo_chong', 'Em gái vợ (chồng)'),
        ('bo_duong', 'Bố dượng'),
        ('me_ke', 'Mẹ kế'),
        ('bo_duong_vo_chong', 'Bố dượng vợ (chồng)'),
        ('me_ke_vo_chong', 'Mẹ kế vợ (chồng)'),
    ], string="Quan hệ gia đình", help="Mối quan hệ với nhân viên")

    # Chức danh công tác, nơi làm việc
    job_title_workplace = fields.Char(string="Chức danh công tác, nơi làm việc")

    # Nơi ở
    address = fields.Char(string="Nơi ở")

    # CMND/CCCD
    identification_id = fields.Char(string="CMND/CCCD")

    # Giới tính
    gender = fields.Selection([
        ('male', 'Nam'),
        ('female', 'Nữ'),
        ('other', 'Khác'),
    ], string="Giới tính")
