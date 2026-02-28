import base64
import io

from odoo import api, fields, models


class OtSummaryWizard(models.TransientModel):
    _name = "ot.summary.wizard"
    _description = "Bảng lương khoán (Preview)"
    _rec_name = "display_name"

    display_name = fields.Char(
        compute="_compute_display_name",
        store=True,
    )

    @api.depends("payroll_period", "payroll_year", "department_id")
    def _compute_display_name(self):
        period_dict = dict(self._fields["payroll_period"].selection)
        for rec in self:
            if not rec.payroll_period or not rec.payroll_year:
                rec.display_name = "Bảng thanh toán"
                continue
            period_name = period_dict.get(rec.payroll_period, rec.payroll_period)
            dept_name = rec.department_id.name if rec.department_id else "Tất cả phòng ban"
            rec.display_name = f"Bảng thanh toán - {period_name}/{rec.payroll_year} - {dept_name}"

    payroll_period = fields.Selection(
        [
            ("01", "Tháng 1"),
            ("02", "Tháng 2"),
            ("03", "Tháng 3"),
            ("04", "Tháng 4"),
            ("05", "Tháng 5"),
            ("06", "Tháng 6"),
            ("07", "Tháng 7"),
            ("08", "Tháng 8"),
            ("09", "Tháng 9"),
            ("10", "Tháng 10"),
            ("11", "Tháng 11"),
            ("12", "Tháng 12"),
        ],
        string="Kỳ OT",
        required=True,
        default=lambda self: self.env.context.get("default_payroll_period")
        or str(fields.Date.context_today(self).month).zfill(2),
    )
    payroll_year = fields.Integer(
        string="Năm",
        required=True,
        default=lambda self: fields.Date.context_today(self).year,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Phòng ban",
        domain="[('overtime_calc_type', '=', 'he_so_gio')]",
    )
    summary_html = fields.Html(string="Bảng lương khoán", sanitize=False, compute="_compute_summary_html")
    file = fields.Binary(string="File Excel", readonly=True)
    filename = fields.Char(string="Tên file", readonly=True)

    # ------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------
    def _merge_dataset_by_employee(self, dataset):
        """Gộp lại theo nhân viên (phòng trường hợp có trùng lặp từ domain)."""
        if not dataset:
            return dataset
        sum_fields = [
            "hours_nt_ca1",
            "hours_nt_ca2_95",
            "hours_nt_ca2_145",
            "hours_nn_ca1",
            "hours_nn_ca2_95",
            "hours_nn_ca2_145",
            "hours_le",
            "total_hours",
            "salary_ot",
            "productivity_allowance",
            "total_salary",
            "amount_nt_only",
            "amount_nn_only",
            "amount_le_only",
            "total_received",
        ]
        merged = {}
        for item in dataset:
            key = item["employee"].id
            if key not in merged:
                merged[key] = item.copy()
            else:
                for f in sum_fields:
                    merged[key][f] += item.get(f, 0.0)
        return list(merged.values())

    def _build_html(self, dataset):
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
        </style>
        <table class="ot-table">
          <tr>
            <th class="ot-stt" rowspan="3">STT</th>
            <th class="ot-name" rowspan="3">HỌ VÀ TÊN</th>
            <th colspan="7">CÔNG LÀM THÊM</th>
            <th class="ot-hour" rowspan="3">TỔNG GIỜ</th>
            <th class="ot-money" rowspan="3">LƯƠNG TC</th>
            <th class="ot-money" rowspan="3">PHỤ CẤP NĂNG SUẤT</th>
            <th class="ot-money" rowspan="3">TỔNG LƯƠNG</th>
            <th class="ot-hour" rowspan="3">K</th>
            <th class="ot-hour" rowspan="3">TỶ LỆ HOÀN THÀNH</th>
            <th class="ot-hour" rowspan="3">M</th>
            <th class="ot-money" rowspan="3">Ca 1  Mức khoán ngày thường (5 giờ/ buổi)</th>
            <th class="ot-money" rowspan="3">Ca 1  Mức khoán ngày nghỉ (5 giờ/ buổi)</th>
            <th class="ot-money" rowspan="3">Ca 2  Mức khoán ngày thường (9,5 giờ/ buổi)</th>
            <th class="ot-money" rowspan="3">Ca 2  Mức khoán ngày thường (14,5 giờ/ buổi)</th>
            <th class="ot-money" rowspan="3">Ca 2  Mức khoán ngày nghỉ (9,5 giờ/ buổi)</th>
            <th class="ot-money" rowspan="3">Ca 2  Mức khoán ngày nghỉ (14,5 giờ/ buổi)</th>
            <th colspan="3">LƯƠNG KHOÁN THỰC NHẬN</th>
            <th class="ot-money" rowspan="3">TỔNG THỰC NHẬN</th>
            <th class="ot-long" rowspan="3">SỐ TK VIETIN BANK</th>
            <th class="ot-hour" rowspan="3">GHI CHÚ</th>
          </tr>
          <tr>
            <th colspan="3">Ngày thường</th>
            <th colspan="3">Ngày nghỉ</th>
            <th rowspan="2" class="ot-hour">Ngày lễ</th>
            
            <th rowspan="2" class="ot-money">Ngày thường</th>
            <th rowspan="2" class="ot-money">Ngày nghỉ</th>
            <th rowspan="2" class="ot-money">Ngày lễ</th>
          </tr>
          <tr>
            <th class="ot-hour">Ca 1 (5g)</th>
            <th class="ot-hour">Ca 2 (9,5g)</th>
            <th class="ot-hour">Ca 2 (14,5g)</th>
            <th class="ot-hour">Ca 1 (5g)</th>
            <th class="ot-hour">Ca 2 (9,5g)</th>
            <th class="ot-hour">Ca 2 (14,5g)</th>
          </tr>
        """
        rows_html = ""
        totals = [0.0] * 24
        for idx, item in enumerate(dataset, start=1):
            vals = [
                item["hours_nt_ca1"],
                item["hours_nt_ca2_95"],
                item["hours_nt_ca2_145"],
                item["hours_nn_ca1"],
                item["hours_nn_ca2_95"],
                item["hours_nn_ca2_145"],
                item["hours_le"],
                item["total_hours"],
                item["salary_ot"],
                item["productivity_allowance"],
                item["total_salary"],
                item["k_factor"],
                item["completion_rate"],
                item["m_factor"],
                rate_values["nt_ca1"],
                rate_values["nn_ca1"],
                rate_values["nt_ca2_95"],
                rate_values["nt_ca2_145"],
                rate_values["nn_ca2_95"],
                rate_values["nn_ca2_145"],
                item["amount_nt_only"],
                item["amount_nn_only"],
                item["amount_le_only"],
                item["total_received"],
            ]
            for i, v in enumerate(vals):
                if isinstance(v, (int, float)):
                    totals[i] += v
            rows_html += f"""
            <tr>
              <td class="ot-center">{idx}</td>
              <td>{item['employee'].name or ''}</td>
              <td class="ot-center">{item['hours_nt_ca1']}</td>
              <td class="ot-center">{item['hours_nt_ca2_95']}</td>
              <td class="ot-center">{item['hours_nt_ca2_145']}</td>
              <td class="ot-center">{item['hours_nn_ca1']}</td>
              <td class="ot-center">{item['hours_nn_ca2_95']}</td>
              <td class="ot-center">{item['hours_nn_ca2_145']}</td>
              <td class="ot-center">{item['hours_le']}</td>
              <td class="ot-center">{item['total_hours']}</td>
              <td class="ot-right">{int(item['salary_ot']):,}</td>
              <td class="ot-right">{int(item['productivity_allowance']):,}</td>
              <td class="ot-right">{int(item['total_salary']):,}</td>
              <td class="ot-center">{item['k_factor']}</td>
              <td class="ot-center">{item['completion_rate']}</td>
              <td class="ot-center">{item['m_factor']}</td>
              <td class="ot-right">{rate_values['nt_ca1']:,}</td>
              <td class="ot-right">{rate_values['nn_ca1']:,}</td>
              <td class="ot-right">{rate_values['nt_ca2_95']:,}</td>
              <td class="ot-right">{rate_values['nt_ca2_145']:,}</td>
              <td class="ot-right">{rate_values['nn_ca2_95']:,}</td>
              <td class="ot-right">{rate_values['nn_ca2_145']:,}</td>
              <td class="ot-right">{int(item['amount_nt_only']):,}</td>
              <td class="ot-right">{int(item['amount_nn_only']):,}</td>
              <td class="ot-right">{int(item['amount_le_only']):,}</td>
              <td class="ot-right">{int(item['total_received']):,}</td>
              <td>{getattr(item['employee'].bank_account_id, 'acc_number', '') or ''}</td>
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

    @api.depends("payroll_period", "payroll_year", "department_id")
    def _compute_summary_html(self):
        for wizard in self:
            dataset, _ = wizard.env["hr.overtime"]._aggregate_preview(
                wizard.payroll_period,
                wizard.payroll_year,
                wizard.department_id.id if wizard.department_id else False,
            )
            dataset = wizard._merge_dataset_by_employee(dataset)
            wizard.summary_html = wizard._build_html(dataset)

    def action_refresh(self):
        # Force recompute
        self._compute_summary_html()
        return {
            "type": "ir.actions.act_window",
            "name": "Bảng thanh toán lương khoán trực",
            "res_model": "ot.summary.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "new",
        }

    def action_export_excel(self):
        """Xuất Excel từ bảng lương khoán preview."""
        self.ensure_one()
        # Lấy dataset từ _aggregate_preview (giống như trong _compute_summary_html)
        dataset, _ = self.env["hr.overtime"]._aggregate_preview(
            self.payroll_period,
            self.payroll_year,
            self.department_id.id if self.department_id else False,
        )
        dataset = self._merge_dataset_by_employee(dataset)
        
        # Tái sử dụng logic xuất Excel từ export_ot_wizard
        # Tạo export_wizard tạm để sử dụng _build_workbook
        export_wizard = self.env["export.ot.wizard"].create({
            "payroll_period": self.payroll_period,
            "payroll_year": self.payroll_year,
            "department_id": self.department_id.id if self.department_id else False,
        })
        filename = f"Bang_thanh_toan_luong_khoan_truc_{self.payroll_period}_{self.payroll_year}.xlsx"
        # Gọi _build_workbook và lấy file binary
        export_wizard._build_workbook(dataset, filename)
        # Copy file và filename sang wizard hiện tại
        self.write({
            "file": export_wizard.file,
            "filename": export_wizard.filename,
        })
        # Xóa export_wizard tạm
        export_wizard.unlink()
        # Trả về action window để hiển thị form với file đã tải
        return {
            "type": "ir.actions.act_window",
            "name": "Bảng thanh toán lương khoán trực",
            "res_model": "ot.summary.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }

    def action_download(self):
        """Tải file Excel đã xuất."""
        return {"type": "ir.actions.act_window_close"}

