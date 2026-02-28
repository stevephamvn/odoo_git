# Báo Cáo BHXH - Nhật Ký Cải Tiến

## Phiên Bản 18.0.2.2.0 - Font Arial Hiện Đại (11/02/2026)

### ✨ NÂNG CẤP FONT CHỮ HIỆN ĐẠI

#### Thay Đổi Font:
- ❌ **Times New Roman** (font truyền thống)
- ✅ **Arial** (font hiện đại)

#### Tính Năng Nổi Bật Font Arial:
- ✨ **Sans-serif hiện đại**: Phong cách tối giản, chuyên nghiệp
- 📊 **Số liệu rõ ràng**: Dễ đọc các con số trong bảng
- 💼 **Phổ biến trong báo cáo**: Được sử dụng rộng rãi trong các công ty hiện đại
- 🖨️ **In ấn sắc nét**: Không bị nhòe, rõ ràng trên giấy
- 🌐 **Tiếng Việt đẹp**: Hiển thị ký tự có dấu hoàn hảo

#### Font Size Được Tối Ưu:
Arial có xu hướng trông lớn hơn Times New Roman, nên đã điều chỉnh size:

| Thành phần | Size |
|------------|------|
| Tiêu đề chính | **14pt** (giảm từ 16pt) |
| Tiêu đề phụ | **12pt** (giảm từ 13pt) |
| Header bảng | **10pt** (giảm từ 11pt) |
| Dữ liệu | **10pt** (giảm từ 11pt) |
| Chữ ký | **11pt** (giảm từ 12pt) |

*→ Kết quả: Báo cáo cân đối, hiện đại, dễ đọc hơn*

#### So Sánh Phong Cách:

**Times New Roman:**
- 📜 Truyền thống, trang trọng
- 🏛️ Chuẩn công văn nhà nước
- 📝 Có chân (serif)

**Arial:** ⭐ *Đang dùng*
- 🚀 Hiện đại, năng động
- 💼 Phổ biến trong doanh nghiệp
- 🔲 Không chân (sans-serif)

---

## Phiên Bản 18.0.2.1.0 - Khắc Phục Lỗi Hiển Thị (11/02/2026)

### ⚠️ KHẮC PHỤC CÁC VẤN ĐỀ:

#### 1. Sửa Lỗi Ô Bị Ẩn Thông Tin:
- ✅ **Tăng chiều rộng cột** - Tất cả các cột đều được mở rộng
  - Cột "Họ và Tên": 25 → 28 ký tự
  - Cột số BHXH: 13 → 14 ký tự
  - Các cột bảo hiểm: 12 → 13-14 ký tự
  - Cột ghi chú được điều chỉnh phù hợp
  
- ✅ **Tăng chiều cao dòng** để text hiển thị đầy đủ:
  - Dòng header chính: 30 → 45 pixels
  - Dòng header phụ: 30 → 50 pixels
  - Dòng phòng ban: 22 pixels
  - Dòng dữ liệu: 20 pixels
  
- ✅ **Cải thiện text wrap** trong header:
  - Thay đổi "Người sử\ndụng lao\nđộng" → "Người sử dụng\nlao động"
  - Ít ngắt dòng hơn, dễ đọc hơn

#### 2. Cải Thiện Font Chữ Chuyên Nghiệp:
- ✅ **Thay đổi font chính**: Calibri → **Times New Roman**
  - Times New Roman là font chuẩn cho văn bản hành chính Việt Nam
  - Hiển thị tiếng Việt đẹp và rõ ràng hơn
  - Phù hợp cho in ấn công văn
  
- ✅ **Tăng size font** cho dễ đọc:
  - Font header: 10 → **11pt**
  - Font dữ liệu: 10 → **11pt**
  - Font tiêu đề chính: 16pt (giữ nguyên)
  - Font tiêu đề phụ: 12 → **13pt**
  - Font chữ ký: 11 → **12pt**

#### 3. Chi Tiết Các Thay Đổi Format:

**Header Bảng:**
- Chiều cao dòng 1: 45px
- Chiều cao dòng 2: 50px
- Font: Times New Roman 11pt, Bold
- Text wrap được tối ưu

