from odoo import models, fields, api

class HrContract(models.Model):
    _inherit = 'hr.contract'

    # --- CÁC TRƯỜNG LƯƠNG ---
    
    # 1. Lương hiện hưởng
    luong_hien_huong = fields.Monetary(string="Lương hiện hưởng")
    
    # 2. Lương khoán
    luong_khoan = fields.Monetary(string="Lương khoán")
    
    # 3. THÊM MỚI: Lương TTV
    luong_ttv = fields.Monetary(string="Lương TTV")

    # Thêm vào thời gian còn lại của hợp đồng
    days_left = fields.Integer(
        string="Số ngày còn lại",
        compute="_compute_days_left",
        store=False,  # để False cho nhẹ, lúc nào mở form/list sẽ tính
        help="Số ngày còn lại đến ngày kết thúc hợp đồng (date_end)."
    )
    
    # --- CÁC TRƯỜNG HỆ SỐ & GIẢM TRỪ ---
    
    he_so_k = fields.Float(string="Hệ số K")
    
    # Số người phụ thuộc - sẽ được tính từ module my_custom_hr
    so_nguoi_phu_thuoc = fields.Integer(
        string="Số người phụ thuộc được giảm trừ",
        default=0,
        help="Số lượng người phụ thuộc được tính giảm trừ thuế TNCN"
    )
    
    muc_giam_tru = fields.Integer(
        string="Mức giảm trừ trên 1 người",
        default=4400000,
        help="Mức giảm trừ thuế TNCN cho mỗi người phụ thuộc (VNĐ/tháng)"
    )
    
    @api.constrains('so_nguoi_phu_thuoc', 'muc_giam_tru')
    def _check_non_negative(self):
        """Đảm bảo các giá trị không âm"""
        for record in self:
            if record.so_nguoi_phu_thuoc < 0:
                raise models.ValidationError("Số người phụ thuộc không được âm!")
            if record.muc_giam_tru < 0:
                raise models.ValidationError("Mức giảm trừ không được âm!")
    
    @api.onchange('so_nguoi_phu_thuoc')
    def _onchange_so_nguoi_phu_thuoc(self):
        """Tự động set mức giảm trừ = 0 khi không có người phụ thuộc"""
        if self.so_nguoi_phu_thuoc == 0:
            self.muc_giam_tru = 0
        elif self.muc_giam_tru == 0:
            # Khôi phục giá trị mặc định khi có người phụ thuộc
            self.muc_giam_tru = 4400000

    @api.depends('date_end')
    def _compute_days_left(self):
        """Tính số ngày còn lại đến khi hết hợp đồng"""
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.date_end:
                delta = (rec.date_end - today).days
                rec.days_left = delta
            else:
                rec.days_left = 0
