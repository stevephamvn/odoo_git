# HR & Payroll Quick Access (Enterprise Dashboard) - Odoo 18

## Mục đích
Tạo một **dashboard kiểu enterprise** (backend) để truy cập nhanh các menu quan trọng của **Nhân sự** và **Tiền lương**.

## Cài đặt
1. Copy thư mục `hr_payroll_quick_access` vào `custom_addons`.
2. Update Apps List.
3. Install module: **HR & Payroll Quick Access (Enterprise Dashboard)**.

## Sử dụng
- Vào menu: **Nhân sự → HR & Payroll Dashboard**

## Tuỳ chỉnh menu đích
Module mở menu bằng **XMLID** (an toàn khi khác DB). Nếu hệ thống bạn custom khác XMLID, sửa trong:
- `static/src/js/hr_payroll_dashboard.js` (mảng `CARDS`)

Ví dụ:
- `menu_xmlid: "hr.menu_hr_employee"`

Bật **Developer Mode** → Settings → Technical → User Interface → Menu Items để kiểm tra XMLID.
