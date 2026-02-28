import base64
from io import BytesIO

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class HrOvertimeDepartmentBatch(models.Model):
    _name = "hr.overtime.department.batch"
    _description = "Bảng ngoài giờ, trực cho phòng ban"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(string="Số chứng từ", default="New", readonly=True, required=True)
    company_id = fields.Many2one("res.company", string="Công ty", required=True, default=lambda self: self.env.company)
    department_ids = fields.Many2many("hr.department", string="Phòng/Ban", required=True)
    
    payroll_year = fields.Char(string="Năm", required=True, default=lambda self: str(fields.Date.context_today(self).year))
    payroll_period_ids = fields.Many2many(
        "hr.overtime.payroll.period",
        string="Tháng tính lương OT",
        required=True,
    )
    calc_type = fields.Selection(
        [
            ("he_so_gio", "Ca trực"),
            ("he_so_m", "Ngoài giờ"),
            ("he_so_phim", "Theo bộ phim"),
            ("he_so_thethao", "Phòng thể thao"),
        ],
        string="Loại tính lương",
        required=True,
        default="he_so_gio",
    )
    film_name = fields.Char(string="Tên phim", invisible="calc_type != 'he_so_phim'")
    # currency_id = fields.Many2one("res.currency", string="Tiền tệ", default=lambda self: self.env.company.currency_id)
    currency_id = fields.Many2one(
            'res.currency', 
            string='Tiền tệ', 
            related='company_id.currency_id', 
            readonly=True
        )
    line_ids = fields.One2many("hr.overtime.department.batch.line", "batch_id", string="Chi tiết nhân viên")
    line_sport_ids = fields.One2many("hr.overtime.department.batch.line.sport", "batch_id", string="Chi tiết nhân viên thể thao")
    total_amount = fields.Monetary(string="Tổng tiền lương", currency_field='currency_id', compute="_compute_total_amount", store=True)
    
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("confirmed", "Xác nhận"),
            ("posted", "Đã vào lương"),
        ],
        string="Trạng thái",
        default="draft",
        tracking=True,
    )
    
    # Tab 2: Payment table preview
    summary_html = fields.Html(
        string="Bảng thanh toán",
        compute="_compute_summary_html",
        sanitize=False,
    )
    
    @api.depends("line_ids.amount", "line_sport_ids", "line_sport_ids.amount", "line_sport_ids.value", "line_sport_ids.hourly_wage", "calc_type")
    def _compute_total_amount(self):
        for rec in self:
            if rec.calc_type == "he_so_thethao":
                # Force compute amount for all lines first to ensure they're up to date
                for line in rec.line_sport_ids:
                    line._compute_amount()
                rec.total_amount = sum(rec.line_sport_ids.mapped("amount")) if rec.line_sport_ids else 0.0
            else:
                rec.total_amount = sum(rec.line_ids.mapped("amount")) if rec.line_ids else 0.0
    
    @api.model
    def default_get(self, fields_list):
        """Set default calc_type from context"""
        res = super().default_get(fields_list)
        if 'calc_type' in fields_list and not res.get('calc_type'):
            if self._context.get('default_calc_type'):
                res['calc_type'] = self._context.get('default_calc_type')
        return res
    
    @api.model
    def create(self, vals):
        """Sinh số chứng từ dạng LNG/Năm/0000x và tự động set calc_type từ department."""
        # Ưu tiên dùng calc_type từ context (default_calc_type) nếu có
        if not vals.get("calc_type"):
            # Check context for default_calc_type first
            if self._context.get("default_calc_type"):
                vals["calc_type"] = self._context.get("default_calc_type")
            # Nếu không có trong context, tự động set calc_type từ department nếu có department_ids
            elif vals.get("department_ids") and isinstance(vals["department_ids"], list) and vals["department_ids"]:
                # Many2many format: [(6, 0, [ids])] hoặc [(4, id)]
                dept_ids = []
                for cmd in vals["department_ids"]:
                    if cmd[0] == 4:  # (4, id)
                        dept_ids.append(cmd[1])
                    elif cmd[0] == 6:  # (6, 0, [ids])
                        dept_ids.extend(cmd[2])
                if dept_ids:
                    department = self.env["hr.department"].browse(dept_ids[0])
                    if department and department.overtime_calc_type:
                        vals["calc_type"] = department.overtime_calc_type
        
        name = vals.get("name")
        if not name or name in ("New", "/"):
            # Tạo bản ghi trước để có ID rồi mới sinh số chứng từ theo format yêu cầu
            vals["name"] = "/"
            rec = super().create(vals)
            year = rec.payroll_year or str(fields.Date.context_today(self).year)
            # id định dạng 0000x (5 chữ số, padding số 0 bên trái)
            rec.name = f"LNG/{year}/{rec.id:05d}"
            return rec
        return super().create(vals)
    
    @api.onchange("department_ids")
    def _onchange_department_ids(self):
        """Tự động set calc_type theo department đầu tiên"""
        for rec in self:
            if rec.department_ids:
                # Lấy calc_type từ department đầu tiên
                rec.calc_type = rec.department_ids[0].overtime_calc_type or "he_so_gio"
    
    @api.depends("payroll_period_ids", "payroll_year", "department_ids", "calc_type", "line_ids", "line_ids.employee_id", "line_ids.value", "line_ids.ot_category_detail_id", "film_name", "line_sport_ids", "line_sport_ids.amount", "line_sport_ids.employee_id", "line_sport_ids.program_id", "line_sport_ids.role_id", "line_sport_ids.day_type_id", "line_sport_ids.value", "line_sport_ids.hourly_wage")
    def _compute_summary_html(self):
        for rec in self:
            if rec.calc_type == "he_so_thethao":
                # Build HTML từ line_sport_ids cho thể thao
                # Force read line_sport_ids to ensure it's loaded
                try:
                    lines = rec.line_sport_ids
                    if not lines:
                        rec.summary_html = "<p>Chưa có dữ liệu nhân viên</p>"
                    else:
                        # Force compute amounts before building HTML to ensure they're up to date
                        for line in lines:
                            line._compute_amount()
                        rec.summary_html = rec._build_html_he_so_thethao()
                except Exception as e:
                    import traceback
                    error_msg = str(e)
                    rec.summary_html = f"<p>Lỗi khi tạo bảng thanh toán: {error_msg}</p>"
            elif not rec.line_ids:
                rec.summary_html = "<p>Chưa có dữ liệu nhân viên</p>"
            elif rec.calc_type == "he_so_gio":
                # Build dataset từ line_ids
                dataset = rec._build_dataset_from_lines_he_so_gio()
                rec.summary_html = rec._build_html_he_so_gio(dataset)
            elif rec.calc_type == "he_so_m":
                # Build dataset từ line_ids
                dataset = rec._build_dataset_from_lines_he_so_m()
                rec.summary_html = rec._build_html_he_so_m(dataset)
            elif rec.calc_type == "he_so_phim":
                # Build dataset từ line_ids cho he_so_phim
                dataset = rec._build_dataset_from_lines_he_so_phim()
                rec.summary_html = rec._build_html_he_so_phim(dataset)
            else:
                rec.summary_html = "<p>Chưa có dữ liệu nhân viên</p>"
    
    def _build_dataset_from_lines_he_so_gio(self):
        """Build dataset từ line_ids cho he_so_gio"""
        if not self.line_ids:
            return []
        
        code_map = {
            "OT_NT_CA1": ("hours_nt_ca1", "amount_nt"),
            "OT_NT_CA2_95": ("hours_nt_ca2_95", "amount_nt"),
            "OT_NT_CA2_145": ("hours_nt_ca2_145", "amount_nt"),
            "OT_NN_CA1": ("hours_nn_ca1", "amount_nn"),
            "OT_NN_CA2_95": ("hours_nn_ca2_95", "amount_nn"),
            "OT_NN_CA2_145": ("hours_nn_ca2_145", "amount_nn"),
            "OT_LE": ("hours_le", "amount_le"),
        }
        
        employees = {}
        for line in self.line_ids:
            if not line.employee_id:
                continue
            emp = line.employee_id
            emp_key = emp.id
            k_factor = (emp.contract_id and getattr(emp.contract_id, "he_so_k", False)) or 1.0
            if emp_key not in employees:
                employees[emp_key] = {
                    "employee": emp,
                    "department": emp.department_id,
                    "hours_nt_ca1": 0.0,
                    "hours_nt_ca2_95": 0.0,
                    "hours_nt_ca2_145": 0.0,
                    "hours_nn_ca1": 0.0,
                    "hours_nn_ca2_95": 0.0,
                    "hours_nn_ca2_145": 0.0,
                    "hours_le": 0.0,
                    "amount_nt": 0.0,
                    "amount_nn": 0.0,
                    "amount_le": 0.0,
                    "k_factor": k_factor,
                }
            
            code = line.ot_category_detail_id.code if line.ot_category_detail_id else ""
            if code in code_map:
                hour_key, amount_key = code_map[code]
                employees[emp_key][hour_key] += line.value or 0.0
                employees[emp_key][amount_key] += line.amount or 0.0
            else:
                employees[emp_key]["hours_le"] += line.value or 0.0
                employees[emp_key]["amount_le"] += line.amount or 0.0
        
        employee_ids = list(employees.keys())
        # Lấy payroll_period đầu tiên nếu có nhiều tháng
        payroll_period = self.payroll_period_ids[0].code if self.payroll_period_ids else "01"
        salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(payroll_period, self.payroll_year, employee_ids)
        productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(payroll_period, self.payroll_year, employee_ids)
        
        dataset = []
        for emp_dict in employees.values():
            total_hours = (
                emp_dict["hours_nt_ca1"]
                + emp_dict["hours_nt_ca2_95"]
                + emp_dict["hours_nt_ca2_145"]
                + emp_dict["hours_nn_ca1"]
                + emp_dict["hours_nn_ca2_95"]
                + emp_dict["hours_nn_ca2_145"]
                + emp_dict["hours_le"]
            )
            amount_nt = emp_dict["amount_nt"]
            amount_nn = emp_dict["amount_nn"]
            amount_le = emp_dict["amount_le"]
            salary_tc = salary_tc_map.get(emp_dict["employee"].id, 0.0)
            productivity_allowance = productivity_map.get(emp_dict["employee"].id, 0.0)
            emp_dict.update({
                "total_hours": total_hours,
                "salary_ot": salary_tc,
                "productivity_allowance": productivity_allowance,
                "total_salary": salary_tc + productivity_allowance,
                "completion_rate": 1.0,
                "m_factor": 3.0,
                "amount_nt_only": amount_nt,
                "amount_nn_only": amount_nn,
                "amount_le_only": amount_le,
                "total_received": amount_nt + amount_nn + amount_le,
            })
            dataset.append(emp_dict)
        
        dataset.sort(key=lambda d: d["employee"].name or "")
        return dataset
    
    def _build_dataset_from_lines_he_so_m(self):
        """Build dataset từ line_ids cho he_so_m"""
        if not self.line_ids:
            return []
        
        M1 = 1.5
        M2 = 2.0
        M3 = 3.0
        DIVISOR = 176.0
        
        def _day_group(code: str) -> str:
            if not code:
                return ""
            if code.startswith("OT_NT"):
                return "nt"
            if code.startswith("OT_NN"):
                return "nn"
            if code == "OT_LE":
                return "le"
            return ""
        
        emp_map = {}
        for line in self.line_ids:
            if not line.employee_id:
                continue
            emp = line.employee_id
            key = emp.id
            if key not in emp_map:
                k_factor = (emp.contract_id and getattr(emp.contract_id, "he_so_k", False)) or 1.0
                emp_map[key] = {
                    "employee": emp,
                    "department": emp.department_id,
                    "ot_nt": 0.0,
                    "ot_nn": 0.0,
                    "ot_le": 0.0,
                    "k_factor": k_factor,
                    "completion_rate": 1.0,
                    "m_factor": 3.0,
                }
            
            code = line.ot_category_detail_id.code if line.ot_category_detail_id else ""
            grp = _day_group(code)
            if grp == "nt":
                emp_map[key]["ot_nt"] += line.value or 0.0
            elif grp == "nn":
                emp_map[key]["ot_nn"] += line.value or 0.0
            elif grp == "le":
                emp_map[key]["ot_le"] += line.value or 0.0
        
        employee_ids = list(emp_map.keys())
        # Lấy payroll_period đầu tiên nếu có nhiều tháng
        payroll_period = self.payroll_period_ids[0].code if self.payroll_period_ids else "01"
        salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(payroll_period, self.payroll_year, employee_ids)
        productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(payroll_period, self.payroll_year, employee_ids)
        
        rows = []
        for d in emp_map.values():
            emp = d["employee"]
            total_salary = (salary_tc_map.get(emp.id, 0.0) or 0.0) + (productivity_map.get(emp.id, 0.0) or 0.0)
            amount_nt_only = (total_salary * (M1 * d["ot_nt"])) / DIVISOR if DIVISOR else 0.0
            amount_nn_only = (total_salary * (M2 * d["ot_nn"])) / DIVISOR if DIVISOR else 0.0
            amount_le_only = (total_salary * (M3 * d["ot_le"])) / DIVISOR if DIVISOR else 0.0
            amount_ot = amount_nt_only + amount_nn_only + amount_le_only
            total_hours = (d["ot_nt"] or 0.0) + (d["ot_nn"] or 0.0) + (d["ot_le"] or 0.0)
            d.update({
                "salary_ot": salary_tc_map.get(emp.id, 0.0) or 0.0,
                "productivity_allowance": productivity_map.get(emp.id, 0.0) or 0.0,
                "total_salary": total_salary,
                "total_hours": total_hours,
                "amount_nt_only": amount_nt_only,
                "amount_nn_only": amount_nn_only,
                "amount_le_only": amount_le_only,
                "total_received": amount_ot,
                "bank_acc": getattr(emp.bank_account_id, "acc_number", "") or "",
            })
            rows.append(d)
        
        rows.sort(key=lambda r: r["employee"].name or "")
        return rows
    
    
    def _build_html_he_so_gio(self, dataset):
        """Build HTML table cho he_so_gio (từ ot_summary_wizard)"""
        rate_values = {
            "nt_ca1": 110000,
            "nt_ca2_95": 210000,
            "nt_ca2_145": 210000,
            "nn_ca1": 130000,
            "nn_ca2_95": 260000,
            "nn_ca2_145": 260000,
        }
        headers = """
        <style>
          .ot-table { width:100%; border-collapse:collapse; font-size:12px; }
          .ot-table th, .ot-table td { border:1px solid #999; padding:4px; }
          .ot-center { text-align:center; }
          .ot-right { text-align:right; }
          .ot-name { width:200px; }
          .ot-stt { width:40px; }
          .ot-hour { width:60px; }
          .ot-money { width:90px; }
          .ot-long { width:90px; }
          .ot-color { background-color: #fffec6; }
        </style>
        <table class="ot-table">
          <tr>
            <th class="ot-stt ot-color " rowspan="3">STT</th>
            <th class="ot-name ot-color " rowspan="3">HỌ VÀ TÊN</th>
            <th colspan="7" class="ot-color">CÔNG LÀM THÊM</th>
            <th class="ot-hour ot-color" rowspan="3">TỔNG GIỜ</th>
            <th class="ot-money ot-color" rowspan="3">LƯƠNG TC</th>
            <th class="ot-money ot-color" rowspan="3">PHỤ CẤP NĂNG SUẤT</th>
            <th class="ot-money ot-color" rowspan="3">TỔNG LƯƠNG</th>
            <th class="ot-hour ot-color" rowspan="3">K</th>
            <th class="ot-hour ot-color " rowspan="3">TỶ LỆ HOÀN THÀNH</th>
            <th class="ot-hour ot-color" rowspan="3">M</th>
            <th class="ot-money ot-color" rowspan="3">Ca 1  Mức khoán ngày thường (5 giờ/ buổi)</th>
            <th class="ot-money ot-color" rowspan="3">Ca 1  Mức khoán ngày nghỉ (5 giờ/ buổi)</th>
            <th class="ot-money ot-color" rowspan="3">Ca 2  Mức khoán ngày thường (9,5 giờ/ buổi)</th>
            <th class="ot-money ot-color" rowspan="3">Ca 2  Mức khoán ngày thường (14,5 giờ/ buổi)</th>
            <th class="ot-money ot-color" rowspan="3">Ca 2  Mức khoán ngày nghỉ (9,5 giờ/ buổi)</th>
            <th class="ot-money ot-color" rowspan="3">Ca 2  Mức khoán ngày nghỉ (14,5 giờ/ buổi)</th>
            <th colspan="3" class="ot-color">LƯƠNG KHOÁN THỰC NHẬN</th>
            <th class="ot-money ot-color" rowspan="3">TỔNG THỰC NHẬN</th>
            <th class="ot-long ot-color" rowspan="3">SỐ TK VIETIN BANK</th>
            <th class="ot-hour ot-color" rowspan="3">GHI CHÚ</th>
          </tr>
          <tr>
            <th colspan="3" class="ot-color">Ngày thường</th>
            <th colspan="3" class="ot-color">Ngày nghỉ</th>
            <th rowspan="2" class="ot-hour ot-color">Ngày lễ</th>
            <th rowspan="2" class="ot-money ot-color">Ngày thường</th>
            <th rowspan="2" class="ot-money ot-color">Ngày nghỉ</th>
            <th rowspan="2" class="ot-money ot-color">Ngày lễ</th>
          </tr>
          <tr>
            <th class="ot-hour ot-color">Ca 1 (5g)</th>
            <th class="ot-hour ot-color">Ca 2 (9,5g)</th>
            <th class="ot-hour ot-color">Ca 2 (14,5g)</th>
            <th class="ot-hour ot-color">Ca 1 (5g)</th>
            <th class="ot-hour ot-color">Ca 2 (9,5g)</th>
            <th class="ot-hour ot-color">Ca 2 (14,5g)</th>
          </tr>
        """
        rows_html = ""
        totals = [0.0] * 24
        for idx, item in enumerate(dataset or [], start=1):
            vals = [
                item.get("hours_nt_ca1", 0.0),
                item.get("hours_nt_ca2_95", 0.0),
                item.get("hours_nt_ca2_145", 0.0),
                item.get("hours_nn_ca1", 0.0),
                item.get("hours_nn_ca2_95", 0.0),
                item.get("hours_nn_ca2_145", 0.0),
                item.get("hours_le", 0.0),
                item.get("total_hours", 0.0),
                item.get("salary_ot", 0.0),
                item.get("productivity_allowance", 0.0),
                item.get("total_salary", 0.0),
                item.get("k_factor", 1.0),
                item.get("completion_rate", 1.0),
                item.get("m_factor", 3.0),
                rate_values["nt_ca1"],
                rate_values["nn_ca1"],
                rate_values["nt_ca2_95"],
                rate_values["nt_ca2_145"],
                rate_values["nn_ca2_95"],
                rate_values["nn_ca2_145"],
                item.get("amount_nt_only", 0.0),
                item.get("amount_nn_only", 0.0),
                item.get("amount_le_only", 0.0),
                item.get("total_received", 0.0),
            ]
            for i, v in enumerate(vals):
                if isinstance(v, (int, float)):
                    totals[i] += v
            employee_obj = item.get('employee')
            employee_name = employee_obj.name if employee_obj else ''
            # Tô màu xen kẽ cho các hàng dữ liệu (hàng lẻ: 1, 3, 5, ...)
            row_bg_color = ' style="background-color: #ececec;"' if idx % 2 == 0 else ''
            rows_html += f"""
            <tr{row_bg_color}>
              <td class="ot-center">{idx}</td>
              <td>{employee_name}</td>
              <td class="ot-center">{item.get('hours_nt_ca1', 0.0)}</td>
              <td class="ot-center">{item.get('hours_nt_ca2_95', 0.0)}</td>
              <td class="ot-center">{item.get('hours_nt_ca2_145', 0.0)}</td>
              <td class="ot-center">{item.get('hours_nn_ca1', 0.0)}</td>
              <td class="ot-center">{item.get('hours_nn_ca2_95', 0.0)}</td>
              <td class="ot-center">{item.get('hours_nn_ca2_145', 0.0)}</td>
              <td class="ot-center">{item.get('hours_le', 0.0)}</td>
              <td class="ot-center">{item.get('total_hours', 0.0)}</td>
              <td class="ot-right">{int(item.get('salary_ot', 0.0)):,}</td>
              <td class="ot-right">{int(item.get('productivity_allowance', 0.0)):,}</td>
              <td class="ot-right">{int(item.get('total_salary', 0.0)):,}</td>
              <td class="ot-center">{item.get('k_factor', 1.0)}</td>
              <td class="ot-center">{item.get('completion_rate', 1.0)}</td>
              <td class="ot-center">{item.get('m_factor', 3.0)}</td>
              <td class="ot-right">{rate_values['nt_ca1']:,}</td>
              <td class="ot-right">{rate_values['nn_ca1']:,}</td>
              <td class="ot-right">{rate_values['nt_ca2_95']:,}</td>
              <td class="ot-right">{rate_values['nt_ca2_145']:,}</td>
              <td class="ot-right">{rate_values['nn_ca2_95']:,}</td>
              <td class="ot-right">{rate_values['nn_ca2_145']:,}</td>
              <td class="ot-right">{int(item.get('amount_nt_only', 0.0)):,}</td>
              <td class="ot-right">{int(item.get('amount_nn_only', 0.0)):,}</td>
              <td class="ot-right">{int(item.get('amount_le_only', 0.0)):,}</td>
              <td class="ot-right">{int(item.get('total_received', 0.0)):,}</td>
              <td>{getattr(employee_obj.bank_account_id, 'acc_number', '') if employee_obj and employee_obj.bank_account_id else ''}</td>
              <td></td>
            </tr>
            """
        total_row = f"""
        <tr style="font-weight:bold">
          <td colspan="2" class="ot-center">TỔNG</td>
          <td class="ot-center">{totals[0]}</td>
          <td class="ot-center">{totals[1]}</td>
          <td class="ot-center">{totals[2]}</td>
          <td class="ot-center">{totals[3]}</td>
          <td class="ot-center">{totals[4]}</td>
          <td class="ot-center">{totals[5]}</td>
          <td class="ot-center">{totals[6]}</td>
          <td class="ot-center">{totals[7]}</td>
          <td class="ot-right">{int(totals[8]):,}</td>
          <td class="ot-right">{int(totals[9]):,}</td>
          <td class="ot-right">{int(totals[10]):,}</td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
          <td class="ot-right">{int(totals[20]):,}</td>
          <td class="ot-right">{int(totals[21]):,}</td>
          <td class="ot-right">{int(totals[22]):,}</td>
          <td class="ot-right">{int(totals[23]):,}</td>
          <td class="ot-right"></td>
          <td class="ot-right"></td>
        </tr>
        """
        return headers + rows_html + total_row + "</table>"
    
    def _build_html_he_so_m(self, dataset):
        """Build HTML table cho he_so_m (từ ot_summary_m_wizard)"""
        M1 = 1.5
        M2 = 2.0
        M3 = 3.0
        header = """
        <style>
          .m-table { width:100%; border-collapse:collapse; font-size:12px; }
          .m-table th, .m-table td { border:1px solid #999; padding:4px; }
          .n { text-align:left; width: 100px; }
          .c { text-align:center; width: 50px; }
          .r { text-align:right; width: 80px; }
          .ot-color { background-color: #fffec6; }
        </style>
        <table class="m-table">
          <tr>
            <th class="c ot-color" rowspan="2">STT</th>
            <th class="n ot-color" rowspan="2">HỌ VÀ TÊN</th>
            <th class="c ot-color" colspan="3">CÔNG LÀM THÊM</th>
            <th class="c ot-color" rowspan="2">TỔNG GIỜ</th>
            <th class="r ot-color" rowspan="2">LƯƠNG TC</th>
            <th class="r ot-color" rowspan="2">PHỤ CẤP NĂNG SUẤT</th>
            <th class="r ot-color" rowspan="2">TỔNG LƯƠNG</th>
            <th class="c ot-color" rowspan="2">K</th>
            <th class="c ot-color" rowspan="2">TỶ LỆ HOÀN THÀNH</th>
            <th class="c ot-color" rowspan="2">M1</th>
            <th class="c ot-color" rowspan="2">M2</th>
            <th class="c ot-color" rowspan="2">M3</th>
            <th class="c ot-color" colspan="3">LƯƠNG KHOÁN THỰC NHẬN</th>
            <th class="r ot-color" rowspan="2">TỔNG THỰC NHẬN</th>
            <th class="ot-color" rowspan="2">SỐ TK VIETINBANK</th>
            <th class="ot-color" rowspan="2">GHI CHÚ</th>
          </tr>
          <tr>
            <th class="c ot-color">Ngày thường</th>
            <th class="c ot-color">Ngày nghỉ</th>
            <th class="c ot-color">Ngày lễ</th>
            <th class="c ot-color">Ngày thường</th>
            <th class="c ot-color">Ngày nghỉ</th>
            <th class="c ot-color">Ngày lễ</th>
          </tr>
        """
        rows_html = ""
        totals = {
            "ot_nt": 0.0,
            "ot_nn": 0.0,
            "ot_le": 0.0,
            "total_hours": 0.0,
            "salary_ot": 0.0,
            "productivity_allowance": 0.0,
            "total_salary": 0.0,
            "amount_nt_only": 0.0,
            "amount_nn_only": 0.0,
            "amount_le_only": 0.0,
            "total_received": 0.0,
        }
        for idx, row in enumerate(dataset or [], start=1):
            totals["ot_nt"] += row.get("ot_nt", 0.0) or 0.0
            totals["ot_nn"] += row.get("ot_nn", 0.0) or 0.0
            totals["ot_le"] += row.get("ot_le", 0.0) or 0.0
            totals["total_hours"] += row.get("total_hours", 0.0) or 0.0
            totals["salary_ot"] += row.get("salary_ot", 0.0) or 0.0
            totals["productivity_allowance"] += row.get("productivity_allowance", 0.0) or 0.0
            totals["total_salary"] += row.get("total_salary", 0.0) or 0.0
            totals["amount_nt_only"] += row.get("amount_nt_only", 0.0) or 0.0
            totals["amount_nn_only"] += row.get("amount_nn_only", 0.0) or 0.0
            totals["amount_le_only"] += row.get("amount_le_only", 0.0) or 0.0
            totals["total_received"] += row.get("total_received", 0.0) or 0.0
            employee_obj = row.get('employee')
            employee_name = employee_obj.name if employee_obj else ''
            # Tô màu xen kẽ cho các hàng dữ liệu (hàng lẻ: 1, 3, 5, ...)
            row_bg_color = ' style="background-color: #ececec;"' if idx % 2 == 0 else ''
            rows_html += f"""
            <tr{row_bg_color}>
              <td class="c">{idx}</td>
              <td>{employee_name}</td>
              <td class="c">{row.get('ot_nt', 0.0)}</td>
              <td class="c">{row.get('ot_nn', 0.0)}</td>
              <td class="c">{row.get('ot_le', 0.0)}</td>
              <td class="c">{row.get('total_hours', 0.0)}</td>
              <td class="r">{int(row.get('salary_ot', 0.0)):,}</td>
              <td class="r">{int(row.get('productivity_allowance', 0.0)):,}</td>
              <td class="r">{int(row.get('total_salary', 0.0)):,}</td>
              <td class="c">{row.get('k_factor', 1.0)}</td>
              <td class="c">{row.get('completion_rate', 1.0)}</td>
              <td class="c">{M1}</td>
              <td class="c">{M2}</td>
              <td class="c">{M3}</td>
              <td class="r">{int(row.get('amount_nt_only', 0.0)):,}</td>
              <td class="r">{int(row.get('amount_nn_only', 0.0)):,}</td>
              <td class="r">{int(row.get('amount_le_only', 0.0)):,}</td>
              <td class="r">{int(row.get('total_received', 0.0)):,}</td>
              <td>{row.get('bank_acc', '') or ''}</td>
              <td></td>
            </tr>
            """
        total_row = f"""
        <tr style="font-weight:bold">
          <td colspan="2" class="c">TỔNG</td>
          <td class="c">{totals['ot_nt']}</td>
          <td class="c">{totals['ot_nn']}</td>
          <td class="c">{totals['ot_le']}</td>
          <td class="c">{totals['total_hours']}</td>
          <td class="r">{int(totals['salary_ot']):,}</td>
          <td class="r">{int(totals['productivity_allowance']):,}</td>
          <td class="r">{int(totals['total_salary']):,}</td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="c"></td>
          <td class="r">{int(totals['amount_nt_only']):,}</td>
          <td class="r">{int(totals['amount_nn_only']):,}</td>
          <td class="r">{int(totals['amount_le_only']):,}</td>
          <td class="r">{int(totals['total_received']):,}</td>
          <td class="r"></td>
          <td class="r"></td>
        </tr>
        """
        return header + rows_html + total_row + "</table>"
    
    def _build_dataset_from_lines_he_so_phim(self):
        """Build dataset từ line_ids cho he_so_phim"""
        if not self.line_ids:
            return []
        
        # Lấy định mức từ category detail
        category_to_truong = self.env["xxbrc.category.detail"].search([
            ("category_id.code", "=", "LIST_OT_PHIM"),
            ("code", "=", "to_truong")
        ], limit=1)
        category_to_vien = self.env["xxbrc.category.detail"].search([
            ("category_id.code", "=", "LIST_OT_PHIM"),
            ("code", "=", "to_vien")
        ], limit=1)
        
        DINH_MUC_TO_TRUONG = category_to_truong.value if category_to_truong and category_to_truong.value else 200000
        DINH_MUC_TO_VIEN = category_to_vien.value if category_to_vien and category_to_vien.value else 800000
        
        emp_map = {}
        for line in self.line_ids:
            if not line.employee_id:
                continue
            emp = line.employee_id
            key = emp.id
            if key not in emp_map:
                emp_map[key] = {
                    "employee": emp,
                    "department": emp.department_id,
                    "to_truong_episodes": 0.0,
                    "to_vien_episodes": 0.0,
                    "amount_to_truong": 0.0,
                    "amount_to_vien": 0.0,
                    "dinh_muc_to_truong": DINH_MUC_TO_TRUONG,
                    "dinh_muc_to_vien": DINH_MUC_TO_VIEN,
                }
            
            code = line.ot_category_detail_id.code if line.ot_category_detail_id else ""
            if code == "to_truong":
                emp_map[key]["to_truong_episodes"] += line.value or 0.0
                emp_map[key]["amount_to_truong"] += line.amount or 0.0
            elif code == "to_vien":
                emp_map[key]["to_vien_episodes"] += line.value or 0.0
                emp_map[key]["amount_to_vien"] += line.amount or 0.0
        
        rows = []
        for d in emp_map.values():
            total_episodes = d["to_truong_episodes"] + d["to_vien_episodes"]
            total_received = d["amount_to_truong"] + d["amount_to_vien"]
            d.update({
                "total_episodes": total_episodes,
                "total_received": total_received,
            })
            rows.append(d)
        
        rows.sort(key=lambda r: r["employee"].name or "")
        return rows
    
    def _build_html_he_so_phim(self, dataset):
        """Build HTML table cho he_so_phim"""
        film_name = self.film_name or ""
        header = """
        <style>
          .phim-table {{ width:100%; border-collapse:collapse; font-size:12px; }}
          .phim-table th, .phim-table td {{ border:1px solid #999; padding:4px; }}
          .phim-center {{ text-align:center; }}
          .phim-right {{ text-align:right; }}
          .phim-left {{ text-align:left; }}
          .phim-color {{ background-color: #fffec6; }}
          .w-100 {{ width: 100px; }}
          .w-70 {{ width: 70px; }}
          .w-150 {{ width: 150px; }}
        </style>
        <table class="phim-table">
          <tr>
            <th class="phim-center phim-color" rowspan="3">STT</th>
            <th class="phim-left phim-color w-150 " rowspan="3">HỌ VÀ TÊN</th>
            <th class="phim-center phim-color" colspan="2">SỐ TẬP PHIM</th>
            <th class="phim-center phim-color" rowspan="3">TỔNG CỘNG</th>
            <th class="phim-center phim-color w-100" rowspan="3">Tổ chuyên trách, giám sát (Tổ viên)</th>
            <th class="phim-center phim-color w-100" rowspan="3">Tổ chuyên trách, giám sát (Tổ trưởng)</th>
            <th class="phim-right phim-color w-100" rowspan="3">Lương khoán trực Tổ trưởng</th>
            <th class="phim-right phim-color w-100" rowspan="3">Lương khoán trực Tổ viên</th>
            <th class="phim-right phim-color w-100" rowspan="3">TỔNG THỰC NHẬN</th>
            <th class="phim-center phim-color" rowspan="3">KÝ NHẬN</th>
            <th class="phim-left phim-color w-150" rowspan="3">GHI CHÚ</th>
          </tr>
          <tr>
            <th class="phim-center phim-color" colspan="2">{}</th>
          </tr>
          <tr>
            <th class="phim-center phim-color w-100">TỔ TRƯỞNG</th>
            <th class="phim-center phim-color w-100">TỔ VIÊN</th>
          </tr>
        """.format(film_name)
        rows_html = ""
        totals = {
            "to_truong_episodes": 0.0,
            "to_vien_episodes": 0.0,
            "total_episodes": 0.0,
            "amount_to_truong": 0.0,
            "amount_to_vien": 0.0,
            "total_received": 0.0,
        }
        film_name = self.film_name or ""
        
        for idx, row in enumerate(dataset or [], start=1):
            totals["to_truong_episodes"] += row.get("to_truong_episodes", 0.0) or 0.0
            totals["to_vien_episodes"] += row.get("to_vien_episodes", 0.0) or 0.0
            totals["total_episodes"] += row.get("total_episodes", 0.0) or 0.0
            totals["amount_to_truong"] += row.get("amount_to_truong", 0.0) or 0.0
            totals["amount_to_vien"] += row.get("amount_to_vien", 0.0) or 0.0
            totals["total_received"] += row.get("total_received", 0.0) or 0.0
            
            employee_obj = row.get('employee')
            employee_name = employee_obj.name if employee_obj else ''
            department_name = row.get('department', {}).name if row.get('department') else ''
            row_bg_color = ' style="background-color: #ececec;"' if idx % 2 == 0 else ''
            
            rows_html += f"""
            <tr{row_bg_color}>
              <td class="phim-center">{idx}</td>
              <td class="phim-left">{employee_name}</td>
              <td class="phim-center">{row.get('to_truong_episodes', 0.0)}</td>
              <td class="phim-center">{row.get('to_vien_episodes', 0.0)}</td>
              <td class="phim-center">{row.get('total_episodes', 0.0)}</td>
              <td class="phim-right">{int(row.get('dinh_muc_to_vien', 800000)):,}</td>
              <td class="phim-right">{int(row.get('dinh_muc_to_truong', 200000)):,}</td>
              <td class="phim-right">{int(row.get('amount_to_truong', 0.0)):,}</td>
              <td class="phim-right">{int(row.get('amount_to_vien', 0.0)):,}</td>
              <td class="phim-right">{int(row.get('total_received', 0.0)):,}</td>
              <td class="phim-center"></td>
              <td class="phim-left">{department_name}</td>
            </tr>
            """
        
        # Lấy định mức để hiển thị trong hàng tổng
        category_to_truong = self.env["xxbrc.category.detail"].search([
            ("category_id.code", "=", "LIST_OT_PHIM"),
            ("code", "=", "to_truong")
        ], limit=1)
        category_to_vien = self.env["xxbrc.category.detail"].search([
            ("category_id.code", "=", "LIST_OT_PHIM"),
            ("code", "=", "to_vien")
        ], limit=1)
        DINH_MUC_TO_TRUONG = category_to_truong.value if category_to_truong and category_to_truong.value else 200000
        DINH_MUC_TO_VIEN = category_to_vien.value if category_to_vien and category_to_vien.value else 800000
        
        total_row = f"""
        <tr style="font-weight:bold">
          <td colspan="2" class="phim-center">TỔNG</td>
          <td class="phim-center">{totals['to_truong_episodes']}</td>
          <td class="phim-center">{totals['to_vien_episodes']}</td>
          <td class="phim-center">{totals['total_episodes']}</td>
          <td class="phim-right">{int(DINH_MUC_TO_VIEN):,}</td>
          <td class="phim-right">{int(DINH_MUC_TO_TRUONG):,}</td>
          <td class="phim-right">{int(totals['amount_to_truong']):,}</td>
          <td class="phim-right">{int(totals['amount_to_vien']):,}</td>
          <td class="phim-right">{int(totals['total_received']):,}</td>
          <td class="phim-center"></td>
          <td class="phim-left"></td>
        </tr>
        """
        return header + rows_html + total_row + "</table>"
    
    def _build_html_he_so_thethao(self):
        """Build HTML table cho he_so_thethao"""
        # Group lines by employee
        employee_lines = {}
        # Ensure we're working with the actual records
        lines = self.line_sport_ids
        if not lines:
            return "<p>Chưa có dữ liệu nhân viên</p>"
        
        # Force compute amounts to ensure they're up to date
        for line in lines:
            if line.program_id and line.role_id and line.day_type_id:
                line._compute_hourly_wage()
                line._compute_amount()
            
        for line in lines:
            if not line.employee_id:
                continue
            emp_id = line.employee_id.id
            if emp_id not in employee_lines:
                employee_lines[emp_id] = {
                    'employee': line.employee_id,
                    'lines': [],
                    'total': 0.0,
                }
            employee_lines[emp_id]['lines'].append(line)
            # Use amount or compute it if it's 0 but should have value
            amount = line.amount if line.amount else (line.value * line.hourly_wage if line.value and line.hourly_wage else 0.0)
            employee_lines[emp_id]['total'] += amount
        
        # Build HTML
        style = """
        <style>
          .table-payment-responsive { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
          .table-payment-fit { width: 100%; min-width: 2000px; table-layout: auto; font-size: 13px; background-color: #fff; }
          .table-payment-fit th, .table-payment-fit td { white-space: normal; vertical-align: middle !important; text-align: center; padding: 4px 7px !important; border: 1px solid #dee2e6 !important; }
          .table-payment-fit th { background: #fffec6 !important; font-weight: 600; color: #323259; }
          .table-payment-fit tr:nth-child(even) td { background-color: #f9fbfd !important; }
          .table-payment-fit .text-left { text-align: left !important; }
          .table-payment-fit .text-right { text-align: right !important; }
        </style>
        """
        
        header = """
        <div class="table-payment-responsive">
        <table class="table table-bordered table-payment-fit">
          <tr>
            <th rowspan="4">STT</th>
            <th rowspan="4">HỌ VÀ TÊN</th>
            <th colspan="6">A. CHƯƠNG TRÌNH THỂ THAO TRỰC TIẾP</th>
            <th colspan="8">B. CHƯƠNG TRÌNH BẢN TIN CUỐI TUẦN</th>
            <th colspan="12">C. CHƯƠNG TRÌNH TRƯỚC, GIỮA VÀ SAU TRẬN ĐẤU</th>
            <th colspan="2">D. CT TALK SHOW</th>
            <th rowspan="4">TỔNG CỘNG CT</th>
            <th rowspan="4">Thực nhận CT A</th>
            <th rowspan="4">Thực nhận CT B</th>
            <th rowspan="4">Thực nhận CT C</th>
            <th rowspan="4">CT Talk Show (D)</th>
            <th rowspan="4">TỔNG THỰC NHẬN</th>
            <th rowspan="4">TÀI KHOẢN VIETINBANK</th>
          </tr>
          <tr>
            <th colspan="4">BLV</th>
            <th colspan="2" rowspan="2">KỸ THUẬT, THU DỰNG</th>
            <th colspan="2" rowspan="2">BIÊN TẬP VIÊN</th>
            <th colspan="2" rowspan="2">KỸ THUẬT VIÊN</th>
            <th colspan="2" rowspan="2">DẪN CHƯƠNG TRÌNH - MC</th>
            <th colspan="2" rowspan="2">QUAY PHIM</th>
            <th colspan="2" rowspan="2">ĐẠO DIỄN</th>
            <th colspan="2" rowspan="2">TRỢ LÝ</th>
            <th colspan="2" rowspan="2">MC</th>
            <th colspan="2" rowspan="2">QUAY PHIM</th>
            <th colspan="2" rowspan="2">KỸ THUẬT VIÊN</th>
            <th colspan="2" rowspan="2">BIÊN TẬP VIÊN</th>
            <th colspan="2" rowspan="2">BLV, BTV</th>
          </tr>
          <tr>
            <th colspan="2">BÓNG ĐÁ</th>
            <th colspan="2">CẦU LÔNG</th>
          </tr>
          <tr>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Ngày thường</th>
            <th>Ngày lễ</th>
            <th>Trong giờ</th>
            <th>Ngoài giờ</th>
          </tr>
        """
        
        # Render data rows
        rows_html = ""
        stt = 1
        
        # Check if we have any employee data
        if not employee_lines:
            return style + header + '<tr><td colspan="37" style="text-align:center; padding:20px;">Chưa có dữ liệu nhân viên</td></tr></table></div>'
        
        # Sort employees by name
        sorted_employees = sorted(employee_lines.values(), key=lambda x: (x['employee'].name or '') if x.get('employee') else '')
        
        # Initialize totals dictionary
        totals = {
            'ct_a_blv_bongda_ngay_thuong': 0.0,
            'ct_a_blv_bongda_ngay_le': 0.0,
            'ct_a_blv_caulong_ngay_thuong': 0.0,
            'ct_a_blv_caulong_ngay_le': 0.0,
            'ct_a_kythuat_thu_dung_ngay_thuong': 0.0,
            'ct_a_kythuat_thu_dung_ngay_le': 0.0,
            'ct_b_bientapvien_ngay_thuong': 0.0,
            'ct_b_bientapvien_ngay_le': 0.0,
            'ct_b_kythuatvien_ngay_thuong': 0.0,
            'ct_b_kythuatvien_ngay_le': 0.0,
            'ct_b_dan_chuongtrinh_ngay_thuong': 0.0,
            'ct_b_dan_chuongtrinh_ngay_le': 0.0,
            'ct_b_quay_phim_ngay_thuong': 0.0,
            'ct_b_quay_phim_ngay_le': 0.0,
            'ct_c_dao_dien_ngay_thuong': 0.0,
            'ct_c_dao_dien_ngay_le': 0.0,
            'ct_c_tro_ly_ngay_thuong': 0.0,
            'ct_c_tro_ly_ngay_le': 0.0,
            'ct_c_mc_ngay_thuong': 0.0,
            'ct_c_mc_ngay_le': 0.0,
            'ct_c_quay_phim_c_ngay_thuong': 0.0,
            'ct_c_quay_phim_c_ngay_le': 0.0,
            'ct_c_kythuatvien_c_ngay_thuong': 0.0,
            'ct_c_kythuatvien_c_ngay_le': 0.0,
            'ct_c_bientapvien_c_ngay_thuong': 0.0,
            'ct_c_bientapvien_c_ngay_le': 0.0,
            'ct_d_blv_btv_trong_gio': 0.0,
            'ct_d_blv_btv_ngoai_gio': 0.0,
            'total_ct': 0.0,
            'total_ct_a': 0.0,
            'total_ct_b': 0.0,
            'total_ct_c': 0.0,
            'total_ct_d': 0.0,
            'total_received': 0.0,
        }
        
        for emp_data in sorted_employees:
            # Initialize row data dictionary
            row_data = {}
            
            # Fill data from lines
            ct_a_total = 0.0
            ct_b_total = 0.0
            ct_c_total = 0.0
            ct_d_total = 0.0
            
            for line in emp_data['lines']:
                prog_code = line.program_id.code if line.program_id else ''
                role_code = line.role_id.code if line.role_id else ''
                day_code = line.day_type_id.code if line.day_type_id else ''
                
                # Create key for mapping
                key = (prog_code, role_code, day_code)
                # Use computed amount, or compute it if needed
                amount = line.amount if line.amount else (line.value * line.hourly_wage if line.value and line.hourly_wage else 0.0)
                row_data[key] = amount
                
                # Accumulate by program - use the same amount variable
                if prog_code == 'CT_A':
                    ct_a_total += amount
                elif prog_code == 'CT_B':
                    ct_b_total += amount
                elif prog_code == 'CT_C':
                    ct_c_total += amount
                elif prog_code == 'CT_D':
                    ct_d_total += amount
            
            # Helper function to format amount
            def format_amount(val):
                return '{:,.0f}'.format(val) if val and val > 0 else ''
            
            # Build row HTML - 37 columns total: STT(1) + Name(1) + Data(28) + Totals(5) + Bank(1)
            cells = []
            employee = emp_data.get('employee')
            if not employee:
                continue
            cells.append('<td class="text-center">{}</td>'.format(stt))  # STT
            cells.append('<td class="text-left">{}</td>'.format(employee.name or ''))  # Họ tên
            
            # Get values for CT A columns (6 columns)
            ct_a_blv_bongda_ngay_thuong = row_data.get(('CT_A', 'BLV_BONGDA', 'NGAY_THUONG'), 0) or 0.0
            ct_a_blv_bongda_ngay_le = row_data.get(('CT_A', 'BLV_BONGDA', 'NGAY_LE'), 0) or 0.0
            ct_a_blv_caulong_ngay_thuong = row_data.get(('CT_A', 'BLV_CAULONG', 'NGAY_THUONG'), 0) or 0.0
            ct_a_blv_caulong_ngay_le = row_data.get(('CT_A', 'BLV_CAULONG', 'NGAY_LE'), 0) or 0.0
            ct_a_kythuat_thu_dung_ngay_thuong = row_data.get(('CT_A', 'KYTHUAT_THU_DUNG', 'NGAY_THUONG'), 0) or 0.0
            ct_a_kythuat_thu_dung_ngay_le = row_data.get(('CT_A', 'KYTHUAT_THU_DUNG', 'NGAY_LE'), 0) or 0.0
            
            # Get values for CT B columns (8 columns)
            ct_b_bientapvien_ngay_thuong = row_data.get(('CT_B', 'BIENTAPVIEN', 'NGAY_THUONG'), 0) or 0.0
            ct_b_bientapvien_ngay_le = row_data.get(('CT_B', 'BIENTAPVIEN', 'NGAY_LE'), 0) or 0.0
            ct_b_kythuatvien_ngay_thuong = row_data.get(('CT_B', 'KYTHUATVIEN', 'NGAY_THUONG'), 0) or 0.0
            ct_b_kythuatvien_ngay_le = row_data.get(('CT_B', 'KYTHUATVIEN', 'NGAY_LE'), 0) or 0.0
            ct_b_dan_chuongtrinh_ngay_thuong = row_data.get(('CT_B', 'DAN_CHUONGTRINH', 'NGAY_THUONG'), 0) or 0.0
            ct_b_dan_chuongtrinh_ngay_le = row_data.get(('CT_B', 'DAN_CHUONGTRINH', 'NGAY_LE'), 0) or 0.0
            ct_b_quay_phim_ngay_thuong = row_data.get(('CT_B', 'QUAY_PHIM', 'NGAY_THUONG'), 0) or 0.0
            ct_b_quay_phim_ngay_le = row_data.get(('CT_B', 'QUAY_PHIM', 'NGAY_LE'), 0) or 0.0
            
            # Get values for CT C columns (12 columns)
            ct_c_dao_dien_ngay_thuong = row_data.get(('CT_C', 'DAO_DIEN', 'NGAY_THUONG'), 0) or 0.0
            ct_c_dao_dien_ngay_le = row_data.get(('CT_C', 'DAO_DIEN', 'NGAY_LE'), 0) or 0.0
            ct_c_tro_ly_ngay_thuong = row_data.get(('CT_C', 'TRO_LY', 'NGAY_THUONG'), 0) or 0.0
            ct_c_tro_ly_ngay_le = row_data.get(('CT_C', 'TRO_LY', 'NGAY_LE'), 0) or 0.0
            ct_c_mc_ngay_thuong = row_data.get(('CT_C', 'MC', 'NGAY_THUONG'), 0) or 0.0
            ct_c_mc_ngay_le = row_data.get(('CT_C', 'MC', 'NGAY_LE'), 0) or 0.0
            ct_c_quay_phim_c_ngay_thuong = row_data.get(('CT_C', 'QUAY_PHIM_C', 'NGAY_THUONG'), 0) or 0.0
            ct_c_quay_phim_c_ngay_le = row_data.get(('CT_C', 'QUAY_PHIM_C', 'NGAY_LE'), 0) or 0.0
            ct_c_kythuatvien_c_ngay_thuong = row_data.get(('CT_C', 'KYTHUATVIEN_C', 'NGAY_THUONG'), 0) or 0.0
            ct_c_kythuatvien_c_ngay_le = row_data.get(('CT_C', 'KYTHUATVIEN_C', 'NGAY_LE'), 0) or 0.0
            ct_c_bientapvien_c_ngay_thuong = row_data.get(('CT_C', 'BIENTAPVIEN_C', 'NGAY_THUONG'), 0) or 0.0
            ct_c_bientapvien_c_ngay_le = row_data.get(('CT_C', 'BIENTAPVIEN_C', 'NGAY_LE'), 0) or 0.0
            
            # Get values for CT D columns (2 columns)
            ct_d_blv_btv_trong_gio = row_data.get(('CT_D', 'BLV_BTV', 'TRONG_GIO'), 0) or 0.0
            ct_d_blv_btv_ngoai_gio = row_data.get(('CT_D', 'BLV_BTV', 'NGOAI_GIO'), 0) or 0.0
            
            # Accumulate totals
            totals['ct_a_blv_bongda_ngay_thuong'] += ct_a_blv_bongda_ngay_thuong
            totals['ct_a_blv_bongda_ngay_le'] += ct_a_blv_bongda_ngay_le
            totals['ct_a_blv_caulong_ngay_thuong'] += ct_a_blv_caulong_ngay_thuong
            totals['ct_a_blv_caulong_ngay_le'] += ct_a_blv_caulong_ngay_le
            totals['ct_a_kythuat_thu_dung_ngay_thuong'] += ct_a_kythuat_thu_dung_ngay_thuong
            totals['ct_a_kythuat_thu_dung_ngay_le'] += ct_a_kythuat_thu_dung_ngay_le
            totals['ct_b_bientapvien_ngay_thuong'] += ct_b_bientapvien_ngay_thuong
            totals['ct_b_bientapvien_ngay_le'] += ct_b_bientapvien_ngay_le
            totals['ct_b_kythuatvien_ngay_thuong'] += ct_b_kythuatvien_ngay_thuong
            totals['ct_b_kythuatvien_ngay_le'] += ct_b_kythuatvien_ngay_le
            totals['ct_b_dan_chuongtrinh_ngay_thuong'] += ct_b_dan_chuongtrinh_ngay_thuong
            totals['ct_b_dan_chuongtrinh_ngay_le'] += ct_b_dan_chuongtrinh_ngay_le
            totals['ct_b_quay_phim_ngay_thuong'] += ct_b_quay_phim_ngay_thuong
            totals['ct_b_quay_phim_ngay_le'] += ct_b_quay_phim_ngay_le
            totals['ct_c_dao_dien_ngay_thuong'] += ct_c_dao_dien_ngay_thuong
            totals['ct_c_dao_dien_ngay_le'] += ct_c_dao_dien_ngay_le
            totals['ct_c_tro_ly_ngay_thuong'] += ct_c_tro_ly_ngay_thuong
            totals['ct_c_tro_ly_ngay_le'] += ct_c_tro_ly_ngay_le
            totals['ct_c_mc_ngay_thuong'] += ct_c_mc_ngay_thuong
            totals['ct_c_mc_ngay_le'] += ct_c_mc_ngay_le
            totals['ct_c_quay_phim_c_ngay_thuong'] += ct_c_quay_phim_c_ngay_thuong
            totals['ct_c_quay_phim_c_ngay_le'] += ct_c_quay_phim_c_ngay_le
            totals['ct_c_kythuatvien_c_ngay_thuong'] += ct_c_kythuatvien_c_ngay_thuong
            totals['ct_c_kythuatvien_c_ngay_le'] += ct_c_kythuatvien_c_ngay_le
            totals['ct_c_bientapvien_c_ngay_thuong'] += ct_c_bientapvien_c_ngay_thuong
            totals['ct_c_bientapvien_c_ngay_le'] += ct_c_bientapvien_c_ngay_le
            totals['ct_d_blv_btv_trong_gio'] += ct_d_blv_btv_trong_gio
            totals['ct_d_blv_btv_ngoai_gio'] += ct_d_blv_btv_ngoai_gio
            totals['total_ct'] += emp_data['total']
            totals['total_ct_a'] += ct_a_total
            totals['total_ct_b'] += ct_b_total
            totals['total_ct_c'] += ct_c_total
            totals['total_ct_d'] += ct_d_total
            totals['total_received'] += emp_data['total']
            
            # CT A columns (6 columns)
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_a_blv_bongda_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_a_blv_bongda_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_a_blv_caulong_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_a_blv_caulong_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_a_kythuat_thu_dung_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_a_kythuat_thu_dung_ngay_le)))
            
            # CT B columns (8 columns)
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_bientapvien_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_bientapvien_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_kythuatvien_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_kythuatvien_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_dan_chuongtrinh_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_dan_chuongtrinh_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_quay_phim_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_b_quay_phim_ngay_le)))
            
            # CT C columns (12 columns)
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_dao_dien_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_dao_dien_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_tro_ly_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_tro_ly_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_mc_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_mc_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_quay_phim_c_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_quay_phim_c_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_kythuatvien_c_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_kythuatvien_c_ngay_le)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_bientapvien_c_ngay_thuong)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_c_bientapvien_c_ngay_le)))
            
            # CT D columns (2 columns)
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_d_blv_btv_trong_gio)))
            cells.append('<td class="text-right">{}</td>'.format(format_amount(ct_d_blv_btv_ngoai_gio)))
            
            # Total columns (6 columns)
            cells.append('<td class="text-right">{:,.0f}</td>'.format(emp_data['total']))  # TỔNG CỘNG CT
            cells.append('<td class="text-right">{}</td>'.format('{:,.0f}'.format(ct_a_total) if ct_a_total > 0 else ''))  # Thực nhận CT A
            cells.append('<td class="text-right">{}</td>'.format('{:,.0f}'.format(ct_b_total) if ct_b_total > 0 else ''))  # Thực nhận CT B
            cells.append('<td class="text-right">{}</td>'.format('{:,.0f}'.format(ct_c_total) if ct_c_total > 0 else ''))  # Thực nhận CT C
            cells.append('<td class="text-right">{}</td>'.format('{:,.0f}'.format(ct_d_total) if ct_d_total > 0 else ''))  # CT Talk Show (D)
            cells.append('<td class="text-right">{:,.0f}</td>'.format(emp_data['total']))  # TỔNG THỰC NHẬN
            
            # Bank account
            bank_acc = ''
            if employee and hasattr(employee, 'bank_account_id') and employee.bank_account_id:
                bank_acc = employee.bank_account_id.acc_number or ''
            cells.append('<td class="text-left">{}</td>'.format(bank_acc))  # TÀI KHOẢN VIETINBANK
            
            rows_html += '<tr>{}</tr>'.format(''.join(cells))
            stt += 1
        
        # Build total row - Use f-string to avoid format index errors
        # 37 columns: colspan="2" (STT+Name) + 28 data + 6 totals + 1 bank
        # Prepare conditional displays for totals
        total_ct_a_display = f"{totals['total_ct_a']:,.0f}" if totals['total_ct_a'] > 0 else ''
        total_ct_b_display = f"{totals['total_ct_b']:,.0f}" if totals['total_ct_b'] > 0 else ''
        total_ct_c_display = f"{totals['total_ct_c']:,.0f}" if totals['total_ct_c'] > 0 else ''
        total_ct_d_display = f"{totals['total_ct_d']:,.0f}" if totals['total_ct_d'] > 0 else ''
        
        total_row = f"""
        <tr style="font-weight:bold; background-color: #fffec6;">
          <td colspan="2" class="text-center">TỔNG</td>
          <td class="text-right">{totals['ct_a_blv_bongda_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_a_blv_bongda_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_a_blv_caulong_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_a_blv_caulong_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_a_kythuat_thu_dung_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_a_kythuat_thu_dung_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_b_bientapvien_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_b_bientapvien_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_b_kythuatvien_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_b_kythuatvien_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_b_dan_chuongtrinh_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_b_dan_chuongtrinh_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_b_quay_phim_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_b_quay_phim_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_c_dao_dien_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_c_dao_dien_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_c_tro_ly_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_c_tro_ly_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_c_mc_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_c_mc_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_c_quay_phim_c_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_c_quay_phim_c_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_c_kythuatvien_c_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_c_kythuatvien_c_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_c_bientapvien_c_ngay_thuong']:,.0f}</td>
          <td class="text-right">{totals['ct_c_bientapvien_c_ngay_le']:,.0f}</td>
          <td class="text-right">{totals['ct_d_blv_btv_trong_gio']:,.0f}</td>
          <td class="text-right">{totals['ct_d_blv_btv_ngoai_gio']:,.0f}</td>
          <td class="text-right">{totals['total_ct']:,.0f}</td>
          <td class="text-right">{total_ct_a_display}</td>
          <td class="text-right">{total_ct_b_display}</td>
          <td class="text-right">{total_ct_c_display}</td>
          <td class="text-right">{total_ct_d_display}</td>
          <td class="text-right">{totals['total_received']:,.0f}</td>
          <td class="text-left"></td>
        </tr>
        """
        
        return style + header + rows_html + total_row + '</table></div>'
    
    def action_confirm(self):
        self.write({"state": "confirmed"})
    
    def action_post(self):
        # Tạo các bản ghi hr.overtime từ line_ids
        # Lấy payroll_period đầu tiên nếu có nhiều tháng
        payroll_period = self.payroll_period_ids[0].code if self.payroll_period_ids else "01"
        for line in self.line_ids:
            if not line.employee_id:
                continue
            # Chỉ tạo hr.overtime cho he_so_gio và he_so_m, không tạo cho he_so_phim
            if self.calc_type == "he_so_phim":
                continue
            # Kiểm tra xem đã có bản ghi hr.overtime chưa
            existing = self.env["hr.overtime"].search([
                ("employee_id", "=", line.employee_id.id),
                ("payroll_period", "=", payroll_period),
                ("payroll_year", "=", str(self.payroll_year)),
                ("ot_category_detail_id", "=", line.ot_category_detail_id.id),
            ], limit=1)
            if existing:
                # Cập nhật nếu đã có
                existing.write({
                    "hours": line.value,
                    "amount": line.amount,
                })
            else:
                # Tạo mới
                self.env["hr.overtime"].create({
                    "employee_id": line.employee_id.id,
                    "payroll_period": payroll_period,
                    "payroll_year": str(self.payroll_year),
                    "hours": line.value,
                    "ot_category_detail_id": line.ot_category_detail_id.id,
                    "hourly_wage": line.hourly_wage,
                    "amount": line.amount,
                    "state": "draft",
                })
        self.write({"state": "posted"})
    
    def action_export_excel(self):
        """Xuất Excel bảng thanh toán theo loại tính lương"""
        self.ensure_one()
        if self.calc_type == "he_so_gio":
            return self._export_excel_he_so_gio()
        elif self.calc_type == "he_so_m":
            return self._export_excel_he_so_m()
        elif self.calc_type == "he_so_phim":
            return self._export_excel_he_so_phim()
        elif self.calc_type == "he_so_thethao":
            return self._export_excel_he_so_thethao()
        else:
            raise UserError(_("Loại tính lương không hợp lệ"))
    
    def _export_excel_he_so_gio(self):
        """Xuất Excel cho loại Ca trực"""
        dataset = self._build_dataset_from_lines_he_so_gio()
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "OT_GIO"
        
        # Styles
        border = Border(
            left=Side(style="thin", color="9E9E9E"),
            right=Side(style="thin", color="9E9E9E"),
            top=Side(style="thin", color="9E9E9E"),
            bottom=Side(style="thin", color="9E9E9E"),
        )
        header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        title_font = Font(name="Times New Roman", size=16, bold=True)
        subtitle_font = Font(name="Times New Roman", size=14, bold=True)
        header_font = Font(name="Times New Roman", bold=True)
        bold_font = Font(name="Times New Roman", bold=True)
        body_font = Font(name="Times New Roman")
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        right = Alignment(horizontal="right", vertical="center")
        left = Alignment(horizontal="left", vertical="center")
        currency_fmt = "#,##0"
        
        def _set(cell, value=None, font=None, fill=None, align=None, num_format=None, border_on=True):
            if value is not None:
                cell.value = value
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if align:
                cell.alignment = align
            if num_format:
                cell.number_format = num_format
            if border_on:
                cell.border = border
        
        # Header info
        company = self.env.company
        ws.merge_cells("B1:E1")
        _set(ws["B1"], company.name or "", font=bold_font, align=left, border_on=False)
        ws.merge_cells("B2:E2")
        _set(ws["B2"], _("Địa chỉ: %s") % (company.street or ""), align=left, border_on=False)
        
        # --- Tiêu đề quốc gia (P → AB) ---
        ws.merge_cells("P1:AB1")
        _set(ws["P1"], _("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), font=bold_font, align=center, border_on=False)
        ws.merge_cells("P2:AB2")
        _set(ws["P2"], _("Độc lập - Tự do - Hạnh phúc"), font=bold_font, align=center, border_on=False)

        # Title
        payroll_period_str = ", ".join([p.name for p in self.payroll_period_ids]) if self.payroll_period_ids else ""
        ws.merge_cells("A4:AB4")
        _set(
            ws["A4"],
            (_("BẢNG THANH TOÁN LƯƠNG KHOÁN TRỰC %s NĂM %s") % (payroll_period_str, self.payroll_year)).upper(),
            font=title_font,
            align=center,
            border_on=False,
        )
        department_str = ", ".join([d.name for d in self.department_ids]) if self.department_ids else ""
        ws.merge_cells("A5:AB5")
        _set(ws["A5"], department_str, font=subtitle_font, align=center, border_on=False)
        
        start_row = 7
        
        # ------------------------------------------------------------------
        # Table header with merged cells (3 header rows)
        # ------------------------------------------------------------------
        # Main level (Level 1)
        headers_lvl1 = [
            ("A", "A", "STT"),
            ("B", "B", _("HỌ VÀ TÊN")),
            ("C", "I", _("CÔNG LÀM THÊM")),
            ("J", "J", _("TỔNG GIỜ")),
            ("K", "K", _("LƯƠNG TC")),
            ("L", "L", _("PHỤ CẤP NĂNG SUẤT")),
            ("M", "M", _("TỔNG LƯƠNG")),
            ("N", "N", "K"),
            ("O", "O", _("TỶ LỆ HOÀN THÀNH")),
            ("P", "P", "M"),
            # Cột Q đến V: show luôn 6 loại như hình
            ("Q", "Q", _("Ca 1  Mức khoán ngày thường (5 giờ/ buổi)")),
            ("R", "R", _("Ca 1  Mức khoán ngày nghỉ (5 giờ/ buổi)")),
            ("S", "S", _("Ca 2  Mức khoán ngày thường (9,5 giờ/ buổi)")),
            ("T", "T", _("Ca 2  Mức khoán ngày thường (14,5 giờ/ buổi)")),
            ("U", "U", _("Ca 2  Mức khoán ngày nghỉ (9,5 giờ/ buổi)")),
            ("V", "V", _("Ca 2  Mức khoán ngày nghỉ (14,5 giờ/ buổi)")),
            ("W", "Y", _("LƯƠNG KHOÁN THỰC NHẬN")),
            ("Z", "Z", _("TỔNG THỰC NHẬN")),
            ("AA", "AA", _("SỐ TK VIETINBANK")),
            ("AB", "AB", _("GHI CHÚ")),
        ]
        for col_start, col_end, label in headers_lvl1:
            if col_start == col_end:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+2}")
            else:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row}")
            _set(ws[f"{col_start}{start_row}"], label, font=header_font, fill=header_fill, align=center)
        # --- Ẩn cột Q → V ---
        for col in ["Q", "R", "S", "T", "U", "V"]:
            ws.column_dimensions[col].hidden = True
        # Level 2 for OT hours
        ws.merge_cells(f"C{start_row+1}:E{start_row+1}")
        ws.merge_cells(f"F{start_row+1}:H{start_row+1}")
        ws.merge_cells(f"I{start_row+1}:I{start_row+2}")
        _set(ws[f"C{start_row+1}"], _("Ngày thường"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"F{start_row+1}"], _("Ngày nghỉ"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"I{start_row+1}"], _("Ngày lễ"), font=header_font, fill=header_fill, align=center)
        
        # Level 3 for OT hours detail
        hour_headers = [
            ("C", _("Ca 1 (5g)")),
            ("D", _("Ca 2 (9,5g)")),
            ("E", _("Ca 2 (14,5g)")),
            ("F", _("Ca 1 (5g)")),
            ("G", _("Ca 2 (9,5g)")),
            ("H", _("Ca 2 (14,5g)")),
        ]
        for col, label in hour_headers:
            _set(ws[f"{col}{start_row+2}"], label, font=header_font, fill=header_fill, align=center)
        
        # Level 2 for income (thực nhận)
        ws.merge_cells(f"W{start_row+1}:W{start_row+2}")
        ws.merge_cells(f"X{start_row+1}:X{start_row+2}")
        ws.merge_cells(f"Y{start_row+1}:Y{start_row+2}")
        _set(ws[f"W{start_row+1}"], _("Ngày thường"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"X{start_row+1}"], _("Ngày nghỉ"), font=header_font, fill=header_fill, align=center)
        _set(ws[f"Y{start_row+1}"], _("Ngày lễ"), font=header_font, fill=header_fill, align=center)
        
        # Border cho toàn bộ vùng header (hàng 7-9, cột A-AB)
        for r in range(start_row, start_row + 3):
            for c in range(1, 29):
                try:
                    cell = ws.cell(row=r, column=c)
                    cell.border = border
                except:
                    pass
        
        # ------------------------------------------------------------------
        # Body
        # ------------------------------------------------------------------
        row_idx = start_row + 3
        rate_values = {
            "nt_ca1": 110000,
            "nt_ca2_95": 210000,
            "nt_ca2_145": 210000,
            "nn_ca1": 130000,
            "nn_ca2_95": 260000,
            "nn_ca2_145": 260000,
        }
        
        totals = {
            "hours_nt_ca1": 0.0,
            "hours_nt_ca2_95": 0.0,
            "hours_nt_ca2_145": 0.0,
            "hours_nn_ca1": 0.0,
            "hours_nn_ca2_95": 0.0,
            "hours_nn_ca2_145": 0.0,
            "hours_le": 0.0,
            "total_hours": 0.0,
            "salary_ot": 0.0,
            "productivity_allowance": 0.0,
            "total_salary": 0.0,
            "amount_nt_only": 0.0,
            "amount_nn_only": 0.0,
            "amount_le_only": 0.0,
            "total_received": 0.0,
        }
        
        for idx, item in enumerate(dataset, start=1):
            emp = item.get("employee")
            employee_name = emp.name if emp else ""
            
            # Data rows
            ws.cell(row=row_idx, column=1, value=idx)
            ws.cell(row=row_idx, column=2, value=employee_name)
            ws.cell(row=row_idx, column=3, value=item.get("hours_nt_ca1", 0.0))
            ws.cell(row=row_idx, column=4, value=item.get("hours_nt_ca2_95", 0.0))
            ws.cell(row=row_idx, column=5, value=item.get("hours_nt_ca2_145", 0.0))
            ws.cell(row=row_idx, column=6, value=item.get("hours_nn_ca1", 0.0))
            ws.cell(row=row_idx, column=7, value=item.get("hours_nn_ca2_95", 0.0))
            ws.cell(row=row_idx, column=8, value=item.get("hours_nn_ca2_145", 0.0))
            ws.cell(row=row_idx, column=9, value=item.get("hours_le", 0.0))
            ws.cell(row=row_idx, column=10, value=item.get("total_hours", 0.0))
            ws.cell(row=row_idx, column=11, value=item.get("salary_ot", 0.0))
            ws.cell(row=row_idx, column=12, value=item.get("productivity_allowance", 0.0))
            ws.cell(row=row_idx, column=13, value=item.get("total_salary", 0.0))
            ws.cell(row=row_idx, column=14, value=item.get("k_factor", 1.0))
            ws.cell(row=row_idx, column=15, value=item.get("completion_rate", 1.0))
            ws.cell(row=row_idx, column=16, value=item.get("m_factor", 3.0))
            # Định mức tiền/ca
            ws.cell(row=row_idx, column=17, value=rate_values["nt_ca1"])
            ws.cell(row=row_idx, column=18, value=rate_values["nn_ca1"])
            ws.cell(row=row_idx, column=19, value=rate_values["nt_ca2_95"])
            ws.cell(row=row_idx, column=20, value=rate_values["nt_ca2_145"])
            ws.cell(row=row_idx, column=21, value=rate_values["nn_ca2_95"])
            ws.cell(row=row_idx, column=22, value=rate_values["nn_ca2_145"])
            # Lương khoán thực nhận
            ws.cell(row=row_idx, column=23, value=item.get("amount_nt_only", 0.0))
            ws.cell(row=row_idx, column=24, value=item.get("amount_nn_only", 0.0))
            ws.cell(row=row_idx, column=25, value=item.get("amount_le_only", 0.0))
            ws.cell(row=row_idx, column=26, value=item.get("total_received", 0.0))
            bank_acc = getattr(emp.bank_account_id, "acc_number", "") if emp and emp.bank_account_id else ""
            ws.cell(row=row_idx, column=27, value=bank_acc)
            ws.cell(row=row_idx, column=28, value="")
            
            # Apply styles
            for col in range(1, 29):
                cell = ws.cell(row=row_idx, column=col)
                cell.font = body_font
                cell.border = border
                if col == 1:  # STT
                    cell.alignment = center
                elif col == 2:  # Họ và tên
                    cell.alignment = left
                elif col in [3, 4, 5, 6, 7, 8, 9, 10, 14, 15, 16]:  # Số giờ, K, Tỷ lệ, M
                    cell.alignment = center
                elif col in [11, 12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]:  # Tiền
                    cell.alignment = right
                    cell.number_format = currency_fmt
                else:  # Bank, Ghi chú
                    cell.alignment = left
            
            # Update totals
            totals["hours_nt_ca1"] += item.get("hours_nt_ca1", 0.0)
            totals["hours_nt_ca2_95"] += item.get("hours_nt_ca2_95", 0.0)
            totals["hours_nt_ca2_145"] += item.get("hours_nt_ca2_145", 0.0)
            totals["hours_nn_ca1"] += item.get("hours_nn_ca1", 0.0)
            totals["hours_nn_ca2_95"] += item.get("hours_nn_ca2_95", 0.0)
            totals["hours_nn_ca2_145"] += item.get("hours_nn_ca2_145", 0.0)
            totals["hours_le"] += item.get("hours_le", 0.0)
            totals["total_hours"] += item.get("total_hours", 0.0)
            totals["salary_ot"] += item.get("salary_ot", 0.0)
            totals["productivity_allowance"] += item.get("productivity_allowance", 0.0)
            totals["total_salary"] += item.get("total_salary", 0.0)
            totals["amount_nt_only"] += item.get("amount_nt_only", 0.0)
            totals["amount_nn_only"] += item.get("amount_nn_only", 0.0)
            totals["amount_le_only"] += item.get("amount_le_only", 0.0)
            totals["total_received"] += item.get("total_received", 0.0)
            
            row_idx += 1
        
        # Total row
        ws.cell(row=row_idx, column=1, value="TỔNG")
        ws.cell(row=row_idx, column=2, value="")
        ws.cell(row=row_idx, column=3, value=totals["hours_nt_ca1"])
        ws.cell(row=row_idx, column=4, value=totals["hours_nt_ca2_95"])
        ws.cell(row=row_idx, column=5, value=totals["hours_nt_ca2_145"])
        ws.cell(row=row_idx, column=6, value=totals["hours_nn_ca1"])
        ws.cell(row=row_idx, column=7, value=totals["hours_nn_ca2_95"])
        ws.cell(row=row_idx, column=8, value=totals["hours_nn_ca2_145"])
        ws.cell(row=row_idx, column=9, value=totals["hours_le"])
        ws.cell(row=row_idx, column=10, value=totals["total_hours"])
        ws.cell(row=row_idx, column=11, value=totals["salary_ot"])
        ws.cell(row=row_idx, column=12, value=totals["productivity_allowance"])
        ws.cell(row=row_idx, column=13, value=totals["total_salary"])
        ws.cell(row=row_idx, column=23, value=totals["amount_nt_only"])
        ws.cell(row=row_idx, column=24, value=totals["amount_nn_only"])
        ws.cell(row=row_idx, column=25, value=totals["amount_le_only"])
        ws.cell(row=row_idx, column=26, value=totals["total_received"])
        
        # Apply styles for total row
        for col in range(1, 29):
            cell = ws.cell(row=row_idx, column=col)
            cell.font = bold_font
            cell.border = border
            if col == 1:
                cell.alignment = center
            elif col == 2:
                cell.alignment = left
            elif col in [3, 4, 5, 6, 7, 8, 9, 10]:
                cell.alignment = center
            elif col in [11, 12, 13, 23, 24, 25, 26]:
                cell.alignment = right
                cell.number_format = currency_fmt
            else:
                cell.alignment = left
        
        # Column widths
        widths = {
            1: 8,   # STT
            2: 25,  # Họ và tên
            3: 10,  # Công làm thêm
            4: 10,
            5: 10,
            6: 10,
            7: 10,
            8: 10,
            9: 10,
            10: 12,  # Tổng giờ
            11: 14,  # Lương TC
            12: 16,  # Phụ cấp năng suất
            13: 14,  # Tổng lương
            14: 7,   # K
            15: 14,  # Tỷ lệ hoàn thành
            16: 7,   # M
            17: 20,  # Định mức
            18: 20,
            19: 20,
            20: 20,
            21: 20,
            22: 20,
            23: 16,  # Lương khoán thực nhận
            24: 16,
            25: 16,
            26: 16,  # Tổng thực nhận
            27: 18,  # Số TK
            28: 14,  # Ghi chú
        }
        for col_idx, w in widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = w
        
        # Save to buffer
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Create attachment and return download action
        filename = f"BANG_THANH_TOAN_CA_TRUC_{self.payroll_year}_{self.name.replace('/', '_')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
    
    def _export_excel_he_so_m(self):
        """Xuất Excel cho loại Ngoài giờ"""
        dataset = self._build_dataset_from_lines_he_so_m()
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "OT_M"
        
        # Styles
        border = Border(
            left=Side(style="thin", color="9E9E9E"),
            right=Side(style="thin", color="9E9E9E"),
            top=Side(style="thin", color="9E9E9E"),
            bottom=Side(style="thin", color="9E9E9E"),
        )
        header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        title_font = Font(name="Times New Roman", size=16, bold=True)
        subtitle_font = Font(name="Times New Roman", size=14, bold=True)
        header_font = Font(name="Times New Roman", bold=True)
        bold_font = Font(name="Times New Roman", bold=True)
        body_font = Font(name="Times New Roman")
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        right = Alignment(horizontal="right", vertical="center")
        left = Alignment(horizontal="left", vertical="center")
        currency_fmt = "#,##0"
        
        def _set(cell, value=None, font=None, fill=None, align=None, num_format=None, border_on=True):
            # Gán giá trị (chỉ vào cell chính của vùng merge)
            if value is not None:
                try:
                    cell.value = value
                except AttributeError:
                    # Cell đã được merge, bỏ qua việc gán giá trị
                    pass
            # Áp dụng style (có thể áp dụng cho cả MergedCell)
            try:
                if font:
                    cell.font = font
                if fill:
                    cell.fill = fill
                if align:
                    cell.alignment = align
                if num_format:
                    cell.number_format = num_format
                if border_on:
                    cell.border = border
            except AttributeError:
                # Nếu không thể áp dụng style cho MergedCell, bỏ qua
                pass
        
        # Header info
        company = self.env.company
        ws.merge_cells("A1:F1")
        _set(ws["A1"], company.name or "", font=bold_font, align=center, border_on=False)
        ws.merge_cells("A2:F2")
        _set(ws["A2"], _("Địa chỉ: %s") % (company.street or ""), align=center, border_on=False)
        # --- Tiêu đề quốc gia (P → T) ---  
        ws.merge_cells("P1:T1")
        _set(ws["P1"], _("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), font=bold_font, align=center, border_on=False)
        ws.merge_cells("P2:T2")
        _set(ws["P2"], _("Độc lập - Tự do - Hạnh phúc"), font=bold_font, align=center, border_on=False)
        # Title
        payroll_period_str = ", ".join([p.name for p in self.payroll_period_ids]) if self.payroll_period_ids else ""
        ws.merge_cells("A4:T4")
        _set(
            ws["A4"],
            (_("BẢNG THANH TOÁN LƯƠNG NGOÀI GIỜ %s NĂM %s") % (payroll_period_str, self.payroll_year)).upper(),
            font=title_font,
            align=center,
            border_on=False,
        )
        department_str = ", ".join([d.name for d in self.department_ids]) if self.department_ids else ""
        ws.merge_cells("A5:T5")
        _set(ws["A5"], department_str, font=subtitle_font, align=center, border_on=False)
     
        
        start_row = 7
        
        # Headers level 1 - merge trước, sau đó gán giá trị
        headers_lvl1 = [
            ("A", "A", "STT", 2),
            ("B", "B", "HỌ VÀ TÊN", 2),
            ("C", "E", "CÔNG LÀM THÊM", 1),
            ("F", "F", "TỔNG GIỜ", 2),
            ("G", "G", "LƯƠNG TC", 2),
            ("H", "H", "PHỤ CẤP NĂNG SUẤT", 2),
            ("I", "I", "TỔNG LƯƠNG", 2),
            ("J", "J", "K", 2),
            ("K", "K", "TỶ LỆ HOÀN THÀNH", 2),
            ("L", "L", "M1", 2),
            ("M", "M", "M2", 2),
            ("N", "N", "M3", 2),
            ("O", "Q", "LƯƠNG KHOÁN THỰC NHẬN", 1),
            ("R", "R", "TỔNG THỰC NHẬN", 2),
            ("S", "S", "SỐ TK VIETINBANK", 2),
            ("T", "T", "GHI CHÚ", 2),
        ]
        
        for col_start, col_end, label, rowspan in headers_lvl1:
            if rowspan == 1:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row}")
            else:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+rowspan-1}")
            # Chỉ gán giá trị vào cell đầu tiên của vùng merge
            _set(ws[f"{col_start}{start_row}"], label, font=header_font, fill=header_fill, align=center)
        
        # Headers level 2 - merge trước, sau đó gán giá trị
        # Chỉ có 1 row, không merge thêm
        for col, label in (("C", "Ngày thường"), ("D", "Ngày nghỉ"), ("E", "Ngày lễ")):
            _set(ws[f"{col}{start_row+1}"], label, font=header_font, fill=header_fill, align=center)

        for col, label in (("O", "Ngày thường"), ("P", "Ngày nghỉ"), ("Q", "Ngày lễ")):
            _set(ws[f"{col}{start_row+1}"], label, font=header_font, fill=header_fill, align=center)
        
      # Border cho toàn bộ vùng header (2 hàng, cột A–T)
        for r in range(start_row, start_row + 2):
            for c in range(1, 21):  # A=1 → T=20
                ws.cell(row=r, column=c).border = border

        
        # Data rows
        row = start_row + 2
        totals = {
            "ot_nt": 0.0,
            "ot_nn": 0.0,
            "ot_le": 0.0,
            "total_hours": 0.0,
            "salary_ot": 0.0,
            "productivity_allowance": 0.0,
            "total_salary": 0.0,
            "amount_nt_only": 0.0,
            "amount_nn_only": 0.0,
            "amount_le_only": 0.0,
            "total_received": 0.0,
        }
        
        for idx, item in enumerate(dataset, start=1):
            employee_obj = item.get('employee')
            employee_name = employee_obj.name if employee_obj else ''
            
            _set(ws[f"A{row}"], idx, font=body_font, align=center)
            _set(ws[f"B{row}"], employee_name, font=body_font, align=left)
            _set(ws[f"C{row}"], item.get('ot_nt', 0.0), font=body_font, align=center)
            _set(ws[f"D{row}"], item.get('ot_nn', 0.0), font=body_font, align=center)
            _set(ws[f"E{row}"], item.get('ot_le', 0.0), font=body_font, align=center)
            _set(ws[f"F{row}"], item.get('total_hours', 0.0), font=body_font, align=center)
            _set(ws[f"G{row}"], item.get('salary_ot', 0.0), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"H{row}"], item.get('productivity_allowance', 0.0), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"I{row}"], item.get('total_salary', 0.0), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"J{row}"], item.get('k_factor', 1.0), font=body_font, align=center)
            _set(ws[f"K{row}"], item.get('completion_rate', 1.0), font=body_font, align=center)
            _set(ws[f"L{row}"], "1.5", font=body_font, align=center)
            _set(ws[f"M{row}"], "2.0", font=body_font, align=center)
            _set(ws[f"N{row}"], "3.0", font=body_font, align=center)
            _set(ws[f"O{row}"], item.get('amount_nt_only', 0.0), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"P{row}"], item.get('amount_nn_only', 0.0), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"Q{row}"], item.get('amount_le_only', 0.0), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"R{row}"], item.get('total_received', 0.0), font=body_font, align=right, num_format=currency_fmt)
            
            bank_acc = item.get('bank_acc', '')
            _set(ws[f"S{row}"], bank_acc, font=body_font, align=left)
            _set(ws[f"T{row}"], "", font=body_font, align=left)
            
            # Update totals
            totals["ot_nt"] += item.get('ot_nt', 0.0)
            totals["ot_nn"] += item.get('ot_nn', 0.0)
            totals["ot_le"] += item.get('ot_le', 0.0)
            totals["total_hours"] += item.get('total_hours', 0.0)
            totals["salary_ot"] += item.get('salary_ot', 0.0)
            totals["productivity_allowance"] += item.get('productivity_allowance', 0.0)
            totals["total_salary"] += item.get('total_salary', 0.0)
            totals["amount_nt_only"] += item.get('amount_nt_only', 0.0)
            totals["amount_nn_only"] += item.get('amount_nn_only', 0.0)
            totals["amount_le_only"] += item.get('amount_le_only', 0.0)
            totals["total_received"] += item.get('total_received', 0.0)
            
            row += 1
        
        # Total row
        _set(ws[f"A{row}"], "TỔNG", font=bold_font, align=center)
        _set(ws[f"B{row}"], "", font=bold_font, align=left)
        _set(ws[f"C{row}"], totals["ot_nt"], font=bold_font, align=center)
        _set(ws[f"D{row}"], totals["ot_nn"], font=bold_font, align=center)
        _set(ws[f"E{row}"], totals["ot_le"], font=bold_font, align=center)
        _set(ws[f"F{row}"], totals["total_hours"], font=bold_font, align=center)
        _set(ws[f"G{row}"], totals["salary_ot"], font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"H{row}"], totals["productivity_allowance"], font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"I{row}"], totals["total_salary"], font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"O{row}"], totals["amount_nt_only"], font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"P{row}"], totals["amount_nn_only"], font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"Q{row}"], totals["amount_le_only"], font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"R{row}"], totals["total_received"], font=bold_font, align=right, num_format=currency_fmt)
        
        # Column widths
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 25
        for col in range(3, 21):
            ws.column_dimensions[get_column_letter(col)].width = 12
        
        # Save to buffer
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Create attachment and return download action
        filename = f"BANG_THANH_TOAN_NGOAI_GIO_{self.payroll_year}_{self.name.replace('/', '_')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
    
    def _export_excel_he_so_phim(self):
        """Xuất Excel cho loại Theo bộ phim"""
        dataset = self._build_dataset_from_lines_he_so_phim()
        film_name = self.film_name or ""
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "OT_PHIM"
        
        # Styles
        border = Border(
            left=Side(style="thin", color="9E9E9E"),
            right=Side(style="thin", color="9E9E9E"),
            top=Side(style="thin", color="9E9E9E"),
            bottom=Side(style="thin", color="9E9E9E"),
        )
        header_fill = PatternFill(start_color="FFFEC6", end_color="FFFEC6", fill_type="solid")
        title_font = Font(name="Times New Roman", size=16, bold=True)
        subtitle_font = Font(name="Times New Roman", size=14, bold=True)
        header_font = Font(name="Times New Roman", bold=True)
        bold_font = Font(name="Times New Roman", bold=True)
        body_font = Font(name="Times New Roman")
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        right = Alignment(horizontal="right", vertical="center")
        left = Alignment(horizontal="left", vertical="center")
        currency_fmt = "#,##0"
        
        def _set(cell, value=None, font=None, fill=None, align=None, num_format=None, border_on=True):
            if value is not None:
                cell.value = value
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if align:
                cell.alignment = align
            if num_format:
                cell.number_format = num_format
            if border_on:
                cell.border = border
        
        # Header info
        company = self.env.company
        ws.merge_cells("A1:F1")
        _set(ws["A1"], company.name or "", font=bold_font, align=center, border_on=False)
        ws.merge_cells("A2:F2")
        _set(ws["A2"], _("Địa chỉ: %s") % (company.street or ""), align=center, border_on=False)
        # --- Tiêu đề quốc gia (P → M) --- 
        ws.merge_cells("H1:L1")
        _set(ws["H1"], _("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), font=bold_font, align=center, border_on=False)
        ws.merge_cells("H2:L2")
        _set(ws["H2"], _("Độc lập - Tự do - Hạnh phúc"), font=bold_font, align=center, border_on=False)
        # Title
        payroll_period_str = ", ".join([p.name for p in self.payroll_period_ids]) if self.payroll_period_ids else ""
        ws.merge_cells("A4:L4")
        _set(
            ws["A4"],
            (_("BẢNG THANH TOÁN LƯƠNG KHOÁN %s NĂM %s") % (payroll_period_str, self.payroll_year)).upper(),
            font=title_font,
            align=center,
            border_on=False,
        )
        # department_str = ", ".join([d.name for d in self.department_ids]) if self.department_ids else ""
        # ws.merge_cells("A5:L5")
        # _set(ws["A5"], department_str, font=subtitle_font, align=center, border_on=False)
        
        department_str = ", ".join([d.name for d in self.department_ids]) if self.department_ids else ""
        if film_name:
            department_str = f"{department_str}\nPhim: {film_name}" if department_str else f"Phim: {film_name}"
        ws.merge_cells("A5:L5")
        _set(ws["A5"], department_str.upper(), font=subtitle_font, align=center, border_on=False)
        ws.row_dimensions[5].height = 50  # Thiết lập độ cao của hàng để đủ hiển thị chữ (có thể điều chỉnh lại giá trị height nếu cần)


        start_row = 7
        
        # Headers - multi-level
        # Level 1
        headers_lvl1 = [
            ("A", "A", "STT", 3),
            ("B", "B", "HỌ VÀ TÊN", 3),
            ("C", "D", "SỐ TẬP PHIM", 1),
            ("E", "E", "TỔNG CỘNG", 3),
            ("F", "F", "Tổ chuyên trách, giám sát (Tổ viên)", 3),
            ("G", "G", "Tổ chuyên trách, giám sát (Tổ trưởng)", 3),
            ("H", "H", "Lương khoán trực Tổ trưởng", 3),
            ("I", "I", "Lương khoán trực Tổ viên", 3),
            ("J", "J", "TỔNG THỰC NHẬN", 3),
            ("K", "K", "KÝ NHẬN", 3),
            ("L", "L", "GHI CHÚ", 3),
        ]
        
        for col_start, col_end, label, rowspan in headers_lvl1:
            if rowspan == 1:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row}")
            else:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+rowspan-1}")
            _set(ws[f"{col_start}{start_row}"], label, font=header_font, fill=header_fill, align=center)
        
        # Level 2 - Tên phim
        ws.merge_cells(f"C{start_row+1}:D{start_row+1}")
        _set(ws[f"C{start_row+1}"], f"{film_name}", font=header_font, fill=header_fill, align=center)
        
        # Level 3 - TỔ TRƯỞNG và TỔ VIÊN
        ws.merge_cells(f"C{start_row+2}:C{start_row+2}")
        _set(ws[f"C{start_row+2}"], "TỔ TRƯỞNG", font=header_font, fill=header_fill, align=center)
        ws.merge_cells(f"D{start_row+2}:D{start_row+2}")
        _set(ws[f"D{start_row+2}"], "TỔ VIÊN", font=header_font, fill=header_fill, align=center)
        
        # Border cho toàn bộ vùng header (hàng 7-8, cột A-L)
        for r in range(start_row, start_row + 3):
            for c in range(1, 13):
                try:
                    cell = ws.cell(row=r, column=c)
                    cell.border = border
                except:
                    pass
        # Get fixed rates
        category_to_truong = self.env["xxbrc.category.detail"].search([
            ("category_id.code", "=", "LIST_OT_PHIM"),
            ("code", "=", "to_truong")
        ], limit=1)
        category_to_vien = self.env["xxbrc.category.detail"].search([
            ("category_id.code", "=", "LIST_OT_PHIM"),
            ("code", "=", "to_vien")
        ], limit=1)
        DINH_MUC_TO_TRUONG = category_to_truong.value if category_to_truong and category_to_truong.value else 200000
        DINH_MUC_TO_VIEN = category_to_vien.value if category_to_vien and category_to_vien.value else 800000
        
        # Data rows
        row = start_row + 3
        totals = {
            "to_truong_episodes": 0.0,
            "to_vien_episodes": 0.0,
            "total_episodes": 0.0,
            "amount_to_truong": 0.0,
            "amount_to_vien": 0.0,
            "total_received": 0.0,
        }
        
        for idx, item in enumerate(dataset, start=1):
            employee_obj = item.get('employee')
            employee_name = employee_obj.name if employee_obj else ''
            department_name = item.get('department', {}).name if item.get('department') else ''
            
            _set(ws[f"A{row}"], idx, font=body_font, align=center)
            _set(ws[f"B{row}"], employee_name, font=body_font, align=left)
            _set(ws[f"C{row}"], item.get('to_truong_episodes', 0.0), font=body_font, align=center)
            _set(ws[f"D{row}"], item.get('to_vien_episodes', 0.0), font=body_font, align=center)
            _set(ws[f"E{row}"], item.get('total_episodes', 0.0), font=body_font, align=center)
            _set(ws[f"F{row}"], int(DINH_MUC_TO_VIEN), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"G{row}"], int(DINH_MUC_TO_TRUONG), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"H{row}"], int(item.get('amount_to_truong', 0.0)), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"I{row}"], int(item.get('amount_to_vien', 0.0)), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"J{row}"], int(item.get('total_received', 0.0)), font=body_font, align=right, num_format=currency_fmt)
            _set(ws[f"K{row}"], "", font=body_font, align=center)
            _set(ws[f"L{row}"], department_name, font=body_font, align=left)
            
            # Update totals
            totals["to_truong_episodes"] += item.get('to_truong_episodes', 0.0)
            totals["to_vien_episodes"] += item.get('to_vien_episodes', 0.0)
            totals["total_episodes"] += item.get('total_episodes', 0.0)
            totals["amount_to_truong"] += item.get('amount_to_truong', 0.0)
            totals["amount_to_vien"] += item.get('amount_to_vien', 0.0)
            totals["total_received"] += item.get('total_received', 0.0)
            
            row += 1
        
        # Total row
        _set(ws[f"A{row}"], "", font=bold_font, align=center)
        _set(ws[f"B{row}"], "TỔNG" ,font=bold_font, align=center)
        _set(ws[f"C{row}"], totals["to_truong_episodes"], font=bold_font, align=center)
        _set(ws[f"D{row}"], totals["to_vien_episodes"], font=bold_font, align=center)
        _set(ws[f"E{row}"], totals["total_episodes"], font=bold_font, align=center)
        _set(ws[f"F{row}"], "", font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"G{row}"], "", font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"H{row}"], int(totals["amount_to_truong"]), font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"I{row}"], int(totals["amount_to_vien"]), font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"J{row}"], int(totals["total_received"]), font=bold_font, align=right, num_format=currency_fmt)
        _set(ws[f"K{row}"], "", font=bold_font, align=center)
        _set(ws[f"L{row}"], "", font=bold_font, align=left)
        
        # Column widths
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 25
        for col in range(3, 13):
            ws.column_dimensions[get_column_letter(col)].width = 15
        
        # Save to buffer
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Create attachment and return download action
        filename = f"BANG_THANH_TOAN_THEO_BO_PHIM_{self.payroll_year}_{self.name.replace('/', '_')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
    
    def _export_excel_he_so_thethao(self):
        """Xuất Excel cho loại Thể thao"""
        # Group lines by employee (tương tự _build_html_he_so_thethao)
        employee_lines = {}
        lines = self.line_sport_ids
        if not lines:
            raise UserError(_("Chưa có dữ liệu nhân viên"))
        
        # Force compute amounts to ensure they're up to date
        for line in lines:
            if line.program_id and line.role_id and line.day_type_id:
                line._compute_hourly_wage()
                line._compute_amount()
        
        for line in lines:
            if not line.employee_id:
                continue
            emp_id = line.employee_id.id
            if emp_id not in employee_lines:
                employee_lines[emp_id] = {
                    'employee': line.employee_id,
                    'lines': [],
                    'total': 0.0,
                }
            employee_lines[emp_id]['lines'].append(line)
            amount = line.amount if line.amount else (line.value * line.hourly_wage if line.value and line.hourly_wage else 0.0)
            employee_lines[emp_id]['total'] += amount
        
        # Sort employees by name
        sorted_employees = sorted(employee_lines.values(), key=lambda x: (x['employee'].name or '') if x.get('employee') else '')
        
        # Initialize totals dictionary
        totals = {
            'ct_a_blv_bongda_ngay_thuong': 0.0,
            'ct_a_blv_bongda_ngay_le': 0.0,
            'ct_a_blv_caulong_ngay_thuong': 0.0,
            'ct_a_blv_caulong_ngay_le': 0.0,
            'ct_a_kythuat_thu_dung_ngay_thuong': 0.0,
            'ct_a_kythuat_thu_dung_ngay_le': 0.0,
            'ct_b_bientapvien_ngay_thuong': 0.0,
            'ct_b_bientapvien_ngay_le': 0.0,
            'ct_b_kythuatvien_ngay_thuong': 0.0,
            'ct_b_kythuatvien_ngay_le': 0.0,
            'ct_b_dan_chuongtrinh_ngay_thuong': 0.0,
            'ct_b_dan_chuongtrinh_ngay_le': 0.0,
            'ct_b_quay_phim_ngay_thuong': 0.0,
            'ct_b_quay_phim_ngay_le': 0.0,
            'ct_c_dao_dien_ngay_thuong': 0.0,
            'ct_c_dao_dien_ngay_le': 0.0,
            'ct_c_tro_ly_ngay_thuong': 0.0,
            'ct_c_tro_ly_ngay_le': 0.0,
            'ct_c_mc_ngay_thuong': 0.0,
            'ct_c_mc_ngay_le': 0.0,
            'ct_c_quay_phim_c_ngay_thuong': 0.0,
            'ct_c_quay_phim_c_ngay_le': 0.0,
            'ct_c_kythuatvien_c_ngay_thuong': 0.0,
            'ct_c_kythuatvien_c_ngay_le': 0.0,
            'ct_c_bientapvien_c_ngay_thuong': 0.0,
            'ct_c_bientapvien_c_ngay_le': 0.0,
            'ct_d_blv_btv_trong_gio': 0.0,
            'ct_d_blv_btv_ngoai_gio': 0.0,
            'total_ct': 0.0,
            'total_ct_a': 0.0,
            'total_ct_b': 0.0,
            'total_ct_c': 0.0,
            'total_ct_d': 0.0,
            'total_received': 0.0,
        }
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "OT_THETHAO"
        
        # Styles
        border = Border(
            left=Side(style="thin", color="9E9E9E"),
            right=Side(style="thin", color="9E9E9E"),
            top=Side(style="thin", color="9E9E9E"),
            bottom=Side(style="thin", color="9E9E9E"),
        )
        header_fill = PatternFill(start_color="FFFEC6", end_color="FFFEC6", fill_type="solid")
        title_font = Font(name="Times New Roman", size=16, bold=True)
        subtitle_font = Font(name="Times New Roman", size=14, bold=True)
        header_font = Font(name="Times New Roman", bold=True)
        bold_font = Font(name="Times New Roman", bold=True)
        body_font = Font(name="Times New Roman")
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        right = Alignment(horizontal="right", vertical="center")
        left = Alignment(horizontal="left", vertical="center")
        currency_fmt = "#,##0"
        
        def _set(cell, value=None, font=None, fill=None, align=None, num_format=None, border_on=True):
            if value is not None:
                cell.value = value
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if align:
                cell.alignment = align
            if num_format:
                cell.number_format = num_format
            if border_on:
                cell.border = border
        
        # Header info
        company = self.env.company
        ws.merge_cells("A1:F1")
        _set(ws["A1"], company.name or "", font=bold_font, align=left, border_on=False)
        ws.merge_cells("A2:F2")
        _set(ws["A2"], _("Địa chỉ: %s") % (company.street or ""), align=left, border_on=False)
        
        # Tiêu đề quốc gia
        ws.merge_cells("P1:AK1")
        _set(ws["P1"], _("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), font=bold_font, align=center, border_on=False)
        ws.merge_cells("P2:AK2")
        _set(ws["P2"], _("Độc lập - Tự do - Hạnh phúc"), font=bold_font, align=center, border_on=False)
        
        # Title
        payroll_period_str = ", ".join([p.name for p in self.payroll_period_ids]) if self.payroll_period_ids else ""
        ws.merge_cells("A4:AK4")
        _set(
            ws["A4"],
            (_("BẢNG THANH TOÁN LƯƠNG THỂ THAO %s NĂM %s") % (payroll_period_str, self.payroll_year)).upper(),
            font=title_font,
            align=center,
            border_on=False,
        )
        department_str = ", ".join([d.name for d in self.department_ids]) if self.department_ids else ""
        ws.merge_cells("A5:AK5")
        _set(ws["A5"], department_str, font=subtitle_font, align=center, border_on=False)
        
        start_row = 7
        
        # Headers - Level 1 (row 7)
        headers_lvl1 = [
            ("A", "A", "STT", 4),
            ("B", "B", "HỌ VÀ TÊN", 4),
            ("C", "H", "A. CHƯƠNG TRÌNH THỂ THAO TRỰC TIẾP", 1),
            ("I", "P", "B. CHƯƠNG TRÌNH BẢN TIN CUỐI TUẦN", 1),
            ("Q", "AB", "C. CHƯƠNG TRÌNH TRƯỚC, GIỮA VÀ SAU TRẬN ĐẤU", 1),
            ("AC", "AD", "D. CT TALK SHOW", 1),
            ("AE", "AE", "TỔNG CỘNG CT", 4),
            ("AF", "AF", "Thực nhận CT A", 4),
            ("AG", "AG", "Thực nhận CT B", 4),
            ("AH", "AH", "Thực nhận CT C", 4),
            ("AI", "AI", "CT Talk Show (D)", 4),
            ("AJ", "AJ", "TỔNG THỰC NHẬN", 4),
            ("AK", "AK", "TÀI KHOẢN VIETINBANK", 4),
        ]
        
        for col_start, col_end, label, rowspan in headers_lvl1:
            if rowspan == 1:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row}")
            else:
                ws.merge_cells(f"{col_start}{start_row}:{col_end}{start_row+rowspan-1}")
            cell = ws[f"{col_start}{start_row}"]
            _set(cell, label, font=header_font, fill=header_fill, align=center)
        
        # Headers - Level 2 (row 8)
        headers_lvl2 = [
            ("C", "F", "BLV", 1),
            ("G", "H", "KỸ THUẬT, THU DỰNG", 2),
            ("I", "J", "BIÊN TẬP VIÊN", 2),
            ("K", "L", "KỸ THUẬT VIÊN", 2),
            ("M", "N", "DẪN CHƯƠNG TRÌNH - MC", 2),
            ("O", "P", "QUAY PHIM", 2),
            ("Q", "R", "ĐẠO DIỄN", 2),
            ("S", "T", "TRỢ LÝ", 2),
            ("U", "V", "MC", 2),
            ("W", "X", "QUAY PHIM", 2),
            ("Y", "Z", "KỸ THUẬT VIÊN", 2),
            ("AA", "AB", "BIÊN TẬP VIÊN", 2),
            ("AC", "AD", "BLV, BTV", 2),
        ]
        
        for col_start, col_end, label, rowspan in headers_lvl2:
            if rowspan == 1:
                ws.merge_cells(f"{col_start}{start_row+1}:{col_end}{start_row+1}")
            else:
                ws.merge_cells(f"{col_start}{start_row+1}:{col_end}{start_row+rowspan}")
            cell = ws[f"{col_start}{start_row+1}"]
            _set(cell, label, font=header_font, fill=header_fill, align=center)
        
        # Headers - Level 3 (row 9)
        headers_lvl3 = [
            ("C", "D", "BÓNG ĐÁ", 1),
            ("E", "F", "CẦU LÔNG", 1),
        ]
        
        for col_start, col_end, label, rowspan in headers_lvl3:
            ws.merge_cells(f"{col_start}{start_row+2}:{col_end}{start_row+2}")
            cell = ws[f"{col_start}{start_row+2}"]
            _set(cell, label, font=header_font, fill=header_fill, align=center)
        
        # Headers - Level 4 (row 10) - Column headers
        col_headers = [
            "Ngày thường", "Ngày lễ",  # CT A - BLV Bóng đá
            "Ngày thường", "Ngày lễ",  # CT A - BLV Cầu lông
            "Ngày thường", "Ngày lễ",  # CT A - Kỹ thuật, thu dựng
            "Ngày thường", "Ngày lễ",  # CT B - Biên tập viên
            "Ngày thường", "Ngày lễ",  # CT B - Kỹ thuật viên
            "Ngày thường", "Ngày lễ",  # CT B - Dẫn chương trình
            "Ngày thường", "Ngày lễ",  # CT B - Quay phim
            "Ngày thường", "Ngày lễ",  # CT C - Đạo diễn
            "Ngày thường", "Ngày lễ",  # CT C - Trợ lý
            "Ngày thường", "Ngày lễ",  # CT C - MC
            "Ngày thường", "Ngày lễ",  # CT C - Quay phim
            "Ngày thường", "Ngày lễ",  # CT C - Kỹ thuật viên
            "Ngày thường", "Ngày lễ",  # CT C - Biên tập viên
            "Trong giờ", "Ngoài giờ",  # CT D - BLV, BTV
        ]
        
        col_idx = 3  # Start from column C
        for header in col_headers:
            cell = ws.cell(row=start_row+3, column=col_idx)
            _set(cell, header, font=header_font, fill=header_fill, align=center)
            col_idx += 1
        
        # Border cho toàn bộ vùng header (2 hàng, cột A–AL)
        for r in range(start_row, start_row + 4):
            for c in range(1, 34):  # A=1 → T=20
                ws.cell(row=r, column=c).border = border

        
        # Data rows
        data_start_row = start_row + 4
        row_num = data_start_row
        
        for emp_data in sorted_employees:
            row_data = {}
            ct_a_total = 0.0
            ct_b_total = 0.0
            ct_c_total = 0.0
            ct_d_total = 0.0
            
            for line in emp_data['lines']:
                prog_code = line.program_id.code if line.program_id else ''
                role_code = line.role_id.code if line.role_id else ''
                day_code = line.day_type_id.code if line.day_type_id else ''
                
                key = (prog_code, role_code, day_code)
                amount = line.amount if line.amount else (line.value * line.hourly_wage if line.value and line.hourly_wage else 0.0)
                row_data[key] = amount
                
                if prog_code == 'CT_A':
                    ct_a_total += amount
                elif prog_code == 'CT_B':
                    ct_b_total += amount
                elif prog_code == 'CT_C':
                    ct_c_total += amount
                elif prog_code == 'CT_D':
                    ct_d_total += amount
            
            employee = emp_data.get('employee')
            if not employee:
                continue
            
            # STT
            _set(ws.cell(row=row_num, column=1), row_num - data_start_row + 1, font=body_font, align=center)
            # Họ tên
            _set(ws.cell(row=row_num, column=2), employee.name or "", font=body_font, align=left)
            
            # CT A columns (6 columns)
            ct_a_blv_bongda_ngay_thuong = row_data.get(('CT_A', 'BLV_BONGDA', 'NGAY_THUONG'), 0) or 0.0
            ct_a_blv_bongda_ngay_le = row_data.get(('CT_A', 'BLV_BONGDA', 'NGAY_LE'), 0) or 0.0
            ct_a_blv_caulong_ngay_thuong = row_data.get(('CT_A', 'BLV_CAULONG', 'NGAY_THUONG'), 0) or 0.0
            ct_a_blv_caulong_ngay_le = row_data.get(('CT_A', 'BLV_CAULONG', 'NGAY_LE'), 0) or 0.0
            ct_a_kythuat_thu_dung_ngay_thuong = row_data.get(('CT_A', 'KYTHUAT_THU_DUNG', 'NGAY_THUONG'), 0) or 0.0
            ct_a_kythuat_thu_dung_ngay_le = row_data.get(('CT_A', 'KYTHUAT_THU_DUNG', 'NGAY_LE'), 0) or 0.0
            
            _set(ws.cell(row=row_num, column=3), ct_a_blv_bongda_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=4), ct_a_blv_bongda_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=5), ct_a_blv_caulong_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=6), ct_a_blv_caulong_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=7), ct_a_kythuat_thu_dung_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=8), ct_a_kythuat_thu_dung_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            
            totals['ct_a_blv_bongda_ngay_thuong'] += ct_a_blv_bongda_ngay_thuong
            totals['ct_a_blv_bongda_ngay_le'] += ct_a_blv_bongda_ngay_le
            totals['ct_a_blv_caulong_ngay_thuong'] += ct_a_blv_caulong_ngay_thuong
            totals['ct_a_blv_caulong_ngay_le'] += ct_a_blv_caulong_ngay_le
            totals['ct_a_kythuat_thu_dung_ngay_thuong'] += ct_a_kythuat_thu_dung_ngay_thuong
            totals['ct_a_kythuat_thu_dung_ngay_le'] += ct_a_kythuat_thu_dung_ngay_le
            
            # CT B columns (8 columns)
            ct_b_bientapvien_ngay_thuong = row_data.get(('CT_B', 'BIENTAPVIEN', 'NGAY_THUONG'), 0) or 0.0
            ct_b_bientapvien_ngay_le = row_data.get(('CT_B', 'BIENTAPVIEN', 'NGAY_LE'), 0) or 0.0
            ct_b_kythuatvien_ngay_thuong = row_data.get(('CT_B', 'KYTHUATVIEN', 'NGAY_THUONG'), 0) or 0.0
            ct_b_kythuatvien_ngay_le = row_data.get(('CT_B', 'KYTHUATVIEN', 'NGAY_LE'), 0) or 0.0
            ct_b_dan_chuongtrinh_ngay_thuong = row_data.get(('CT_B', 'DAN_CHUONGTRINH', 'NGAY_THUONG'), 0) or 0.0
            ct_b_dan_chuongtrinh_ngay_le = row_data.get(('CT_B', 'DAN_CHUONGTRINH', 'NGAY_LE'), 0) or 0.0
            ct_b_quay_phim_ngay_thuong = row_data.get(('CT_B', 'QUAY_PHIM', 'NGAY_THUONG'), 0) or 0.0
            ct_b_quay_phim_ngay_le = row_data.get(('CT_B', 'QUAY_PHIM', 'NGAY_LE'), 0) or 0.0
            
            _set(ws.cell(row=row_num, column=9), ct_b_bientapvien_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=10), ct_b_bientapvien_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=11), ct_b_kythuatvien_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=12), ct_b_kythuatvien_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=13), ct_b_dan_chuongtrinh_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=14), ct_b_dan_chuongtrinh_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=15), ct_b_quay_phim_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=16), ct_b_quay_phim_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            
            totals['ct_b_bientapvien_ngay_thuong'] += ct_b_bientapvien_ngay_thuong
            totals['ct_b_bientapvien_ngay_le'] += ct_b_bientapvien_ngay_le
            totals['ct_b_kythuatvien_ngay_thuong'] += ct_b_kythuatvien_ngay_thuong
            totals['ct_b_kythuatvien_ngay_le'] += ct_b_kythuatvien_ngay_le
            totals['ct_b_dan_chuongtrinh_ngay_thuong'] += ct_b_dan_chuongtrinh_ngay_thuong
            totals['ct_b_dan_chuongtrinh_ngay_le'] += ct_b_dan_chuongtrinh_ngay_le
            totals['ct_b_quay_phim_ngay_thuong'] += ct_b_quay_phim_ngay_thuong
            totals['ct_b_quay_phim_ngay_le'] += ct_b_quay_phim_ngay_le
            
            # CT C columns (12 columns)
            ct_c_dao_dien_ngay_thuong = row_data.get(('CT_C', 'DAO_DIEN', 'NGAY_THUONG'), 0) or 0.0
            ct_c_dao_dien_ngay_le = row_data.get(('CT_C', 'DAO_DIEN', 'NGAY_LE'), 0) or 0.0
            ct_c_tro_ly_ngay_thuong = row_data.get(('CT_C', 'TRO_LY', 'NGAY_THUONG'), 0) or 0.0
            ct_c_tro_ly_ngay_le = row_data.get(('CT_C', 'TRO_LY', 'NGAY_LE'), 0) or 0.0
            ct_c_mc_ngay_thuong = row_data.get(('CT_C', 'MC', 'NGAY_THUONG'), 0) or 0.0
            ct_c_mc_ngay_le = row_data.get(('CT_C', 'MC', 'NGAY_LE'), 0) or 0.0
            ct_c_quay_phim_c_ngay_thuong = row_data.get(('CT_C', 'QUAY_PHIM_C', 'NGAY_THUONG'), 0) or 0.0
            ct_c_quay_phim_c_ngay_le = row_data.get(('CT_C', 'QUAY_PHIM_C', 'NGAY_LE'), 0) or 0.0
            ct_c_kythuatvien_c_ngay_thuong = row_data.get(('CT_C', 'KYTHUATVIEN_C', 'NGAY_THUONG'), 0) or 0.0
            ct_c_kythuatvien_c_ngay_le = row_data.get(('CT_C', 'KYTHUATVIEN_C', 'NGAY_LE'), 0) or 0.0
            ct_c_bientapvien_c_ngay_thuong = row_data.get(('CT_C', 'BIENTAPVIEN_C', 'NGAY_THUONG'), 0) or 0.0
            ct_c_bientapvien_c_ngay_le = row_data.get(('CT_C', 'BIENTAPVIEN_C', 'NGAY_LE'), 0) or 0.0
            
            _set(ws.cell(row=row_num, column=17), ct_c_dao_dien_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=18), ct_c_dao_dien_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=19), ct_c_tro_ly_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=20), ct_c_tro_ly_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=21), ct_c_mc_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=22), ct_c_mc_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=23), ct_c_quay_phim_c_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=24), ct_c_quay_phim_c_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=25), ct_c_kythuatvien_c_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=26), ct_c_kythuatvien_c_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=27), ct_c_bientapvien_c_ngay_thuong, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=28), ct_c_bientapvien_c_ngay_le, font=body_font, align=right, num_format=currency_fmt)
            
            totals['ct_c_dao_dien_ngay_thuong'] += ct_c_dao_dien_ngay_thuong
            totals['ct_c_dao_dien_ngay_le'] += ct_c_dao_dien_ngay_le
            totals['ct_c_tro_ly_ngay_thuong'] += ct_c_tro_ly_ngay_thuong
            totals['ct_c_tro_ly_ngay_le'] += ct_c_tro_ly_ngay_le
            totals['ct_c_mc_ngay_thuong'] += ct_c_mc_ngay_thuong
            totals['ct_c_mc_ngay_le'] += ct_c_mc_ngay_le
            totals['ct_c_quay_phim_c_ngay_thuong'] += ct_c_quay_phim_c_ngay_thuong
            totals['ct_c_quay_phim_c_ngay_le'] += ct_c_quay_phim_c_ngay_le
            totals['ct_c_kythuatvien_c_ngay_thuong'] += ct_c_kythuatvien_c_ngay_thuong
            totals['ct_c_kythuatvien_c_ngay_le'] += ct_c_kythuatvien_c_ngay_le
            totals['ct_c_bientapvien_c_ngay_thuong'] += ct_c_bientapvien_c_ngay_thuong
            totals['ct_c_bientapvien_c_ngay_le'] += ct_c_bientapvien_c_ngay_le
            
            # CT D columns (2 columns)
            ct_d_blv_btv_trong_gio = row_data.get(('CT_D', 'BLV_BTV', 'TRONG_GIO'), 0) or 0.0
            ct_d_blv_btv_ngoai_gio = row_data.get(('CT_D', 'BLV_BTV', 'NGOAI_GIO'), 0) or 0.0
            
            _set(ws.cell(row=row_num, column=29), ct_d_blv_btv_trong_gio, font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=30), ct_d_blv_btv_ngoai_gio, font=body_font, align=right, num_format=currency_fmt)
            
            totals['ct_d_blv_btv_trong_gio'] += ct_d_blv_btv_trong_gio
            totals['ct_d_blv_btv_ngoai_gio'] += ct_d_blv_btv_ngoai_gio
            
            # Total columns
            _set(ws.cell(row=row_num, column=31), emp_data['total'], font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=32), ct_a_total if ct_a_total > 0 else "", font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=33), ct_b_total if ct_b_total > 0 else "", font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=34), ct_c_total if ct_c_total > 0 else "", font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=35), ct_d_total if ct_d_total > 0 else "", font=body_font, align=right, num_format=currency_fmt)
            _set(ws.cell(row=row_num, column=36), emp_data['total'], font=body_font, align=right, num_format=currency_fmt)
            
            # Bank account
            bank_acc = ''
            if employee and hasattr(employee, 'bank_account_id') and employee.bank_account_id:
                bank_acc = employee.bank_account_id.acc_number or ''
            _set(ws.cell(row=row_num, column=37), bank_acc, font=body_font, align=left)
            
            totals['total_ct'] += emp_data['total']
            totals['total_ct_a'] += ct_a_total
            totals['total_ct_b'] += ct_b_total
            totals['total_ct_c'] += ct_c_total
            totals['total_ct_d'] += ct_d_total
            totals['total_received'] += emp_data['total']
            
            row_num += 1
        
        # Total row
        total_row = row_num
        _set(ws.cell(row=total_row, column=1), "TỔNG", font=bold_font, fill=header_fill, align=center)
        ws.merge_cells(f"A{total_row}:B{total_row}")
        
        # Total values
        total_values = [
            totals['ct_a_blv_bongda_ngay_thuong'],
            totals['ct_a_blv_bongda_ngay_le'],
            totals['ct_a_blv_caulong_ngay_thuong'],
            totals['ct_a_blv_caulong_ngay_le'],
            totals['ct_a_kythuat_thu_dung_ngay_thuong'],
            totals['ct_a_kythuat_thu_dung_ngay_le'],
            totals['ct_b_bientapvien_ngay_thuong'],
            totals['ct_b_bientapvien_ngay_le'],
            totals['ct_b_kythuatvien_ngay_thuong'],
            totals['ct_b_kythuatvien_ngay_le'],
            totals['ct_b_dan_chuongtrinh_ngay_thuong'],
            totals['ct_b_dan_chuongtrinh_ngay_le'],
            totals['ct_b_quay_phim_ngay_thuong'],
            totals['ct_b_quay_phim_ngay_le'],
            totals['ct_c_dao_dien_ngay_thuong'],
            totals['ct_c_dao_dien_ngay_le'],
            totals['ct_c_tro_ly_ngay_thuong'],
            totals['ct_c_tro_ly_ngay_le'],
            totals['ct_c_mc_ngay_thuong'],
            totals['ct_c_mc_ngay_le'],
            totals['ct_c_quay_phim_c_ngay_thuong'],
            totals['ct_c_quay_phim_c_ngay_le'],
            totals['ct_c_kythuatvien_c_ngay_thuong'],
            totals['ct_c_kythuatvien_c_ngay_le'],
            totals['ct_c_bientapvien_c_ngay_thuong'],
            totals['ct_c_bientapvien_c_ngay_le'],
            totals['ct_d_blv_btv_trong_gio'],
            totals['ct_d_blv_btv_ngoai_gio'],
            totals['total_ct'],
            totals['total_ct_a'] if totals['total_ct_a'] > 0 else "",
            totals['total_ct_b'] if totals['total_ct_b'] > 0 else "",
            totals['total_ct_c'] if totals['total_ct_c'] > 0 else "",
            totals['total_ct_d'] if totals['total_ct_d'] > 0 else "",
            totals['total_received'],
        ]
        
        for idx, val in enumerate(total_values):
            _set(ws.cell(row=total_row, column=3+idx), val, font=bold_font, fill=header_fill, align=right, num_format=currency_fmt)
        
        # Set column widths
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 25
        for col in range(3, 38):
            ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 12
        
        # Save to BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Create attachment
        import base64
        filename = f"BANG_THANH_TOAN_THE_THAO_{self.payroll_year}_{self.name.replace('/', '_')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }


