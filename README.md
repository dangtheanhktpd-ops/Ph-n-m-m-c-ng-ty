# LĐ-CAD – Tự động sinh bản vẽ đường dây & trạm biến áp

Nhập số liệu (Excel hoặc trên giao diện), phần mềm tự kiểm tra, vẽ ra file **DXF** mở bằng AutoCAD/ZWCAD và lập **bảng vật tư** Excel.

## Trạng thái: Mốc 1 (bản chạy thử)

| Có rồi | Chưa có |
|---|---|
| Excel đầu vào mẫu (`samples/mau_10_cot.xlsx`) | Block/ký hiệu chuẩn của công ty (mốc 2 – chờ DXF mẫu) |
| Giao diện: cây dự án, bảng số liệu, xem trước trực tiếp, cảnh báo | Bảng kê cột trên bản vẽ (mốc 3) |
| Kiểm tra: thiếu loại cột, trùng tên, khoảng cột, góc lái/cột đỡ, khoảng néo, cột đầu/cuối | Khung tên, layer, Layout in theo mẫu công ty (mốc 4) |
| Xuất DXF mặt bằng tuyến (ký hiệu **tạm**), xuất bảng vật tư sơ bộ | File .exe cài đặt (mốc 5), trạm biến áp (giai đoạn 2), trắc dọc (giai đoạn 3) |

> **Lưu ý:** các ngưỡng kiểm tra trong `templates/cau_hinh.xlsx` (khoảng cột tối đa 120 m, góc lái tối đa cột đỡ 5°, khoảng néo 1000 m, hệ số dây 1,02) là **giả định để chạy thử – cần xác minh** theo quy phạm và thiết kế điển hình trước khi dùng thật.

## Chạy trên Windows

1. Cài Python 3.11 trở lên (python.org, tích "Add to PATH").
2. Tải thư mục dự án về, bấm đúp **`chay.bat`**. Lần đầu sẽ tự cài thư viện (vài phút).

Hoặc chạy bằng dòng lệnh:

```
pip install -r requirements.txt
python -m ldcad samples\mau_10_cot.xlsx          # mở giao diện
python -m ldcad.cli samples\mau_10_cot.xlsx -o output --png   # xuất thẳng, không giao diện
```

## Excel đầu vào

- Sheet **ThongTin**: tên công trình, địa điểm, cấp điện áp, dây dẫn, số pha, tỷ lệ, đơn vị thiết kế, tên tuyến, hướng đoạn đầu.
- Sheet **Cot**: mỗi dòng một cột, theo thứ tự tuyến. Khoảng cột tính từ cột trước. Góc lái: `+` lái phải, `-` lái trái.
- Nếu **mọi** cột có X, Y thì vẽ theo tọa độ; ngược lại vẽ theo khoảng cột + góc lái.

## Cấu trúc

```
ldcad/core/     mô hình dữ liệu, đọc/ghi Excel, kiểm tra, vật tư
ldcad/drawing/  sinh bản vẽ DXF (block tạm: DZ_COT_DO, DZ_COT_NEO_THANG, DZ_COT_NEO_GOC, DZ_COT_NEO_CUOI)
ldcad/app/      giao diện PySide6
templates/      cấu hình quy tắc (Excel, kỹ sư tự sửa)
samples/        số liệu mẫu (số liệu GIẢ để chạy thử)
tests/          kiểm tra tự động: python -m pytest
```
