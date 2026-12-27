# LĐ-CAD – Tự động sinh bản vẽ đường dây & trạm biến áp

> Kho này còn có phần mềm **Sửa Ảnh** (chỉnh ảnh, tách dấu / chữ ký, dán vào PDF; một file HTML, không cần cài đặt): xem [`sua_anh/`](sua_anh/README.md).

Nhập số liệu (Excel hoặc trên giao diện), phần mềm tự kiểm tra, vẽ ra file **DXF** mở bằng AutoCAD/ZWCAD và lập **bảng vật tư** Excel.

## Trạng thái: xong mốc 1, đang làm mốc 2

| Có rồi | Chưa có |
|---|---|
| Nhập số liệu (Excel, giao diện), kiểm tra lỗi, cảnh báo | Nền bản đồ địa chính, nhập file khảo sát (mốc 2 – chờ file mẫu) |
| **Bộ quy cách theo Điện lực**: Thái Nguyên (mặc định), Thái Bình | Tự chọn bản vẽ chi tiết theo mã vật tư, liệt kê bản vẽ (mốc 3) |
| **Bảng vật liệu**: liệt kê từng vị trí cột (theo mẫu Thái Nguyên) + tổng hợp khối lượng | Bảng vật liệu theo mẫu Thái Bình |
| Mặt bằng tuyến A3: nét, ký hiệu, nhãn cột, ghi chú dây, ô Ghi Chú theo từng quy cách | Mặt cắt dọc (mốc 4) |
| **Khung tên** theo bố cục bản mẫu; tên công ty, chức danh lấy từ `templates/cong_ty.xlsx` (tên để trống, điền khi in) | Trạm biến áp, file cài .exe (mốc 5) |
| Xuất DXF (cài sẵn trang in A3), PDF A3, ảnh xem trước | Logo công ty trong khung tên; tuyến dài chia nhiều tờ |
| **Bộ hồ sơ trong một file DXF**: mỗi tờ một layout – danh mục bản vẽ, mặt bằng, bảng kê cột, bảng vật liệu – kèm PDF nhiều trang | Căng dây, kiểm tra khoảng cách an toàn, sụt áp |
| **Bảng kê cột**: số hiệu, loại cột, khoảng cột, cộng dồn, góc lái, tọa độ, móng, xà, tiếp địa | Sơ đồ một sợi |
| **Nhập tọa độ** từ KML / KMZ (Google Earth), Excel, CSV; đổi WGS-84 → VN-2000; kéo cột trên khung xem trước | Nền bản đồ dưới khung xem trước |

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
python -m ldcad.cli samples\mau_10_cot.xlsx -o output --ho-so --pdf  # thêm bộ hồ sơ nhiều tờ (DXF + PDF)
python -m ldcad.cli samples\mau_10_cot.xlsx -o output --toa-do samples\mau_toa_do.kml --kinh-tuyen-truc 106.5 --ho-so
```

## Bản chạy thử trên Windows (không cần cài Python)

Mỗi lần mã nguồn thay đổi, GitHub tự dựng bản `LDCAD.exe` trên máy Windows và tự chạy thử bản đó (mở cửa sổ, nạp số liệu mẫu, xuất DXF + PDF + bảng vật liệu + bộ hồ sơ nhiều tờ, nhập tọa độ từ KML). Tải ở trang **Actions → Dong goi Windows → lần chạy mới nhất → Artifacts → LDCAD-windows** (cần đăng nhập GitHub). Giải nén, bấm đúp `Chay thu voi so lieu mau.bat`; hướng dẫn nằm trong `HUONG_DAN.txt`.

Tự dựng trên máy mình: `pip install -r requirements.txt pyinstaller` rồi `python dong_goi/dong_goi.py` → thư mục `dist/LDCAD/`.

## Excel đầu vào

- Sheet **ThongTin**: công trình, địa điểm, cấp điện áp, dây dẫn chung, số pha, tỷ lệ, **quy cách Điện lực**, giai đoạn, thời gian/năm, ký hiệu bản vẽ, tên bản vẽ, hạng mục, hệ tọa độ, tên tuyến, hướng đoạn đầu. Ô để trống thì khung tên để trống (tên bản vẽ và hạng mục thì phần mềm tự đặt).
- Sheet **Cot**: mỗi dòng một cột, theo thứ tự tuyến. Khoảng cột tính từ cột trước. Góc lái: `+` lái phải, `-` lái trái.
- Nếu **mọi** cột có X, Y thì vẽ theo tọa độ (quy ước VN-2000: **X = Bắc, Y = Đông**); ngược lại vẽ theo khoảng cột + góc lái.
- **Trạng thái cột**: Hiện có / Xây mới / Thay mới. **Trạng thái dây** (đoạn từ cột trước tới cột này): Hiện có / Sửa chữa / Xây mới.
- **Loại dây** (đoạn từ cột trước): vd `VX-4x120`; để trống thì lấy dây dẫn chung của dự án.
- **Nhóm cột vật tư** (ẩn/hiện bằng ô "Hiện cột vật tư" trên giao diện): xà, móng, tiếp địa, số cột hiện trạng, dây thu hồi, loại cột hiện trạng, cổ dề/gông cột, cầu dao, cách điện, phụ kiện, biển báo, kẹp/hãm cáp, ghíp đấu, bịt đầu cáp, cắt phá hoàn trả.

## Bảng vật liệu

Nút **Xuất bảng Excel** (hoặc chạy dòng lệnh) ghi file `*_vat_lieu.xlsx` gồm 3 sheet (sheet thứ ba là bảng kê cột, xem mục dưới):

1. **LietKeTungCot** – liệt kê vật liệu từng vị trí cột, dựng theo bảng trong bộ bản vẽ mẫu Thái Nguyên, in A3 ngang, lặp tiêu đề mỗi trang.
   - Hạ áp (≤ 1 kV): đúng 19 cột của bảng mẫu – số cột hiện trạng/mới, trạng thái, loại dây XDM/hiện trạng (thu hồi), khoảng cột, cộng dồn, loại cột XDM/hiện trạng, móng, gông cột – phụ kiện, kẹp – cách điện, ghíp đấu, bịt đầu cáp, cắt phá hoàn trả, tiếp địa.
   - Trung áp: cùng cách trình bày; nhóm vật tư là xà, cổ dề/giằng cột, cầu dao cách ly, cách điện, phụ kiện, tiếp địa (lấy theo bảng mặt cắt dọc của bộ mẫu – bộ mẫu không có bảng riêng cho trung áp).
2. **TongHop** – tổng hợp khối lượng theo mã vật tư (sơ bộ, kỹ sư soát lại trước khi đưa vào dự toán).

Quy ước nhập ô vật tư (sheet Cot, nhóm cột "vật tư"): số đứng liền trước mã in hoa là số lượng (`2KH4x120` = 2 bộ; `2LT10` = cột đôi, tính 2 cột), nhiều mã nối bằng `+` (`3CN-35+2SĐ-35`). Số đi liền đơn vị (`35KV-…`) hoặc mã một chữ (`12B`) được giữ nguyên là mã; ô chỉ ghi số (`2`) là 2 cái chưa ghi mã. Mã cáp có dấu `+` bên trong (`3x95+1x50`) là một cáp. Những chỗ có thể bị hiểu sai được liệt kê ở dòng **[Vật liệu]** trong ô cảnh báo. Cột "Hiện có" ghi *tận dụng*, móng *Hiện có*; cột "Thay mới" ghi loại cột cũ ở ô *Loại cột hiện trạng* (tính thu hồi). Dây: đoạn "Hiện có" ghi *(giữ nguyên)* và không tính khối lượng; dây đơn và cáp 1 lõi (`1x240`) nhân số pha, cáp nhiều lõi (`4x120`, `3x95+1x50`) tính theo mét cáp; hệ số dây 1,02 là giả định. Bảng tổng hợp chỉ cộng những nhóm có cột trong bảng liệt kê của cấp điện áp đó, để hai bảng luôn khớp nhau.

## Bảng kê cột

Mỗi vị trí cột một dòng: STT, số hiệu cột, loại cột, chức năng, trạng thái, khoảng cột (từ cột liền trước), cộng dồn, góc lái (tách cột Trái / Phải, ghi độ–phút), tọa độ VN-2000 X (Bắc) – Y (Đông), móng, xà, tiếp địa, ghi chú; dưới bảng ghi tổng số vị trí cột và chiều dài tuyến. Có ở hai nơi, cùng một nguồn số liệu: sheet **BangKeCot** của file bảng Excel và tờ **Bảng kê cột** trong bộ hồ sơ.

- Không tính toán gì thêm: khoảng cột và cộng dồn làm tròn giống bảng liệt kê vật liệu (hai bảng luôn khớp); góc lái lấy từ hình học tuyến.
- Tọa độ chỉ ghi khi **mọi** cột có X, Y; khi đó dưới bảng ghi hệ tọa độ lấy ở ô *Hệ tọa độ* của dự án (để trống thì ghi `[cần điền]`).
- Góc lái dưới 0°05' không ghi (tọa độ làm tròn tới cm đã sinh ra góc lệch cỡ 1 phút) – **giả định, chỉnh được** ở `GOC_NHO_NHAT_PHUT` trong `ldcad/core/bang_ke.py`.

## Bộ hồ sơ: một file DXF, mỗi tờ một layout

Nút **Xuất bộ hồ sơ (DXF + PDF)** hoặc `--ho-so` ghi `*_ho_so.dxf` và `*_ho_so.pdf` (mỗi tờ một trang A3). Thứ tự layout:

| Layout | Tờ |
|---|---|
| `00_DANH_MUC` | Danh mục bản vẽ: STT, tên bản vẽ, ký hiệu, tỷ lệ, ghi chú |
| `01_MAT_BANG` | Mặt bằng tuyến (như bản một tờ) |
| `02_BANG_KE_COT` | Bảng kê cột |
| `03_LIET_KE_VAT_LIEU` | Liệt kê vật liệu từng vị trí cột |
| `04_TONG_HOP_VAT_LIEU` | Tổng hợp khối lượng vật liệu (sơ bộ) |

- Bảng dài tự chia nhiều tờ (`…_1`, `…_2`; tên bản vẽ thêm "(tờ 1/3)"), tờ nào cũng lặp tiêu đề cột; chữ dài hơn ô thì thu hẹp bề ngang chữ, không tràn ô.
- Mỗi tờ có khung tên riêng: tên bản vẽ và ký hiệu của tờ đó. **Ký hiệu**: ô *Ký hiệu bản vẽ* của dự án là ký hiệu tờ mặt bằng, các tờ sau đánh số tiếp (`…-BS-01` → `-02`, `-03`…); không kết thúc bằng số thì thêm `-01`, `-02`…; tờ danh mục mang số `00`. Cách đánh số này là **giả định – cần chỉnh theo quy định của Điện lực**.
- Số liệu các tờ bảng lấy từ đúng các hàm lập bảng Excel nên bản vẽ và Excel không lệch nhau.
- Nút *Xuất DXF mặt bằng* / *Xuất PDF mặt bằng* vẫn ra bản một tờ như trước (layout `A3_MAT_BANG`).

## Nhập tọa độ từ Google Earth / GPS, đổi sang VN-2000

Nút **Nhập tọa độ…** (hoặc `--toa-do FILE --kinh-tuyen-truc ĐỘ [--mui 3|6] [--cach-gan ten|thu_tu|thay]`):

- **KML / KMZ**: có từ 2 điểm ghim (Placemark) trở lên thì mỗi điểm ghim là một cột, tên ghim = tên cột; không thì lấy các đỉnh của đường vẽ (Path) nhiều đỉnh nhất, đặt tên 1, 2, 3…
- **Excel (.xlsx, sheet đầu) / CSV**: bảng có hàng tiêu đề chứa cột *Vĩ độ* và *Kinh độ* (hoặc Lat, Lon), cột *Tên* không bắt buộc; nhận số thập phân (`21.5936`, `21,5936`) và độ–phút–giây (`21°35'37.1"`).
- **Đưa vào tuyến** theo một trong ba cách: gán theo tên cột (giữ nguyên loại cột, vật tư đã nhập), gán theo thứ tự, hoặc thay cả tuyến bằng các điểm nhập (chức năng đỡ / néo góc / néo cuối được gợi ý theo góc lái – phải soát lại).
- Ô *Hệ tọa độ* của dự án được điền tự động (vd "VN-2000, kinh tuyến trục 106°30', múi chiếu 3°") và ghi dưới bảng kê cột.
- **Sửa vị trí cột bằng chuột**: tích *Kéo cột để sửa vị trí* trên khung xem trước rồi nắm ký hiệu cột kéo đi – X, Y của cột trong bảng đổi theo (làm tròn cm). Chỉ dùng được khi mọi cột đã có X, Y. Khung xem trước **chưa có nền bản đồ**.

