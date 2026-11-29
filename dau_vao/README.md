# Thư mục nhận file đầu vào

Nơi để các file của công ty mà phần mềm cần đọc. **Nội dung thư mục này không được đưa lên GitHub**
(đã chặn trong `.gitignore`), chỉ có khung thư mục và file hướng dẫn này được lưu.

| Thư mục | Để file gì | Định dạng |
|---|---|---|
| `01_khung_ten_logo/` | Logo công ty, khung tên bản vẽ của công ty | Logo: PNG/SVG/DWG. Khung tên: DWG + DXF |
| `02_thu_vien_ban_ve_chi_tiet/` | Bản vẽ chi tiết điển hình: xà, móng, tiếp địa, biển báo... | DWG + DXF, **mỗi mã vật tư một file, tên file = mã** (vd `XDB-22.dxf`, `MT-4.dxf`) |
| `03_cong_trinh_mau/<tên công trình>/` | Số liệu một công trình thật để chạy thử: `ban_do_nen/`, `khao_sat/`, `ho_so_da_duyet/` | Bản đồ: DGN/DWG/DXF. Khảo sát: TXT/CSV/DWG. Hồ sơ: PDF |
| `04_mau_dien_luc/` | Bản vẽ mẫu, quy định trình bày của từng Điện lực | PDF/DWG |

## Lưu ý khi gửi file CAD

- Phần mềm đọc được **DXF**, không đọc trực tiếp DWG/DGN. Với mỗi file DWG, lưu thêm một bản DXF
  (AutoCAD: Save As → *AutoCAD 2013 DXF*). Giữ cả file gốc để đối chiếu.
- Bản đồ địa chính và số liệu khảo sát: ghi rõ hệ tọa độ (VN-2000, kinh tuyến trục, múi chiếu).
- File khảo sát dạng bảng: mỗi dòng một điểm – số hiệu, X (Bắc), Y (Đông), cao độ, mã/ghi chú.
- Không sửa, không ghi đè file gốc trong thư mục này; phần mềm chỉ đọc.

## Bảo mật

Bản đồ địa chính, số liệu khảo sát, hồ sơ đã phê duyệt (có tên, chữ ký, con dấu) là tài liệu không
công khai. Không đưa các file này lên kho GitHub khi kho đang ở chế độ công khai.
