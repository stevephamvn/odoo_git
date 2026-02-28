bảng gốc:   hr_attendance : dữ liệu giờ ra giờ lấy tính lương
custom:     hr_monthly_attendance : phiếu chấm công
custom:     hr_monthly_attendance_grid : lưới chấm công
bảng gốc:   hr_leave: nghỉ phép


Case 1: chưa có phiếu bảng công của tháng
+ Vào menu Bảng chấm công tháng -> Chọn nút "Mới" để tạo mới phiếu bảng công tháng (tạo 1 bản ghi mới trên bảng hr_monthly_attendance)
    - Chọn tháng và năm
    - Chọn công ty (mặc định là công ty đang đăng nhập)
    - Chọn phòng ban (mặc định là phòng ban đang đăng nhập)
    - Chọn icon Lưu thủ công -> sẽ tạo bản ghi mới trên bảng hr_monthly_attendance -> trạng thái là Nháp
    - Nhấn nút "Bảng công tháng" mở ra lưới chấm công hiển thị theo dạng tháng 
        + Nhấn nút "Khởi tạo dữ liệu tự động" để tạo dữ liệu nhân viên vào lưới chấm công (nếu bảng hr_attendance có dữ liệu thì sẽ chạy đồng bộ dữ liệu về hr_monthly_attendance_grid để load lên lưới, nếu chưa có dữ liệu từ hr_attendance thì để sẽ tự tạo dữ liệu vào bảng hr_monthly_attendance_grid với đầy đủ danh sách nhân viên thuộc phòng ban đã chọn và ngày chấm công trắng) 
        + Thực hiện chấm công thẳng trên bảng công tháng
            -> tích chấm công trên từng ô của từng nhân viên       
        + Import excel bảng công tháng (nếu chưa có mẫu excel Xuất template bảng công tháng): 
            -> sau khi import xong dữ liệu sẽ hiển thị tạm trên bảng công tháng người chấm công có thể điều chỉnh trên lưới
            -> ghi chú: khi import sẽ thay thế hoàn toàn dữ liệu đang có bằng dữ liệu trên lưới hr_monthly_attendance_grid trong file excel import
        
        + Các nút chức năng:
            + Lưu tạm (dữ liệu lưu vào bảng tạm hr_monthly_attendance_grid) -> trạng thái là Nháp
            + Duyệt (dữ liệu duyệt sẽ được đẩy vào bảng hr_attendance) -> trạng thái là Đã duyệt

Case 2: Xem bảng công đã lập phiếu trước đó
- Vào menu Bảng chấm công tháng
- Chọn phiếu bảng công tháng đã có:
        + Nếu phiếu có trạng thái là Đã duyệt thì không thể chỉnh sửa chỉ xem 
        + Nếu phiếu có trạng thái là Nháp thì có thể chỉnh sửa
            -> Trường hợp Bảng công tháng chưa có dữ liệu thì khởi tạo, import như case 1
            -> Trường hợp Bảng công tháng có dữ liệu thì mở lưới chấm công để chỉnh sửa (dữ liệu load từ bảng hr_monthly_attendance_grid)
    

//nếu đã tạo phiếu lương của nhân viên đó trong tháng thì không thể sửa bảng chấm công

# Module xxbrc_attendance_sheet - Bảng Chấm Công Tháng

## Cấu trúc dữ liệu:
- **hr_attendance** (bảng gốc): dữ liệu giờ vào/ra lấy tính lương
- **hr_monthly_attendance** (custom): phiếu chấm công tháng
- **hr_monthly_attendance_grid** (custom): lưới chấm công theo tháng
- **hr_leave** (bảng gốc): nghỉ phép

## Workflow - Trạng thái:
```
Nháp (draft) → Đã tính (computed) → Đã xác nhận (confirmed) → Đã chuyển lương (done)
```

---

## Case 1: Tạo mới phiếu bảng công tháng

1. Vào menu **Bảng chấm công tháng** → Nhấn nút **"Mới"**
2. Điền thông tin:
   - Chọn **Tháng** và **Năm**
   - Chọn **Công ty** (mặc định là công ty đang đăng nhập)
   - Chọn **Phòng ban** (không bắt buộc - nếu để trống sẽ lấy tất cả)
3. Nhấn **Lưu** → Trạng thái: **Nháp**

4. Nhấn nút **"Load & Tính từ máy chấm công"**:
   - Nếu `hr_attendance` có dữ liệu → đồng bộ vào `hr_monthly_attendance_grid`
   - Nếu CHƯA có dữ liệu → tạo grid TRỐNG với danh sách nhân viên thuộc phòng ban
   - Trạng thái chuyển thành: **Đã tính (computed)**

