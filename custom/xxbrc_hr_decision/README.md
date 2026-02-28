Module Quản lý các quyết định liên quan nhân sự và phòng ban
- Tạo chức năng thêm mới Quyết định: form bao gồm:
    + Mã phiếu quy tắc: QD-yyyy-số tăng dần (00001)
    + số quyết định: nhập text
    + Trích yếu
    + Loại quyết định
    + Công ty
    + Phạm vi áp dụng: (Cá nhân hoặc Tập thể)
    + Cá nhân hoặc tập thể (tùy theo lựa chọn bên trên): lựa chọn multi
    + Bản scan quyết định đã ký
    + Phụ lục đính kèm
    + Ngày ký
- Danh sách quyết định
    + Mã phiếu
    + Số quyết định
    + Ngày quyết định
    + Loại quyết định
    + Trích yếu
    + Trạng thái

## Tùy chỉnh bổ sung

### 1. Vị trí công việc (hr.job)
- Thêm field **Thứ tự** (Sequence) vào form view
- Hiển thị ngay trên tiêu đề form để dễ chỉnh sửa
- List view có sẵn drag & drop để sắp xếp
- Dropdown tự động sắp xếp theo sequence

### 2. Loại hợp đồng (hr.contract.type)
- Thêm field **Thứ tự** (Sequence) vào form view
- Hiển thị ở đầu form
- List view có sẵn drag & drop để sắp xếp
- Dropdown tự động sắp xếp theo sequence

**Cách sử dụng:**
1. Vào Nhân sự > Cấu hình > Recruitment > Job Positions (hoặc Employment Types)
2. Mở form view của một record
3. Nhập số thứ tự mong muốn vào field "Thứ tự" hoặc "Sequence"
4. Hoặc sử dụng drag & drop (☰) trong list view
