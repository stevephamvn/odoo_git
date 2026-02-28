# -*- coding: utf-8 -*-
from odoo import models, fields, api

class SalaryReportLine(models.Model):
    """
    Báo cáo Lương Tổng hợp (SQL View)
    Model này không tạo bảng, nó chỉ đọc dữ liệu từ một VIEW tùy chỉnh.
    """
    _name = 'salary.report.line'
    _description = 'Báo cáo Lương Tổng hợp (Virtual Model)'
    _auto = False # <-- Báo cho Odoo đây là model "ảo", không tạo bảng
    _order = 'year desc, month desc, employee_id'

    # --- CÁC TRƯỜNG DỮ LIỆU ---
    
    employee_id = fields.Many2one('hr.employee', string='Họ và tên', readonly=True)
    
    x_manhanvien = fields.Char(related='employee_id.x_manhanvien', string="Mã NV (Custom)", readonly=True)
    
    month = fields.Selection(
        [('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'),
         ('7', '7'), ('8', '8'), ('9', '9'), ('10', '10'), ('11', '11'), ('12', '12')],
        string='Tháng', readonly=True
    )
    
    # Định nghĩa Python là Integer (Đúng)
    year = fields.Integer(string='Năm', readonly=True)
    
    company_id = fields.Many2one('res.company', string='Công ty', readonly=True)
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', related='company_id.currency_id', readonly=True)

    # --- 3 LOẠI LƯƠNG ---
    salary_subscription = fields.Monetary(string='Lương Thuê Bao', readonly=True)
    salary_installation = fields.Monetary(string='Lương Lắp Đặt', readonly=True)
    salary_maintenance = fields.Monetary(string='Lương Bảo Trì', readonly=True)
    
    total_salary = fields.Monetary(
        string='Tổng cộng',
        readonly=True,
        help="Tổng của 3 loại lương (tính bởi SQL View)"
    )

    def init(self):
        """
        Tạo SQL View khi cài đặt/cập nhật module
        """
        # Xóa view cũ nếu tồn tại
        self.env.cr.execute("DROP VIEW IF EXISTS %s" % (self._table,))
        
        query = """
        CREATE VIEW salary_report_line AS (
            SELECT
                -- Tạo một ID duy nhất cho mỗi dòng
                row_number() OVER() as id,
                
                -- Các trường nhóm
                combined.employee_id,
                combined.month,
                combined.year,
                combined.company_id,
                
                -- Tổng hợp các loại lương
                SUM(combined.salary_subscription) as salary_subscription,
                SUM(combined.salary_installation) as salary_installation,
                SUM(combined.salary_maintenance) as salary_maintenance,
                
                -- Trường 'total_salary' được tính toán tại đây
                SUM(
                    combined.salary_subscription + 
                    combined.salary_installation + 
                    combined.salary_maintenance
                ) as total_salary

            FROM (
                -- === 1. Lương Khoán Thuê Bao ===
                SELECT
                    line.employee_id      AS employee_id,
                    sheet.month           AS month,
                    -- === SỬA LỖI: Chuyển đổi (CAST) sang integer ===
                    CAST(sheet.year AS integer) AS year,
                    sheet.company_id      AS company_id,
                    line.tong_luong       AS salary_subscription,
                    0                     AS salary_installation,
                    0                     AS salary_maintenance
                FROM 
                    subscription_salary_line AS line
                LEFT JOIN 
                    subscription_salary_sheet AS sheet ON (line.sheet_id = sheet.id)
                WHERE 
                    sheet.state = 'confirmed'

                UNION ALL

                -- === 2. Lương Lắp Đặt ===
                SELECT
                    line.employee_id      AS employee_id,
                    sheet.month           AS month,
                    -- === SỬA LỖI: Chuyển đổi (CAST) sang integer ===
                    CAST(sheet.year AS integer) AS year,
                    sheet.company_id      AS company_id,
                    0                     AS salary_subscription,
                    line.tong_luong       AS salary_installation,
                    0                     AS salary_maintenance
                FROM 
                    installation_salary_line AS line
                LEFT JOIN 
                    installation_salary_sheet AS sheet ON (line.sheet_id = sheet.id)
                WHERE 
                    sheet.state = 'confirmed'

                UNION ALL

                -- === 3. Lương Khoán Bảo trì ===
                SELECT
                    line.employee_id         AS employee_id,
                    sheet.month              AS month,
                    -- === SỬA LỖI: Chuyển đổi (CAST) sang integer ===
                    CAST(sheet.year AS integer) AS year,
                    sheet.company_id         AS company_id,
                    0                        AS salary_subscription,
                    0                        AS salary_installation,
                    line.luong_khoan_nhom    AS salary_maintenance
                FROM 
                    maintenance_salary_line AS line
                LEFT JOIN 
                    maintenance_salary_sheet AS sheet ON (line.sheet_id = sheet.id)
                WHERE 
                    sheet.state = 'confirmed'
            
            ) AS combined
            
            -- Nhóm theo nhân viên, theo tháng (Bây giờ 'year' đã là integer)
            GROUP BY 
                combined.employee_id, 
                combined.month, 
                combined.year, 
                combined.company_id
        )
        """
        self.env.cr.execute(query)