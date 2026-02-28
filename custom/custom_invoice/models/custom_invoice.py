# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError

class CustomInvoice(models.Model):
    """
    Model quản lý hóa đơn tùy chỉnh
    Workflow: draft -> posted
    Business Rules:
    - Không cho phép edit/delete khi đã posted
    - Require wizard confirmation để unpost
    """
    _name = 'custom.invoice'
    _description = 'Hóa đơn tùy chỉnh'
    _order = 'date desc, id desc'  # Sắp xếp mới nhất lên đầu
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Optional: Thêm tracking & activities

    # ===========================
    # FIELDS DEFINITION
    # ===========================
    
    name = fields.Char(
        string='Số Hóa đơn',
        required=True,
        copy=False,       # Không copy số HĐ khi duplicate
        readonly=True,    # Chỉ system được tạo
        default='New',
        index=True,       # Index để search nhanh
        tracking=True     # Track thay đổi trong chatter
    )

    partner_id = fields.Many2one(
        'res.partner',
        string='Khách hàng',
        required=True,              # Bắt buộc nhập
        ondelete='restrict',        # Không cho xóa partner có HĐ
        tracking=True,
        index=True
    )

    date = fields.Date(
        string='Ngày hóa đơn',
        required=True,
        default=fields.Date.context_today,  # Fix: Dùng Date thay vì Datetime
        tracking=True,
        index=True  # Index cho query theo date
    )

    state = fields.Selection(
        selection=[
            ('draft', 'Nháp'),
            ('posted', 'Đã xác nhận'),
            ('cancel', 'Đã hủy')  # Optional: Thêm state cancel
        ],
        string='Trạng thái',
        default='draft',
        required=True,
        tracking=True,
        copy=False  # Không copy state khi duplicate
    )

    invoice_line_ids = fields.One2many(
        'custom.invoice.line',
        'invoice_id',
        string='Chi tiết hóa đơn',
        copy=True  # Copy lines khi duplicate
    )

    # Optional: Computed field cho tổng tiền
    amount_total = fields.Monetary(
        string='Tổng tiền',
        compute='_compute_amount_total',
        store=True,  # Lưu vào DB để tối ưu performance
        currency_field='company_currency_id'
    )

    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        required=True
    )

    company_currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        string='Tiền tệ công ty',
        readonly=True
    )

    # ===========================
    # COMPUTE METHODS
    # ===========================

    @api.depends('invoice_line_ids.subtotal')
    def _compute_amount_total(self):
        """
        Tính tổng tiền từ các line items
        Auto-recalculate khi line items thay đổi
        """
        for record in self:
            record.amount_total = sum(
                record.invoice_line_ids.mapped('subtotal')
            )

    # ===========================
    # CRUD METHODS
    # ===========================

    @api.model
    def create(self, vals):
        """
        Override create để auto-generate số hóa đơn
        Format: INV/00001, INV/00002...
        """
        # Generate số HĐ nếu chưa có
        if vals.get('name', 'New') == 'New':
            sequence = self.env['ir.sequence'].next_by_code('custom.invoice')
            if not sequence:
                raise UserError(
                    "Lỗi hệ thống: Chưa cấu hình sequence cho hóa đơn! "
                    "Vui lòng liên hệ quản trị viên."
                )
            vals['name'] = sequence
        
        # Call super để tạo record
        invoice = super(CustomInvoice, self).create(vals)
        
        # Optional: Log activity sau khi tạo
        # invoice.message_post(body="Hóa đơn đã được tạo")
        
        return invoice

    def write(self, vals):
        """
        Override write để chặn chỉnh sửa hóa đơn đã posted
        CHỈ cho phép thay đổi state (để unpost được)
        
        Args:
            vals (dict): Dictionary chứa các field cần update
            
        Raises:
            UserError: Khi cố gắng edit field khác ngoài 'state'
        """
        # Lọc các records đang ở trạng thái posted
        posted_records = self.filtered(lambda r: r.state == 'posted')
        
        # Kiểm tra nếu có thay đổi trên posted records
        if posted_records and vals:
            # Whitelist: Các field được phép sửa khi posted
            allowed_fields = {'state'}  # Chỉ cho phép đổi state
            
            # Lấy list các field đang được update
            modified_fields = set(vals.keys())
            
            # Tìm các field không được phép
            forbidden_fields = modified_fields - allowed_fields
            
            if forbidden_fields:
                raise UserError(
                    "❌ Không thể chỉnh sửa hóa đơn đã xác nhận!\n\n"
                    f"Các trường bị khóa: {', '.join(forbidden_fields)}\n\n"
                    "💡 Vui lòng Unpost hóa đơn trước khi chỉnh sửa."
                )
        
        # Thực hiện update
        return super(CustomInvoice, self).write(vals)

    def unlink(self):
        """
        Override unlink để chặn xóa hóa đơn đã posted
        Data protection: Chỉ cho phép xóa draft invoices
        
        Raises:
            UserError: Khi cố gắng xóa posted invoice
        """
        # Check nếu có bất kỳ record nào đã posted
        if any(record.state == 'posted' for record in self):
            raise UserError(
                "❌ Không thể xóa hóa đơn đã xác nhận!\n\n"
                "💡 Bạn có thể Unpost hóa đơn về trạng thái Nháp trước khi xóa."
            )
        
        # Cho phép xóa draft invoices
        return super(CustomInvoice, self).unlink()

    # ===========================
    # CONSTRAINT METHODS
    # ===========================

    @api.constrains('invoice_line_ids')
    def _check_invoice_lines(self):
        """
        Validation: Đảm bảo có ít nhất 1 line khi posted
        Chạy tự động khi invoice_line_ids thay đổi
        """
        for record in self:
            if record.state == 'posted' and not record.invoice_line_ids:
                raise ValidationError(
                    "Hóa đơn đã xác nhận phải có ít nhất một dòng chi tiết!"
                )

    # ===========================
    # ACTION METHODS
    # ===========================

    def action_post(self):
        """
        Xác nhận hóa đơn: draft -> posted
        
        Validations:
        1. Check partner_id exists
        2. Check date exists
        3. Check có ít nhất 1 line
        4. Validate từng line: product, currency, quantity, price
        
        Raises:
            UserError: Khi validation fail
        """
        for record in self:
            # === Validation 1: Khách hàng ===
            if not record.partner_id:
                raise UserError(
                    "⚠️ Vui lòng chọn Khách hàng trước khi xác nhận!"
                )
            
            # === Validation 2: Ngày hóa đơn ===
            if not record.date:
                raise UserError(
                    "⚠️ Vui lòng nhập Ngày hóa đơn trước khi xác nhận!"
                )
            
            # === Validation 3: Line items ===
            if not record.invoice_line_ids:
                raise UserError(
                    "⚠️ Vui lòng thêm ít nhất một dòng chi tiết hóa đơn!"
                )
            
            # === Validation 4: Chi tiết từng line ===
            for line in record.invoice_line_ids:
                # Check product
                if not line.product_id:
                    raise UserError(
                        "⚠️ Vui lòng chọn Sản phẩm cho tất cả các dòng!"
                    )
                
                # Check currency
                if not line.currency_id:
                    raise UserError(
                        f"⚠️ Vui lòng chọn Tiền tệ cho sản phẩm '{line.product_id.name}'!"
                    )
                
                # Check quantity > 0
                if line.quantity <= 0:
                    raise UserError(
                        f"⚠️ Số lượng của sản phẩm '{line.product_id.name}' phải lớn hơn 0!\n"
                        f"Giá trị hiện tại: {line.quantity}"
                    )
                
                # Check price > 0
                if line.price_unit <= 0:
                    raise UserError(
                        f"⚠️ Đơn giá của sản phẩm '{line.product_id.name}' phải lớn hơn 0!\n"
                        f"Giá trị hiện tại: {line.price_unit}"
                    )
            
            # === All validations passed ===
            # Chuyển state sang posted
            record.state = 'posted'
            
            # Optional: Log message vào chatter
            record.message_post(
                body=f"✅ Hóa đơn đã được xác nhận bởi {self.env.user.name}",
                subject="Hóa đơn đã xác nhận"
            )

    def action_reset_draft(self):
        """
        Mở wizard xác nhận trước khi unpost
        
        Returns:
            dict: Action dictionary để mở wizard
            
        Note:
            - Chỉ work với single record (ensure_one)
            - Wizard sẽ handle logic unpost thực tế
        """
        # Đảm bảo chỉ work với 1 record
        self.ensure_one()
        
        # Return action để mở wizard
        return {
            'name': 'Xác nhận Unpost',
            'type': 'ir.actions.act_window',
            'res_model': 'unpost.confirm.wizard',
            'view_mode': 'form',
            'target': 'new',  # Mở popup
            'context': {
                'default_invoice_id': self.id,
                'default_invoice_name': self.name,  # Pass thêm info
            }
        }

    def action_unpost(self):
        """
        Thực hiện unpost: posted -> draft
        Method này được gọi từ wizard sau khi user confirm
        
        Note:
            - Không validate vì đã có wizard confirm
            - Method này có thể restrict theo group nếu cần
        """
        # Optional: Check permission
        # if not self.env.user.has_group('base.group_system'):
        #     raise AccessError("Chỉ Admin mới được unpost!")
        
        for record in self:
            if record.state == 'posted':
                record.state = 'draft'
                
                # Log vào chatter
                record.message_post(
                    body=f"↩️ Hóa đơn đã được unpost bởi {self.env.user.name}",
                    subject="Hóa đơn chuyển về nháp"
                )

    # ===========================
    # OPTIONAL: HELPER METHODS
    # ===========================

    def action_view_lines(self):
        """
        Mở view chi tiết các line items
        Useful cho tree view button
        """
        self.ensure_one()
        return {
            'name': f'Chi tiết: {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'custom.invoice.line',
            'view_mode': 'tree,form',
            'domain': [('invoice_id', '=', self.id)],
            'context': {'default_invoice_id': self.id}
        }

    def action_duplicate(self):
        """
        Duplicate invoice với dialog confirm
        """
        self.ensure_one()
        new_invoice = self.copy()
        
        return {
            'name': 'Hóa đơn mới',
            'type': 'ir.actions.act_window',
            'res_model': 'custom.invoice',
            'res_id': new_invoice.id,
            'view_mode': 'form',
            'target': 'current',
        }