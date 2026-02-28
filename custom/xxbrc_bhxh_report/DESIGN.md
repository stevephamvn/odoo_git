# Thiết kế Báo cáo BHXH

## Màu sắc (Color Scheme)

### Header - Thông tin cơ bản
- **Mã màu**: `#B4C7E7` (Xanh dương nhạt)
- **Áp dụng cho**: TT, Họ và Tên, Số sổ BHXH, Nữ (X), Ngày Sinh, Từ tháng năm, Số tháng, Tiền lương, Ghi chú
- **Mục đích**: Phân biệt các cột thông tin cơ bản của nhân viên

### Header - Bảo hiểm
- **Mã màu**: `#FFF2CC` (Vàng nhạt)
- **Áp dụng cho**: BHXH, BHYT, BHTN, BH TNLĐ-BNN, Tổng cộng, Số tiền CBNV trừ
- **Mục đích**: Làm nổi bật các cột tính toán bảo hiểm

### Dòng phòng ban
- **Mã màu**: `#F4B084` (Cam nhạt)
- **Mục đích**: Phân biệt rõ ràng các phòng ban

### Dòng tổng cộng
- **Mã màu**: `#DDEBF7` (Xanh dương rất nhạt)
- **Mục đích**: Làm nổi bật dòng tổng

## Font chữ

### Font chính
- **Font**: Calibri
- **Lý do chọn**: 
  - Font chữ chuyên nghiệp, hiện đại
  - Dễ đọc, mượt mà
  - Hỗ trợ tốt tiếng Việt có dấu
  - Là font mặc định của Microsoft Office
  - Được thiết kế đặc biệt cho màn hình

### Kích thước font
- **Tiêu đề chính**: 14pt (Bold)
- **Tiêu đề phụ**: 11pt (Italic)
- **Header bảng**: 10pt (Bold)
- **Dữ liệu**: 10pt
- **Tổng cộng**: 10pt (Bold)

## Cấu trúc tên Sheet

### Format
```
[Tên công ty] - T[MM].[YYYY]
```

### Ví dụ
- "Chi nhánh 6 - T10.2025"
- "Công ty TNHH ABC - T06.2025"

### Giới hạn
- Tối đa 31 ký tự (giới hạn của Excel)
- Tự động loại bỏ ký tự không hợp lệ: `:`, `\`, `/`, `?`, `*`, `[`, `]`
- Nếu tên công ty quá dài, tự động cắt ngắn còn 20 ký tự

## Kích thước cột

| Cột | Tiêu đề | Độ rộng |
|-----|---------|---------|
| A | TT | 4 |
| B | Họ và Tên | 20 |
| C | Số sổ BHXH | 12 |
| D | Nữ (X) | 6 |
| E | Ngày Sinh | 10 |
| F | Từ tháng năm | 10 |
| G | Số tháng | 8 |
| H | Tiền lương | 12 |
| I-W | Các cột bảo hiểm | 11 |
| X | Ghi chú | 15 |

## Cấu trúc cột chi tiết

| Cột | Nhóm | Tiêu đề | Tỷ lệ |
|-----|------|---------|-------|
| A | - | TT | - |
| B | - | Họ và Tên | - |
| C | - | Số sổ BHXH | - |
| D | - | Nữ (X) | - |
| E | - | Ngày Sinh | - |
| F | - | Từ tháng năm | - |
| G | - | Số tháng | - |
| H | - | Tiền lương đóng BHXH | - |
| I | BHXH | Người sử dụng LĐ | 17% |
| J | BHXH | Người lao động | 8% |
| K | BHXH | Cộng | 25% |
| L | BHYT | Người sử dụng LĐ | 3% |
| M | BHYT | Người lao động | 1.5% |
| N | BHYT | Cộng | 4.5% |
| O | BHTN | Người sử dụng LĐ | 1% |
| P | BHTN | Người lao động | 1% |
| Q | BHTN | Cộng | 2% |
| R | BH TNLĐ-BNN | Người sử dụng LĐ | 0.5% |
| S | BH TNLĐ-BNN | Người LĐ thu trên bảng lương | 0% |
| T | BH TNLĐ-BNN | Cộng | 0.5% |
| U | TỔNG CỘNG | Người sử dụng LĐ | - |
| V | TỔNG CỘNG | Người LĐ thu trên bảng lương | - |
| W | TỔNG CỘNG | Cộng | - |
| X | - | Ghi chú | - |

## Chiều cao dòng

- **Header**: 30pt (2 dòng)
- **Dữ liệu**: Tự động
- **Tổng cộng**: Tự động

## Border (Viền)

- **Style**: Solid (Liền)
- **Màu**: Đen
- **Độ dày**: 1pt
- **Áp dụng**: Tất cả các ô trong bảng

## Format số

### Tiền lương và các khoản bảo hiểm
- **Format**: `#,##0`
- **Ví dụ**: 
  - 10000000 → 10,000,000
  - 850000 → 850,000

### Ngày tháng
- **Format**: `dd/mm/yyyy`
- **Ví dụ**: 15/10/2025

### Từ tháng năm
- **Format**: Text `MM/YYYY`
- **Ví dụ**: 10/2025

## Alignment (Căn chỉnh)

- **STT**: Center
- **Họ và tên**: Left
- **Số sổ BHXH**: Center
- **Nữ (X)**: Center
- **Ngày sinh**: Center
- **Từ tháng năm**: Center
- **Số tháng**: Center
- **Tiền lương**: Right
- **Các cột bảo hiểm**: Right
- **Ghi chú**: Center

## Tỷ lệ bảo hiểm

### BHXH (Bảo hiểm xã hội) - 25%
- Người sử dụng lao động: 17%
- Người lao động: 8%

### BHYT (Bảo hiểm y tế) - 4.5%
- Người sử dụng lao động: 3%
- Người lao động: 1.5%

### BHTN (Bảo hiểm thất nghiệp) - 2%
- Người sử dụng lao động: 1%
- Người lao động: 1%

### BHTNLĐ-BNN (Bảo hiểm tai nạn lao động) - 0.5%
- Người sử dụng lao động: 0.5%
- Người lao động: 0%

### Tổng cộng

#### Tổng người sử dụng lao động
- BHXH: 17%
- BHYT: 3%
- BHTN: 1%
- BHTNLĐ-BNN: 0.5%
- **Tổng**: 21.5%

#### Tổng người lao động thu trên bảng lương
- BHXH: 8%
- BHYT: 1.5%
- BHTN: 1%
- **Tổng**: 10.5%

#### Tổng cộng
- **Tổng tất cả**: 32% (21.5% + 10.5%)

## Orientation (Hướng in)

- **Paper size**: A4
- **Orientation**: Landscape (Ngang)
- **Scale**: Fit to 1 page wide