Cách đổi (`ldcad/core/toa_do.py`, viết bằng công thức, không cần thư viện ngoài): kinh/vĩ độ WGS-84 → tọa độ không gian → 7 tham số sang VN-2000 → phép chiếu hình trụ ngang (múi 3° k0 = 0,9999; múi 6° k0 = 0,9996; Y cộng 500 km). File `samples/mau_toa_do.kml` là 10 điểm **giả** khớp tên 10 cột của số liệu mẫu, dùng với kinh tuyến trục 106°30'.

**Nguồn số liệu và mức đã kiểm chứng** (đọc ngày 06/12/2026; chi tiết trong `THAM_SO_NGUON` của `ldcad/core/toa_do.py`):

| Số liệu | Nguồn | Mức kiểm chứng |
|---|---|---|
| 7 tham số tính chuyển WGS-84 ↔ VN-2000 | Quyết định 05/2007/QĐ-BTNMT ngày 27/02/2007, Điều 1 (hiệu lực 29/4/2007; có tên trong danh mục văn bản còn hiệu lực tính đến 01/10/2026) | Giá trị: **đã kiểm chứng** (bản trên chinhphu.vn + EPSG v12.029, phép chuyển EPSG:6960). Hiệu lực: đọc qua trang thứ cấp |
| Chiều tính và quy ước góc xoay | Quyết định không in công thức; lấy theo EPSG:6960 (Coordinate Frame) và công thức của Công văn 1123/ĐĐBĐ-CNTĐ ngày 26/10/2007 được trích trong bài báo chuyên ngành | **Chưa đọc được bản gốc công văn.** Kết quả trùng PROJ 9.8.1 dưới 0,001 mm (206 điểm) và trùng điểm thử đăng trên Tạp chí Khoa học Đo đạc và Bản đồ số 28 (6/2016) dưới 1 mm. Nếu quy ước ngược lại: lệch khoảng 0,76 m |
| Ellipsoid, k0, Y cộng 500 km | Thông tư 973/2001/TT-TCĐC; Thông tư 26/2024/TT-BTNMT Điều 3, Điều 5 | Đọc qua trang thứ cấp; khớp định nghĩa của EPSG |
| Kinh tuyến trục theo tỉnh (63 tỉnh cũ) | Phụ lục số 01 Thông tư 26/2024/TT-BTNMT (trùng Phụ lục số 02 Thông tư 25/2014/TT-BTNMT và Thông tư 973/2001/TT-TCĐC) | Ba bản đọc qua trang thứ cấp, chưa đối chiếu Công báo; **khớp toàn bộ** với bảng 34 tỉnh tại Điều 8 khoản 5 Thông tư 23/2025/TT-BNNMT (đọc trực tiếp bản PDF của Bộ) |

