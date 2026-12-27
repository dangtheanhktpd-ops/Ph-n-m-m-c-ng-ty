# Sửa Ảnh – chỉnh ảnh, tách dấu / chữ ký, dán vào PDF

Phần mềm sửa ảnh chạy ngay trong trình duyệt, **không cần cài đặt**: chỉ có một file
[`SuaAnh.html`](SuaAnh.html) (khoảng 2,5 MB). Tải file về máy, bấm đúp là mở bằng Chrome hoặc Edge.
Không cần mạng. Ảnh và PDF được xử lý ngay trên máy, không gửi đi đâu.

## Làm được gì

| Việc | Cách làm |
|---|---|
| **Tách dấu / chữ ký ra nền trong suốt** | Mở ảnh scan hoặc PDF → kéo chọn quanh dấu, chữ ký → nút xanh **Tách dấu / chữ ký**. Tự nhận dấu đỏ, mực xanh, hoặc lấy cả hai và bỏ chữ đen. Tự bỏ vết mờ lẻ của bản scan |
| **Dán sang file khác** | Hình đã tách nằm trong **Kho dấu, chữ ký**. Mở PDF khác → bấm hình trong kho → kéo tới chỗ cần đặt. Hình ra đúng cỡ thật (mm) |
| **Đưa vào Word** | Tệp → *Lưu lớp đang chọn thành PNG nền trong suốt* (file có ghi dpi nên chèn vào Word ra đúng cỡ) |
| **Xuất PDF giữ nguyên khổ trang** | Trang chỉ dán thêm dấu / chữ ký / chữ: nội dung gốc giữ nguyên (chữ vẫn bôi đen, tìm kiếm được). Trang bị sửa trực tiếp trên ảnh: thay bằng ảnh đúng khổ đó |
| **Dán một dấu lên nhiều trang** | Đặt dấu / chữ ký ở một trang, chọn lớp đó → Trang → *Dán lớp đang chọn lên nhiều trang*. Hình chỉ nhúng một lần nên file không phình theo số trang |
| **Dấu giáp lai** | Đặt con dấu lên trang → Trang → *Đóng dấu giáp lai bằng lớp đang chọn*: con dấu chia thành các dải dọc, mỗi trang một dải sát mép phải (mặc định mỗi dấu tối đa 5 trang, ở giữa mép phải; đổi được) |
| **Trang PDF** | Xoay (không mất chất lượng), xóa, đổi thứ tự, chèn trang từ file PDF / ảnh khác, thêm trang trắng, tách vài trang ra file riêng |
| **Lưu dở, làm tiếp** | Tệp → *Lưu bản đang sửa (.suaanh)* giữ đủ trang và các lớp; mở lại bằng nút Mở |
| **Mở file Photoshop (.psd)** | Mỗi lớp của Photoshop thành một lớp: giữ tên, vị trí, độ rõ, ẩn/hiện, nhóm, mặt nạ lớp, 16 kiểu hòa trộn thông dụng |
| Sửa ảnh thường | Cắt xén, đổi kích thước, xoay, lật, sáng / tương phản, làm trắng nền giấy, đen trắng, làm nét, làm mờ |
| Xóa nền một màu | Công cụ *Chọn theo màu* (W) → bấm vào nền → Delete |
| Vẽ, tẩy, che vết bẩn, thêm chữ | Bút (B), Tẩy (E), Sao chép vùng (S), Chữ (T) |
| Nhiều lớp | Thêm, ẩn, khóa, đổi thứ tự, độ rõ, hòa trộn *Nhân* (dấu đóng đè lên chữ ký như dấu thật) |
| Hoàn tác | Ctrl+Z / Ctrl+Y, tới 40 bước |

Mở được: JPG, PNG, BMP, GIF, WebP, PDF (kể cả PDF có mật khẩu mở), PSD, và bản đang sửa `.suaanh`. Lưu ra: PNG, JPG, PDF, `.suaanh`.
File gốc không bao giờ bị ghi đè: bản đã sửa luôn là file mới, tên có đuôi `_da-sua`.

## Chưa làm được (so với Photoshop CS6)