5. Nhấn nút **"Xem dạng Grid"** để mở lưới chấm công:
   - Chấm công trực tiếp trên từng ô của từng nhân viên (X, P, KO, OFF...)

6. **Import Excel** (nếu có file sẵn):
   - Nhấn nút **"Import Excel (Ma trận)"**
   - Chọn file Excel và Import
   - ⚠️ Khi import sẽ **THAY THẾ HOÀN TOÀN** dữ liệu đang có

7. **Export Template** (nếu cần mẫu Excel):
   - Nhấn nút **"Export Excel"** để tải template

8. Nhấn nút **"Duyệt & Đẩy vào Chấm công"**:
   - Dữ liệu từ Grid sẽ được đẩy vào bảng `hr_attendance`
   - Trạng thái chuyển thành: **Đã xác nhận (confirmed)**

9. Sau khi tính lương xong, nhấn **"Đã chuyển lương"**:
   - Trạng thái: **Đã chuyển lương (done)**
   - Bảng công sẽ được **khóa**, không thể sửa

---

## Case 2: Xem/Sửa bảng công đã lập

1. Vào menu **Bảng chấm công tháng**
2. Chọn phiếu bảng công tháng đã có:

| Trạng thái | Có thể sửa? | Mô tả |
|------------|-------------|-------|
| **Nháp** | ✅ Có | Có thể Load, Import, chỉnh sửa |
| **Đã tính** | ✅ Có | Có thể chỉnh sửa Grid, Duyệt |
| **Đã xác nhận** | ⚠️ Hạn chế | Chỉ xem, cần Chuyển về nháp để sửa |
| **Đã chuyển lương** | ❌ Không | Bị khóa hoàn toàn |

---

## Quy tắc kiểm tra phiếu lương:

⚠️ **Nếu đã tạo phiếu lương (hr.payslip) cho nhân viên trong tháng thì:**
- ❌ Không thể **Duyệt** bảng công
- ❌ Không thể **Chuyển về nháp** từ trạng thái Done
- → Phải hủy phiếu lương trước

---

## Mã chấm công:

| Mã | Ý nghĩa | Số giờ |
|----|---------|--------|
| X | Công đủ ngày | 8h |
| X2 | Nửa công | 4h |
| P | Phép (hưởng lương) | 8h |
| P2 | Phép nửa ngày | 4h |
| KO | Không lương | 0h |
| KO2 | Không lương nửa ngày | 4h |
| OFF | Nghỉ | 0h |
| TS | Thai sản | - |
| L | Nghỉ lễ | - |



Luồng cập nhật phép:
- Khi tạo phiếu lương thì sẽ tự động cập nhật phép vào phiếu lương
@Đứcpc @Lã Anh Quân Đức xem nội dung sau đây có chuẩn không đối với form chấm công tháng. Nếu OK thì trao đổi với Quân rà soát, rồi fix nốt mấy ý sau đây  nhé: 
1. Khi bấm nút Khởi tạo dữ liệu chấm công tự động, thì phải tổng hợp và load tất cả các loại công đã có trong CSDL (gồm công ngày, công nửa ngày, các các công phép là các loại công khác đã quản lý được ở các bước trước) lên Grid, hiển thị mã Code đúng theo danh mục mẫu Excel nhé.  
   Bổ sung thêm 1 nút trên lưới (hoặc vào combo tại mỗi cell) đặt tên "Xem chi tiết thông tin nghỉ phép" để thuận tiện người dùng có thể mở form xem thông tin nghỉ phép đã được đăng ký/duyệt trước đó (cái này Phước hay 1 bạn nào đó làm).
2. Khi tương tác với 1 cell trên form chấm công tháng, cần hiện combo chọn với các list như sau:   
   * Ngày công (X), 
   * Nửa ngày công (X/2), 
   * Nghỉ phép và các công khác (Load lên danh sách các loại công từ trong bảng danh mục Ngày nghỉ (tạm xem bảng này gồm tất cả các loại công), 
   * Chi tiết nghỉ phép (mở form chi tiết nghỉ phép để thêm mới hoặc hiệu chỉnh thông tin nghỉ phép)
   * Xóa trống.
3. Khi nhấn nút ""Duyệt" bảng công, thì tất cả dữ liệu trên lưới sẽ được ghi vào Table Grid. 
   Riêng những ô có chấm công X, X/2 thì sẽ ghi nhận thêm thời gian chi tiết vào/ra ở bảng gốc Attendance (Công ngày phân tích thành 8h, công nửa ngày thì 4h,....) như các anh em đã trao đổi thời gian qua.