class HrOvertimeDepartmentBatchLine(models.Model):
    _name = "hr.overtime.department.batch.line"
    _description = "Chi tiết nhân viên - Bảng ngoài giờ, trực"
    _order = "id"

    batch_id = fields.Many2one("hr.overtime.department.batch", string="Bảng ngoài giờ", required=True, ondelete="cascade")
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', related='batch_id.currency_id', readonly=True)
    employee_id = fields.Many2one("hr.employee", string="Họ và tên", required=True)
    job_id = fields.Many2one("hr.job", string="Chức vụ", compute="_compute_job_id", store=True, readonly=False)
    ot_category_detail_id = fields.Many2one(
        "xxbrc.category.detail",
        string="Loại OT",
        required=True,
        domain="[('category_id.code', '=', category_code)]",
    )
    ot_value = fields.Float(related="ot_category_detail_id.value", string="Định mức", store=True, readonly=True)
    total_salary = fields.Monetary(string="Tổng lương", currency_field='currency_id', compute="_compute_total_salary", store=True)
    category_code = fields.Char(compute="_compute_category_code", store=False)
    value = fields.Float(string="Giá trị", required=True, default=0.0)
    hourly_wage = fields.Monetary(string="Lương giờ", currency_field='currency_id', compute="_compute_hourly_wage", store=True)
    amount = fields.Monetary(string="Thành tiền", currency_field='currency_id', compute="_compute_amount", store=True)
    
    @api.depends("employee_id")
    def _compute_job_id(self):
        for rec in self:
            if rec.employee_id and rec.employee_id.job_id:
                rec.job_id = rec.employee_id.job_id.id
    
    @api.depends("batch_id.calc_type")
    def _compute_category_code(self):
        for rec in self:
            if rec.batch_id and rec.batch_id.calc_type == "he_so_m":
                rec.category_code = "LIST_OT_M"
            elif rec.batch_id and rec.batch_id.calc_type == "he_so_phim":
                rec.category_code = "LIST_OT_PHIM"
            else:
                rec.category_code = "LIST_LUONG_KHOAN_CA"
    
    @api.depends("employee_id", "batch_id.payroll_period_ids", "batch_id.payroll_year")
    def _compute_total_salary(self):
        for rec in self:
            if not rec.employee_id or not rec.batch_id:
                rec.total_salary = 0.0
                continue
            
            payroll_period = rec.batch_id.payroll_period_ids[0].code if rec.batch_id.payroll_period_ids else "01"
            salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(
                payroll_period,
                rec.batch_id.payroll_year,
                [rec.employee_id.id]
            )
            productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(
                payroll_period,
                rec.batch_id.payroll_year,
                [rec.employee_id.id]
            )
            rec.total_salary = (salary_tc_map.get(rec.employee_id.id, 0.0) or 0.0) + (
                productivity_map.get(rec.employee_id.id, 0.0) or 0.0
            )
    
    @api.depends("employee_id", "batch_id.payroll_period_ids", "batch_id.payroll_year", "batch_id.calc_type", "ot_category_detail_id")
    def _compute_hourly_wage(self):
        for rec in self:
            if not rec.employee_id or not rec.batch_id:
                rec.hourly_wage = 0.0
                continue
            
            # Nếu là he_so_phim, lấy định mức từ loại OT (value từ category detail)
            if rec.batch_id.calc_type == "he_so_phim":
                if rec.ot_category_detail_id and rec.ot_category_detail_id.value:
                    rec.hourly_wage = rec.ot_category_detail_id.value
                else:
                    # Fallback nếu không có value
                    code = rec.ot_category_detail_id.code if rec.ot_category_detail_id else ""
                    if code == "to_truong":
                        rec.hourly_wage = 200000.0  # Định mức Tổ trưởng
                    elif code == "to_vien":
                        rec.hourly_wage = 800000.0  # Định mức Tổ viên
                    else:
                        rec.hourly_wage = 0.0
            # Nếu là he_so_m (ngoài giờ), tính từ tổng lương thực tế
            elif rec.batch_id.calc_type == "he_so_m":
                payroll_period = rec.batch_id.payroll_period_ids[0].code if rec.batch_id.payroll_period_ids else "01"
                salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(
                    payroll_period,
                    rec.batch_id.payroll_year,
                    [rec.employee_id.id]
                )
                productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(
                    payroll_period,
                    rec.batch_id.payroll_year,
                    [rec.employee_id.id]
                )
                total_salary = (salary_tc_map.get(rec.employee_id.id, 0.0) or 0.0) + (
                    productivity_map.get(rec.employee_id.id, 0.0) or 0.0
                )
                rec.hourly_wage = total_salary / 176.0 if total_salary else 0.0
            else:
                # Tính lương giờ từ hợp đồng (cho he_so_gio)
                contract = self.env["hr.contract"].search([
                    ("employee_id", "=", rec.employee_id.id),
                    ("state", "in", ["open", "active"]),
                ], limit=1, order="date_start desc")
                if contract:
                    hourly = getattr(contract, "hourly_wage", False)
                    rec.hourly_wage = hourly or (contract.wage / 176.0 if contract.wage else 0.0)
                else:
                    rec.hourly_wage = 0.0
    
    @api.depends("value", "hourly_wage", "ot_category_detail_id", "batch_id.calc_type", "employee_id", "batch_id.payroll_period_ids", "batch_id.payroll_year")
    def _compute_amount(self):
        for rec in self:
            if not rec.value:
                rec.amount = 0.0
                continue
            
            # Nếu là he_so_phim (theo bộ phim), tính theo công thức: Số tập phim * Định mức
            if rec.batch_id and rec.batch_id.calc_type == "he_so_phim":
                # Công thức: value (số tập phim) * hourly_wage (định mức)
                rec.amount = rec.value * rec.hourly_wage if rec.hourly_wage else 0.0
            # Nếu là he_so_m (ngoài giờ), tính theo công thức: Tổng lương / 176 * số giờ * hệ số M
            elif rec.batch_id and rec.batch_id.calc_type == "he_so_m":
                # Lấy tổng lương
                payroll_period = rec.batch_id.payroll_period_ids[0].code if rec.batch_id.payroll_period_ids else "01"
                salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(
                    payroll_period,
                    rec.batch_id.payroll_year,
                    [rec.employee_id.id]
                )
                productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(
                    payroll_period,
                    rec.batch_id.payroll_year,
                    [rec.employee_id.id]
                )
                total_salary = (salary_tc_map.get(rec.employee_id.id, 0.0) or 0.0) + (
                    productivity_map.get(rec.employee_id.id, 0.0) or 0.0
                )
                
                # Xác định hệ số M từ code
                code = rec.ot_category_detail_id.code if rec.ot_category_detail_id else ""
                if code.startswith("OT_NT"):
                    m_factor = 1.5  # M1
                elif code.startswith("OT_NN"):
                    m_factor = 2.0  # M2
                elif code == "OT_LE":
                    m_factor = 3.0  # M3
                else:
                    # Fallback: dùng value từ category nếu có, hoặc mặc định 1.5
                    m_factor = rec.ot_category_detail_id.value if rec.ot_category_detail_id and rec.ot_category_detail_id.value else 1.5
                
                # Công thức: (Tổng lương / 176) * số giờ * hệ số M
                base_hourly = total_salary / 176.0 if total_salary else 0.0
                rec.amount = rec.value * base_hourly * m_factor
            else:
                # Cho he_so_gio (ca trực)
                code = rec.ot_category_detail_id.code if rec.ot_category_detail_id else ""
                
                # Đặc biệt: OT_LE (Ngày lễ) dùng công thức: Tổng lương * hệ số M * số giờ / 176
                payroll_period = rec.batch_id.payroll_period_ids[0].code if rec.batch_id.payroll_period_ids else "01"
                if code == "OT_LE" and rec.employee_id and rec.batch_id and payroll_period and rec.batch_id.payroll_year:
                    # Lấy tổng lương
                    salary_tc_map = self.env["hr.overtime"]._get_salary_tc_map(
                        payroll_period,
                        rec.batch_id.payroll_year,
                        [rec.employee_id.id]
                    )
                    productivity_map = self.env["hr.overtime"]._get_productivity_allowance_map(
                        payroll_period,
                        rec.batch_id.payroll_year,
                        [rec.employee_id.id]
                    )
                    total_salary = (salary_tc_map.get(rec.employee_id.id, 0.0) or 0.0) + (
                        productivity_map.get(rec.employee_id.id, 0.0) or 0.0
                    )
                    # Hệ số M cho ngày lễ = 3.0
                    m_factor = 3.0
                    # Công thức: Tổng lương * hệ số M * số giờ / 176
                    rec.amount = (total_salary * m_factor * rec.value) / 176.0 if total_salary else 0.0
                else:
                    # Các loại OT khác: Định mức / số giờ ca * số giờ OT
                    dinh_muc = rec.ot_category_detail_id.value if rec.ot_category_detail_id and rec.ot_category_detail_id.value else 0.0
                    
                    if code and dinh_muc > 0:
                        # Xác định số giờ ca từ code
                        if code == "OT_NT_CA1" or code == "OT_NN_CA1":
                            hours_per_shift = 5.0
                        elif code == "OT_NT_CA2_95" or code == "OT_NN_CA2_95":
                            hours_per_shift = 9.5
                        elif code == "OT_NT_CA2_145" or code == "OT_NN_CA2_145":
                            hours_per_shift = 14.5
                        else:
                            # Fallback: dùng 5 giờ nếu không xác định được
                            hours_per_shift = 5.0
                        
                        # Công thức: Định mức / số giờ ca * số giờ OT
                        rec.amount = (dinh_muc / hours_per_shift) * rec.value if hours_per_shift > 0 else 0.0
                    else:
                        # Fallback: dùng hourly_wage nếu không có định mức
                        rec.amount = rec.value * rec.hourly_wage if rec.hourly_wage else 0.0


