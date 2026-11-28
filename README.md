# LĐ-CAD – Tự động sinh bản vẽ đường dây & trạm biến áp

Nhập số liệu (Excel hoặc trên giao diện), phần mềm tự kiểm tra, vẽ ra file **DXF** mở bằng AutoCAD/ZWCAD và lập **bảng vật tư** Excel.

## Trạng thái: xong mốc 1, đang làm mốc 2

| Có rồi | Chưa có |
|---|---|
| Nhập số liệu (Excel, giao diện), kiểm tra lỗi, cảnh báo | Nền bản đồ địa chính, nhập file khảo sát (mốc 2 – chờ file mẫu) |
| **Bộ quy cách theo Điện lực**: Thái Nguyên (mặc định), Thái Bình | Bảng vật liệu từng cột, tự chọn bản vẽ chi tiết, liệt kê bản vẽ (mốc 3) |
| Mặt bằng tuyến A3: nét, ký hiệu, nhãn cột, ghi chú dây, ô Ghi Chú theo từng quy cách | Mặt cắt dọc (mốc 4) |
| **Khung tên đứng tên PTMC** (tên công ty, chức danh lấy từ `templates/cong_ty.xlsx`) | Trạm biến áp, file cài .exe (mốc 5) |
| Xuất DXF (cài sẵn trang in A3), PDF A3, ảnh xem trước, bảng vật tư sơ bộ | Logo công ty trong khung tên; tuyến dài chia nhiều tờ |

> **Lưu ý:** kích thước khung tên, cỡ chữ, nét đo từ bản scan (sai số ~0,1–0,5 mm) – cần đối chiếu file DWG/DXF gốc.
> Các ngưỡng kiểm tra trong `templates/cau_hinh.xlsx` (khoảng cột tối đa 120 m, góc lái tối đa cột đỡ 5°, khoảng néo 1000 m, hệ số dây 1,02) là **giả định để chạy thử – cần xác minh** theo quy phạm và thiết kế điển hình trước khi dùng thật.
> Chưa mở/in thử bằng AutoCAD thật.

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

- Sheet **ThongTin**: công trình, địa điểm, cấp điện áp, dây dẫn chung, số pha, tỷ lệ, **quy cách Điện lực**, giai đoạn, thời gian/năm, ký hiệu bản vẽ, tên bản vẽ, hạng mục, tên tuyến, hướng đoạn đầu. Ô để trống thì khung tên để trống (tên bản vẽ và hạng mục thì phần mềm tự đặt).
- Sheet **Cot**: mỗi dòng một cột, theo thứ tự tuyến. Khoảng cột tính từ cột trước. Góc lái: `+` lái phải, `-` lái trái.
- Nếu **mọi** cột có X, Y thì vẽ theo tọa độ (quy ước VN-2000: **X = Bắc, Y = Đông**); ngược lại vẽ theo khoảng cột + góc lái.
- **Trạng thái cột**: Hiện có / Xây mới / Thay mới. **Trạng thái dây** (đoạn từ cột trước tới cột này): Hiện có / Sửa chữa / Xây mới.
- **Loại dây** (đoạn từ cột trước): vd `VX-4x120`; để trống thì lấy dây dẫn chung của dự án.

## Quy cách thể hiện theo Điện lực

Chọn ở ô **Quy cách ĐL** (giao diện) hoặc dòng *Quy cách Điện lực* (Excel). Mỗi bộ là một file trong `ldcad/drawing/quy_cach/`, số đo lấy từ bản vẽ mẫu của Điện lực đó; thêm Điện lực mới = thêm một file.

| | Thái Nguyên | Thái Bình |
|---|---|---|
| Dây hiện có | nét liền 0,30 | nét liền 0,35 |
| Dây cải tạo / sửa chữa | **nét đứt** (gạch 2,5 – hở 1,2 mm) | nét ẩn (gạch 4,3 – hở 3 mm), 0,50 |
| Dây xây mới | **nét đứt** (như cải tạo) | nét liền 0,50 |
| Cột hiện có (tận dụng) | ● tròn, ■ vuông | ● tròn, ■ vuông |
| Cột xây mới (trồng mới) | ○ tròn, □ vuông | ○ |
| Cột thay mới | như trồng mới | cột cũ + ○ |
| Nhãn cột | ô bo góc 2 tầng: số hiệu / loại cột | số hiệu chữ đậm; tên có `/` viết phân số |
| Khoảng cột | "29m" dọc theo dây | "29" nằm ngang |
| Ghi chú dây theo đoạn | "Từ a-:-b" / loại dây, có mũi tên | chưa có |
| Ô ghi chú | góc dưới trái (trung áp) hoặc sát trái khung tên (hạ áp) | ngay trên khung tên |
| Khung tên | 175 × 58,5 mm, 4 chức danh, hạng mục – giai đoạn – năm – ký hiệu | 142 × 45 mm, 5 chức danh |

Ký hiệu vuông dùng cho loại cột bắt đầu bằng H, T (vd `H-8.5`, `2H7.5`) – **giả định, cần xác minh**.

## Hồ sơ đơn vị thiết kế (khung tên)

`templates/cong_ty.xlsx`: tên công ty (theo Giấy chứng nhận đăng ký doanh nghiệp), đơn vị cấp trên, 4 chức danh và họ tên. Hiện là **CÔNG TY CỔ PHẦN THIẾT BỊ PTM CARE**; chức danh *Giám đốc – C.N.T.K – C.T.T.K.Đ – Kiểm tra* là giả định theo bản vẽ mẫu, họ tên để trống. Sửa trong Excel, không sửa code. Trong AutoCAD bấm đúp vào khung tên để điền/sửa từng ô.

## Hồ sơ nộp: CAD + PDF

- **CAD**: file DXF, Layout `A3_MAT_BANG` đã cài sẵn trang in *DWG To PDF.pc3 – ISO full bleed A3 – monochrome.ctb – tỷ lệ 1:1*. Trong AutoCAD mở Layout, Plot hoặc Publish là ra PDF đúng khổ. Cần DWG thì mở DXF và Save As DWG.
- **PDF**: nút *Xuất PDF* (hoặc `--pdf`) xuất thẳng PDF vector A3, kèm DXF cùng tên để hai bản luôn khớp nhau.

## Cấu trúc

```
ldcad/core/     mô hình dữ liệu, đọc/ghi Excel, kiểm tra, vật tư
ldcad/drawing/  plan.py = vẽ tuyến + layout; quy_cach/ = bộ quy cách từng Điện lực (nét, ký hiệu, nhãn, khung tên)
ldcad/app/      giao diện PySide6
templates/      cau_hinh.xlsx = ngưỡng kiểm tra; cong_ty.xlsx = hồ sơ đơn vị thiết kế (Excel, tự sửa)
samples/        số liệu mẫu (số liệu GIẢ để chạy thử)
tests/          kiểm tra tự động: python -m pytest
```