**Dữ liệu:**
- Font: Times New Roman 11pt
- Chiều cao dòng: 20px
- Viền màu xám nhẹ (#BFBFBF)
- Số tiền format: #,##0 (có dấu phẩy)

**Phòng Ban:**
- Chiều cao: 22px
- Font: Times New Roman 11pt, Bold
- Background: #F4B084

**Chữ Ký:**
- Font: Times New Roman 12pt, Bold
- Layout rõ ràng, dễ đọc

### 📋 SO SÁNH TRƯỚC VÀ SAU:

| Tiêu chí | Trước | Sau |
|----------|-------|-----|
| Font chính | Calibri | **Times New Roman** |
| Font size header | 10pt | **11pt** |
| Font size data | 10pt | **11pt** |
| Chiều cao header | 30px | **45-50px** |
| Chiều cao data | Tự động | **20px** |
| Độ rộng cột họ tên | 25 | **28** |
| Text wrap | 3 dòng | **2 dòng** |

---

## Phiên Bản 18.0.2.0.0 - Tối Ưu Giao Diện Ban Đầu

### 1. CẢI THIỆN GIAO DIỆN WIZARD (Form Nhập Liệu)

#### Trước đây:
- Form đơn giản, thiếu thông tin
- Không có hướng dẫn cho người dùng
- Thiếu biểu tượng và màu sắc

#### Sau khi cải tiến:
- ✅ Thêm tiêu đề lớn với biểu tượng Excel màu xanh lá
- ✅ Thêm mô tả rõ ràng về nội dung báo cáo
- ✅ Hiển thị chi tiết tỷ lệ trích nộp các loại bảo hiểm:
  - BHXH: 17% (CTY) + 8% (NV) = 25%
  - BHYT: 3% (CTY) + 1.5% (NV) = 4.5%
  - BHTN: 1% (CTY) + 1% (NV) = 2%
  - BHTNLĐ: 0.5% (CTY)
- ✅ Thêm tab "Thông Tin Báo Cáo" với lưu ý quan trọng
- ✅ Nhóm các trường theo chủ đề (Thời Gian, Đơn Vị)
- ✅ Nút bấm có biểu tượng rõ ràng

### 2. CẢI THIỆN FILE EXCEL XUẤT RA

#### A. Thiết Lập In Ấn Chuyên Nghiệp:
- ✅ **Fit to page**: Tự động thu nhỏ để vừa 1 trang chiều rộng
- ✅ **Margins**: Lề chuẩn 0.5 inch (trái/phải), 0.75 inch (trên/dưới)
- ✅ **Center horizontally**: Căn giữa trang khi in
- ✅ **Repeat rows**: Lặp lại header trên mỗi trang in
- ✅ **Freeze panes**: Đóng băng 2 cột đầu và phần header khi cuộn

#### B. Cải Thiện Header (Đầu Trang):
- ✅ Layout 2 cột cân đối:
  - Bên trái: Tên công ty + địa chỉ chi nhánh
  - Bên phải: Quốc hiệu Việt Nam + Độc lập - Tự do - Hạnh phúc
- ✅ Tiêu đề chính màu xanh đậm (#1F4E78), cỡ chữ 16
- ✅ Tiêu đề phụ màu xám (#44546A), cỡ chữ 12, in nghiêng
- ✅ Hiển thị rõ ràng: Tháng/Năm và Đơn vị

#### C. Cải Thiện Bảng Dữ Liệu:
- ✅ Điều chỉnh độ rộng cột phù hợp hơn:
  - Cột họ tên: 25 ký tự (tăng từ 20)
  - Các cột số: 12-13 ký tự
  - Cột ghi chú: 20 ký tự (tăng từ 15)
- ✅ Viền mảnh màu xám nhẹ (#BFBFBF) dễ nhìn hơn
- ✅ Thêm indent cho cột họ tên để dễ đọc
- ✅ Định dạng số tiền chuẩn: #,##0 (có phân cách hàng nghìn)

#### D. Thêm Phần Chữ Ký Cuối Trang:
- ✅ Ngày tháng năm tự động (ngày xuất báo cáo)
- ✅ 3 cột chữ ký chuẩn:
  - NGƯỜI LẬP BIỂU (trái)
  - KẾ TOÁN TRƯỞNG (giữa)
  - GIÁM ĐỐC (phải - có đóng dấu)
- ✅ Ghi chú "(Ký, họ tên)" và "(Ký, đóng dấu, họ tên)"
- ✅ Khoảng trống 5 dòng cho việc ký tên

#### E. Xử Lý Trường Hợp Không Có Dữ Liệu:
- ✅ Thông báo rõ ràng, màu đỏ, dễ thấy
- ✅ Hướng dẫn kiểm tra các vấn đề có thể gặp phải
- ✅ Format đẹp với bullet points

### 3. TÍNH NĂNG KỸ THUẬT

- ✅ Tương thích với Odoo 18.0
- ✅ Sử dụng XlsxWriter để tạo file Excel
- ✅ Font Calibri chuyên nghiệp trong toàn bộ báo cáo
- ✅ Màu sắc theo chuẩn Microsoft Office
- ✅ Code được tối ưu và dễ bảo trì

### 4. HƯỚNG DẪN SỬ DỤNG

1. Vào menu: **Payroll → Báo cáo BHXH (CN6)**
2. Chọn **Tháng** và **Năm** cần xuất báo cáo
3. Chọn **Công ty** (nếu có nhiều công ty)
4. Click nút **"Xuất File Excel"** 📊
5. File Excel sẽ tự động tải về

### 5. LƯU Ý

- Chỉ xuất nhân viên có hợp đồng đang hoạt động trong tháng
- Tiền lương lấy từ trường `wage` trong hợp đồng
- Tỷ lệ trích nộp tuân thủ đúng quy định pháp luật Việt Nam
- File Excel có thể in trực tiếp hoặc chuyển đổi sang PDF

---

**Ngày cập nhật:** 11/02/2026
**Phiên bản:** 18.0.2.0.0
**Tác giả:** Linh Hoang Kim