class HrOvertimeDepartmentBatchLineSport(models.Model):
    _name = "hr.overtime.department.batch.line.sport"
    _description = "Chi tiết nhân viên - Bảng ngoài giờ, trực cho phòng ban (Thể thao)"
    _order = "id"

    batch_id = fields.Many2one("hr.overtime.department.batch", string="Bảng ngoài giờ", required=True, ondelete="cascade")
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', related='batch_id.currency_id', readonly=True)
    employee_id = fields.Many2one("hr.employee", string="Họ và tên", required=True)
    job_id = fields.Many2one("hr.job", string="Chức vụ", compute="_compute_job_id", store=True, readonly=False)

    # Các field cho phòng thể thao
    program_id = fields.Many2one(
        "xxbrc.category.detail",
        string="Chương trình",
        required=True,
        domain="[('category_id.code', '=', 'LIST_OT_CHUONGTRINH')]",
    )
    role_id = fields.Many2one(
        "xxbrc.category.detail",
        string="Vai trò",
        required=True,
        domain="[('category_id.code', '=', role_category_code)]",
    )
    role_category_code = fields.Char(compute="_compute_role_category_code", store=False)

    day_type_id = fields.Many2one(
        "xxbrc.category.detail",
        string="Loại ngày",
        required=True,
        domain="[('category_id.code', '=', 'LIST_OT_LOAI_NGAY')]",
    )

    value = fields.Float(string="Giá trị", required=True, default=1.0)
    hourly_wage = fields.Monetary(string="Lương ngày", currency_field='currency_id', compute="_compute_hourly_wage", store=True)
    amount = fields.Monetary(string="Thành tiền", currency_field='currency_id', compute="_compute_amount", store=True)

    @api.depends("employee_id")
    def _compute_job_id(self):
        for rec in self:
            if rec.employee_id and rec.employee_id.job_id:
                rec.job_id = rec.employee_id.job_id.id

    @api.depends("program_id")
    def _compute_role_category_code(self):
        for rec in self:
            if rec.program_id:
                if rec.program_id.code == "CT_A":
                    rec.role_category_code = "LIST_OT_VAITRO_CT_A"
                elif rec.program_id.code == "CT_B":
                    rec.role_category_code = "LIST_OT_VAITRO_CT_B"
                elif rec.program_id.code == "CT_C":
                    rec.role_category_code = "LIST_OT_VAITRO_CT_C"
                elif rec.program_id.code == "CT_D":
                    rec.role_category_code = "LIST_OT_VAITRO_CT_D"
                else:
                    rec.role_category_code = ""
            else:
                rec.role_category_code = ""

    @api.depends("program_id", "role_id", "day_type_id")
    def _compute_hourly_wage(self):
        for rec in self:
            if not rec.program_id or not rec.role_id or not rec.day_type_id:
                rec.hourly_wage = 0.0
                continue

            program_code = rec.program_id.code
            role_code = rec.role_id.code
            day_type_code = rec.day_type_id.code

            # Mapping lương theo yêu cầu
            wage_mapping = {
                # CT A
                ("CT_A", "BLV_BONGDA", "NGAY_THUONG"): 350000,
                ("CT_A", "BLV_BONGDA", "NGAY_LE"): 480000,
                ("CT_A", "BLV_CAULONG", "NGAY_THUONG"): 300000,
                ("CT_A", "BLV_CAULONG", "NGAY_LE"): 430000,
                ("CT_A", "KYTHUAT_THU_DUNG", "NGAY_THUONG"): 350000,
                ("CT_A", "KYTHUAT_THU_DUNG", "NGAY_LE"): 480000,

                # CT B
                ("CT_B", "BIENTAPVIEN", "NGAY_THUONG"): 200000,
                ("CT_B", "BIENTAPVIEN", "NGAY_LE"): 330000,
                ("CT_B", "KYTHUATVIEN", "NGAY_THUONG"): 150000,
                ("CT_B", "KYTHUATVIEN", "NGAY_LE"): 280000,
                ("CT_B", "DAN_CHUONGTRINH", "NGAY_THUONG"): 150000,
                ("CT_B", "DAN_CHUONGTRINH", "NGAY_LE"): 280000,
                ("CT_B", "QUAY_PHIM", "NGAY_THUONG"): 250000,
                ("CT_B", "QUAY_PHIM", "NGAY_LE"): 380000,

                # CT C
                ("CT_C", "DAO_DIEN", "NGAY_THUONG"): 350000,
                ("CT_C", "DAO_DIEN", "NGAY_LE"): 480000,
                ("CT_C", "TRO_LY", "NGAY_THUONG"): 200000,
                ("CT_C", "TRO_LY", "NGAY_LE"): 330000,
                ("CT_C", "MC", "NGAY_THUONG"): 250000,
                ("CT_C", "MC", "NGAY_LE"): 380000,
                ("CT_C", "QUAY_PHIM_C", "NGAY_THUONG"): 250000,
                ("CT_C", "QUAY_PHIM_C", "NGAY_LE"): 380000,
                ("CT_C", "KYTHUATVIEN_C", "NGAY_THUONG"): 200000,
                ("CT_C", "KYTHUATVIEN_C", "NGAY_LE"): 330000,
                ("CT_C", "BIENTAPVIEN_C", "NGAY_THUONG"): 200000,
                ("CT_C", "BIENTAPVIEN_C", "NGAY_LE"): 330000,

                # CT D
                ("CT_D", "BLV_BTV", "TRONG_GIO"): 1000000,
                ("CT_D", "BLV_BTV", "NGOAI_GIO"): 1100000,
            }

            key = (program_code, role_code, day_type_code)
            rec.hourly_wage = wage_mapping.get(key, 0.0)

    @api.depends("value", "hourly_wage")
    def _compute_amount(self):
        for rec in self:
            rec.amount = rec.value * rec.hourly_wage