- Chưa mở được TIFF, HEIC. Chưa lưu ra PSD (chỉ mở).
- PSD: chưa dựng được lớp hiệu chỉnh màu, hiệu ứng lớp (bóng đổ, viền…), mặt nạ cắt và vài kiểu hòa trộn ít dùng; gặp các thứ này phần mềm hỏi mở từng lớp hay mở ảnh ghép sẵn của Photoshop. Chữ trong PSD mở ra là hình, không sửa nội dung được.
- Tài liệu có thêm / bớt / đổi thứ tự trang hoặc ghép từ nhiều file: khi xuất, mục lục (bookmark) và trường biểu mẫu của file gốc không còn. Chỉ dán dấu, xoay trang thì vẫn giữ.
- Chưa có: xóa nền ảnh chụp người/vật tự động, chọn vùng tự do (lasso), mặt nạ lớp, đường cong màu, bộ lọc nghệ thuật.
- Chữ thêm vào PDF được lưu thành hình (nét ở 200 dpi), không phải chữ bôi đen được.
- PDF có khóa sửa / mật khẩu: xuất ra được nhưng mọi trang thành ảnh.
- PDF có **chữ ký số**: sửa xong thì chữ ký số mất hiệu lực (phần mềm có cảnh báo khi mở).
- Tách riêng dấu ở chỗ chữ ký đè lên thì dấu bị khuyết nét (nên tách cả khối dấu + chữ ký). Chữ ký mực đen lẫn với chữ in đen thì phải tẩy tay phần chữ in.
- Chỉ thử trên Chromium (cùng nhân với Chrome, Edge). Chưa thử Firefox, Safari.

## Lưu ý khi dùng dấu, chữ ký dạng hình

Hình dấu, chữ ký dán vào file chỉ là hình ảnh. Văn bản cần giá trị pháp lý của bản điện tử thì dùng chữ ký số.
Kho dấu lưu trong trình duyệt của máy đang dùng; ai dùng chung máy và trình duyệt đó cũng mở được kho.

## Dành cho người sửa mã

```
sua_anh/
  SuaAnh.html        bản dựng sẵn, giao cho người dùng
  dung.py            ghép src/ + vendor/ thành SuaAnh.html   (python sua_anh/dung.py)
  src/khung.html     khung trang
  src/giao_dien.css  giao diện
  src/js/01..99      mã phần mềm (JavaScript thuần, không dùng framework)
  vendor/            pdf.js 3.11.174 (Apache-2.0), pdf-lib 1.17.1 (MIT), ag-psd 34.4.1 (MIT, đã gộp pako và base64-js), kèm giấy phép
  kiem_thu/          bài thử tự động bằng trình duyệt thật: chay_thu.js (mốc 1), chay_thu_moc2.js (mốc 2)
```

Sửa mã trong `src/` rồi chạy `python sua_anh/dung.py`. Chạy thử: `node sua_anh/kiem_thu/chay_thu.js` và `node sua_anh/kiem_thu/chay_thu_moc2.js`
(cần Node.js và Playwright có sẵn Chromium). Bài thử tự tạo ảnh scan giả và PDF giả, thao tác bằng chuột và bàn phím,
rồi đối chiếu file xuất ra: khổ trang, vị trí và cỡ dấu, dpi, hoàn tác.

Kho mã này công khai: **không đưa ảnh dấu, chữ ký hay tài liệu thật vào đây**, kể cả làm dữ liệu thử.

pdf.js 3.11.174 có lỗi bảo mật CVE-2024-4367; phần mềm đã tắt `isEvalSupported` theo hướng dẫn khắc phục của Mozilla.
Không dùng bản 4.x vì bản đó không nhúng được vào một file HTML mở trực tiếp từ ổ đĩa.

`vendor/ag-psd.min.js` dựng từ gói npm `ag-psd` bằng esbuild:
`esbuild node_modules/ag-psd/dist/index.js --bundle --minify --format=iife --global-name=agPsd --platform=browser --target=es2017`.
Lưu ý: danh sách lớp thư viện trả về xếp từ dưới lên (đã đối chiếu với file do Photoshop tạo), khác với ghi chú trong tài liệu của thư viện.

Cấu trúc file `.suaanh`: 8 byte đánh dấu `SUAANH\x01\n`, 4 byte độ dài phần mô tả, phần mô tả JSON, rồi dữ liệu nhị phân (file PDF gốc, ảnh PNG của từng lớp). Xem `src/js/09_du_an.js`.