- Danh sách trong hộp thoại ghi theo **tên tỉnh trước 01/7/2025**: sau sáp nhập, Thông tư 23/2025/TT-BNNMT giữ nguyên kinh tuyến trục đã dùng, nên một tỉnh mới có thể có 2–3 kinh tuyến trục (vd Phú Thọ: 104°45', 105°00', 106°00'); chọn theo tỉnh cũ mới ra đúng một giá trị.
- Bảng này là quy định cho **bản đồ địa chính**. Bảng "34 tỉnh, mỗi tỉnh một kinh tuyến trục" đăng trên nhiều trang đo đạc là của bản đồ hành chính (Thông tư 24/2025/TT-BNNMT) – khác bảng địa chính ở một số tỉnh, không dùng cho việc này.
- Số liệu khảo sát công trình có thể dùng kinh tuyến trục khác bảng; luôn theo đúng tài liệu được cấp.

> **Giới hạn:** tọa độ lấy từ Google Earth hoặc máy GPS cầm tay chỉ chính xác cỡ vài mét – đủ dựng mặt bằng sơ bộ, **không thay cho số liệu khảo sát đo đạc**. Kinh tuyến trục phải đúng với hệ tọa độ của bản đồ địa chính nơi làm công trình; chọn sai thì cả tuyến lệch hàng trăm mét mà hình dạng vẫn đúng.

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

`templates/cong_ty.xlsx`: tên công ty, đơn vị cấp trên, 4 chức danh và họ tên. **Tên công ty mặc định để trống** – bản vẽ đứng tên công ty nào thì điền khi in (ghi theo Giấy chứng nhận đăng ký doanh nghiệp), trong file Excel này hoặc bấm đúp vào khung tên trong AutoCAD. Chức danh *Giám đốc – C.N.T.K – C.T.T.K.Đ – Kiểm tra* là giả định theo bản vẽ mẫu, họ tên để trống.

## Hồ sơ nộp: CAD + PDF

- **CAD**: file DXF, Layout `A3_MAT_BANG` (bộ hồ sơ: mọi layout `00_…`, `01_…`) đã cài sẵn trang in *DWG To PDF.pc3 – ISO full bleed A3 – monochrome.ctb – tỷ lệ 1:1*. Trong AutoCAD mở Layout, Plot hoặc Publish là ra PDF đúng khổ. Cần DWG thì mở DXF và Save As DWG.
- **PDF**: nút *Xuất PDF mặt bằng* (hoặc `--pdf`) xuất thẳng PDF vector A3, kèm DXF cùng tên để hai bản luôn khớp nhau; bộ hồ sơ ra một PDF nhiều trang.

## Nạp thư viện bản vẽ chi tiết (DWG / DXF cũ)

```
python -m ldcad.thu_vien dau_vao/02_thu_vien_ban_ve_chi_tiet -o output/thu_vien --dwg2dxf <đường dẫn bộ chuyển DWG>
```

Mỗi file (xà, móng, tiếp địa, sơ đồ cột...) được: chuyển DWG → DXF, **đổi chữ VNI / TCVN3 sang Unicode** (kiểu chữ về Arial / Times), lưu bản DXF Unicode, dựng ảnh xem trước và ghi một dòng vào `danh_muc_thu_vien.xlsx`. File gốc không bị sửa; kết quả nằm trong `output/` (không đưa lên GitHub).

- File `.dxf` đọc trực tiếp. File `.dwg` cần một chương trình chuyển DWG → DXF. Nên dùng **`dwg2dxf_acs`** (mã nguồn trong `cong_cu/dwg2dxf_acs`, dựa trên thư viện mã nguồn mở ACadSharp, giấy phép MIT). Dựng một lần, cần .NET SDK 8:

  ```
  dotnet build cong_cu/dwg2dxf_acs -c Release -o <thư mục đặt bộ chuyển>
  ```

  rồi chỉ `--dwg2dxf` tới file `dwg2dxf_acs` (Windows: `dwg2dxf_acs.exe`) trong thư mục đó. Chạy thử ngày 06/12/2026 trên 18 file thư viện DWG đời 2004 / 2007: đọc được cả 18. `dwg2dxf` của LibreDWG vẫn dùng được (cùng cách gọi) nhưng chỉ đọc được 10/18 file và làm sai thứ tự các ghi chú dài.
- Bộ chuyển nào cũng có thể đọc thiếu: file giải mã hỏng thì danh mục ghi *LỖI* – khi đó mở file trong AutoCAD, *Save As → DXF* rồi nạp lại. File đọc được nhưng bộ chuyển đổi có báo lỗi thì danh mục ghi rõ "phải đối chiếu ảnh với bản gốc". **Ảnh xem trước luôn phải được người thiết kế đối chiếu với bản gốc trước khi dùng.**
- Khung tên dạng xref (tham chiếu file khác) không đi theo bản vẽ – ảnh xem trước sẽ không có khung.
- Chưa xử lý: phông SHX gõ kiểu phím số (chữ lưu dạng `Thi36t k36`), ảnh OLE dán trong bản vẽ.

## Cấu trúc

```
ldcad/core/     mô hình dữ liệu, đọc/ghi Excel, kiểm tra, bảng vật liệu (bom.py), bảng kê cột (bang_ke.py),
                nhập tọa độ KML/Excel + đổi WGS-84 -> VN-2000 (toa_do.py)
ldcad/drawing/  plan.py = vẽ tuyến + layout; ho_so.py = bộ hồ sơ nhiều tờ; bang.py = vẽ bảng lên tờ A3;
                quy_cach/ = bộ quy cách từng Điện lực (nét, ký hiệu, nhãn, khung tên)
ldcad/app/      giao diện PySide6
ldcad/thu_vien.py  nạp thư viện bản vẽ chi tiết DWG/DXF cũ (chuyển chữ sang Unicode, ảnh, danh mục)
cong_cu/dwg2dxf_acs/  bộ chuyển DWG -> DXF (C#, thư viện ACadSharp) dùng cho bước nạp thư viện
templates/      cau_hinh.xlsx = ngưỡng kiểm tra; cong_ty.xlsx = hồ sơ đơn vị thiết kế (Excel, tự sửa)
dau_vao/        nơi để file của công ty (logo, thư viện DWG, công trình mẫu, mẫu Điện lực) – KHÔNG đưa lên GitHub
samples/        số liệu mẫu (số liệu GIẢ để chạy thử): mau_10_cot.xlsx, mau_toa_do.kml
tests/          kiểm tra tự động: python -m pytest
```
