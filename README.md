# LĐ-CAD – Tự động sinh bản vẽ đường dây & trạm biến áp

Nhập số liệu (Excel hoặc trên giao diện), phần mềm tự kiểm tra, vẽ ra file **DXF** mở bằng AutoCAD/ZWCAD và lập **bảng vật tư** Excel.

## Trạng thái: Mốc 1 (bản chạy thử)

| Có rồi | Chưa có |
|---|---|
| Excel đầu vào mẫu (`samples/mau_10_cot.xlsx`) | Block/ký hiệu chuẩn của công ty (mốc 2 – chờ DXF mẫu) |
| Giao diện: cây dự án, bảng số liệu, xem trước trực tiếp, cảnh báo | Bảng kê cột trên bản vẽ (mốc 3) |
| Kiểm tra: thiếu loại cột, trùng tên, khoảng cột, góc lái/cột đỡ, khoảng néo, cột đầu/cuối | Kích thước khung tên đo từ bản scan – cần đối chiếu file DWG/DXF gốc |
| Xuất DXF mặt bằng tuyến (ký hiệu **tạm**), xuất bảng vật tư sơ bộ | File .exe cài đặt (mốc 5), trạm biến áp (giai đoạn 2), trắc dọc (giai đoạn 3) |
| Khung A3 + khung tên theo mẫu bản vẽ Điện lực, ở Layout `A3_MAT_BANG`, viewport đúng tỷ lệ, tự tăng tỷ lệ nếu tuyến không vừa | Tuyến dài cần chia nhiều tờ (mốc 4) |

> **Lưu ý:** các ngưỡng kiểm tra trong `templates/cau_hinh.xlsx` (khoảng cột tối đa 120 m, góc lái tối đa cột đỡ 5°, khoảng néo 1000 m, hệ số dây 1,02) là **giả định để chạy thử – cần xác minh** theo quy phạm và thiết kế điển hình trước khi dùng thật.

## Chạy trên Windows

1. Cài Python 3.11 trở lên (python.org, tích "Add to PATH").
2. Tải thư mục dự án về, bấm đúp **`chay.bat`**. Lần đầu sẽ tự cài thư viện (vài phút).

Hoặc chạy bằng dòng lệnh:

```
pip install -r requirements.txt
python -m ldcad samples\mau_10_cot.xlsx          # mở giao diện
python -m ldcad.cli samples\mau_10_cot.xlsx -o output --png --pdf   # xuất DXF + vật tư + ảnh + PDF
```

## Excel đầu vào

- Sheet **ThongTin**: tên công trình, địa điểm, cấp điện áp, dây dẫn, số pha, tỷ lệ, đơn vị thiết kế, tên tuyến, hướng đoạn đầu.
- Sheet **Cot**: mỗi dòng một cột, theo thứ tự tuyến. Khoảng cột tính từ cột trước. Góc lái: `+` lái phải, `-` lái trái.
- Nếu **mọi** cột có X, Y thì vẽ theo tọa độ (quy ước VN-2000: **X = Bắc, Y = Đông**); ngược lại vẽ theo khoảng cột + góc lái.
- Thông tin khung tên (đơn vị, thời gian, bản vẽ số, họ tên) để trống thì khung tên để trống; trong AutoCAD bấm đúp vào khung tên để điền.
- **Trạng thái cột**: Hiện có (● cột tròn / ■ cột vuông – loại cột bắt đầu bằng H, T), Xây mới (○), Thay mới (cột cũ + ○).
- **Trạng thái dây** (đoạn từ cột trước tới cột này): Hiện có (nét liền 0,35), Sửa chữa (nét ẩn 0,5 – gạch 4,3/hở 3 mm), Xây mới (nét liền 0,5).
- Tên cột có dấu `/` (vd `2.4/1.3`) được viết dạng phân số như bản vẽ Điện lực.

## Quy cách thể hiện

Toàn bộ nét, độ dày nét, ký hiệu, phông và cỡ chữ nằm trong `ldcad/drawing/kieu_ve.py`, đo từ bản vẽ mặt bằng mẫu của Điện lực (scan, sai số ~0,1 mm). Có file DWG/DXF gốc thì chỉnh tại file này.

## Hồ sơ nộp: CAD + PDF

- **CAD**: file DXF, Layout `A3_MAT_BANG` đã cài sẵn trang in *DWG To PDF.pc3 – ISO full bleed A3 – monochrome.ctb – tỷ lệ 1:1*. Trong AutoCAD mở Layout, Plot hoặc Publish là ra PDF đúng khổ. Cần DWG thì mở DXF và Save As DWG.
- **PDF**: nút *Xuất PDF* (hoặc `--pdf`) xuất thẳng PDF vector A3, kèm DXF cùng tên để hai bản luôn khớp nhau.

## Cấu trúc

```
ldcad/core/     mô hình dữ liệu, đọc/ghi Excel, kiểm tra, vật tư
ldcad/drawing/  sinh bản vẽ DXF; khung_ten.py = kích thước khung A3 + khung tên (block tạm: DZ_COT_DO, DZ_COT_NEO_THANG, DZ_COT_NEO_GOC, DZ_COT_NEO_CUOI)
ldcad/app/      giao diện PySide6
templates/      cấu hình quy tắc (Excel, kỹ sư tự sửa)
samples/        số liệu mẫu (số liệu GIẢ để chạy thử)
tests/          kiểm tra tự động: python -m pytest
```
