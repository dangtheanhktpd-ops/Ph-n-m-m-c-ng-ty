"""Đọc file cấu hình: quy tắc kiểm tra (templates/cau_hinh.xlsx) và
hồ sơ đơn vị thiết kế cho khung tên (templates/cong_ty.xlsx).

Kỹ sư tự sửa giá trị trong Excel, không cần sửa code.
"""
from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook


def thu_muc_goc() -> Path:
    """Thư mục chứa templates/, samples/: bản đóng gói (.exe) thì là thư mục đặt file LDCAD.exe
    (để kỹ sư tự sửa các file Excel cấu hình), chạy từ mã nguồn thì là thư mục dự án."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def chuan_bi_dau_ra() -> None:
    """Cho chương trình in được tiếng Việt ở mọi cửa sổ lệnh Windows; bản .exe không có cửa sổ
    lệnh (stdout rỗng) thì bỏ phần in đi thay vì lỗi."""
    import os

    for ten in ("stdout", "stderr"):
        luong = getattr(sys, ten)
        if luong is None:
            setattr(sys, ten, open(os.devnull, "w", encoding="utf-8"))
            continue
        try:
            luong.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


TEMPLATES = thu_muc_goc() / "templates"
CAU_HINH_FILE = TEMPLATES / "cau_hinh.xlsx"

# Giá trị mặc định: GIẢ ĐỊNH cho mốc 1, chưa đối chiếu quy phạm -> [cần xác minh]
MAC_DINH = {
    "kc_toi_da": (120.0, "m", "Khoảng cột tối đa cho phép [cần xác minh theo quy phạm/thiết kế điển hình]"),
    "kc_canh_bao_ngan": (20.0, "m", "Khoảng cột ngắn bất thường, cảnh báo nhập sai"),
    "goc_toi_da_cot_do": (5.0, "độ", "Góc lái lớn hơn mức này không dùng cột đỡ [cần xác minh]"),
    "kc_neo_toi_da": (1000.0, "m", "Chiều dài tối đa giữa hai cột néo liên tiếp [cần xác minh]"),
    "he_so_day": (1.02, "", "Hệ số chiều dài dây (võng + dự phòng) [cần xác minh]"),
}


def tao_file_mac_dinh(path: Path = CAU_HINH_FILE) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "QuyTac"
    ws.append(["Mã", "Giá trị", "Đơn vị", "Ghi chú"])
    for k, (v, dv, gc) in MAC_DINH.items():
        ws.append([k, v, dv, gc])
    for col, w in zip("ABCD", (22, 10, 8, 80)):
        ws.column_dimensions[col].width = w
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def doc_cau_hinh(path: Path = CAU_HINH_FILE) -> dict[str, float]:
    cfg = {k: v[0] for k, v in MAC_DINH.items()}
    if not Path(path).exists():
        return cfg
    ws = load_workbook(path, data_only=True)["QuyTac"]
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and row[0] in cfg and row[1] is not None:
            cfg[row[0]] = float(row[1])
    return cfg


# ---------------- hồ sơ đơn vị thiết kế (khung tên) ----------------
CONG_TY_FILE = TEMPLATES / "cong_ty.xlsx"
SO_CHUC_DANH = 4
# Tên đơn vị thiết kế ĐỂ TRỐNG: bản vẽ đứng tên công ty nào thì điền khi in (trong file Excel này
# hoặc bấm đúp vào khung tên trong AutoCAD), ghi đúng theo Giấy chứng nhận đăng ký doanh nghiệp.
# Chức danh là GIẢ ĐỊNH theo bản vẽ mẫu – chỉnh theo thực tế.
CONG_TY_MAC_DINH = {
    "ten_cong_ty": "",
    "don_vi_cap_tren": "",
    "chuc_danh": ["Giám đốc", "C.N.T.K", "C.T.T.K.Đ", "Kiểm tra"],
    "ho_ten": ["", "", "", ""],
}


def tao_file_cong_ty(path: Path = CONG_TY_FILE, du_lieu: dict | None = None) -> Path:
    d = du_lieu or CONG_TY_MAC_DINH
    wb = Workbook()
    ws = wb.active
    ws.title = "CongTy"
    ws.append(["Mục", "Giá trị", "Ghi chú"])
    ws.append(["Tên công ty", d["ten_cong_ty"],
               "Để trống = khung tên để trống. Khi điền: ghi theo Giấy chứng nhận đăng ký doanh nghiệp"])
    ws.append(["Đơn vị cấp trên", d["don_vi_cap_tren"], "Để trống nếu không có"])
    for i in range(SO_CHUC_DANH):
        ws.append([f"Chức danh {i + 1}", d["chuc_danh"][i],
                   "C.N.T.K = chủ nhiệm thiết kế; C.T.T.K.Đ = chủ trì thiết kế điện" if i == 1 else ""])
    for i in range(SO_CHUC_DANH):
        ws.append([f"Họ tên {i + 1}", d["ho_ten"][i], "Để trống thì khung tên để trống" if i == 0 else ""])
    for col, w in zip("ABC", (18, 44, 60)):
        ws.column_dimensions[col].width = w
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def doc_cong_ty(path: Path = CONG_TY_FILE) -> dict:
    """Hồ sơ đơn vị thiết kế. Không có file -> rỗng (khung tên để trống).
    File hỏng / sai cấu trúc -> {"_loi": lý do}: khung tên để trống, phần mềm vẫn chạy và báo lỗi."""
    if not Path(path).exists():
        return {}
    try:
        ws = load_workbook(path, data_only=True)["CongTy"]
        gt = {str(r[0]).strip(): ("" if len(r) < 2 or r[1] is None else str(r[1]).strip())
              for r in ws.iter_rows(min_row=2, values_only=True) if r and r[0]}
    except Exception as e:  # noqa: BLE001 – file do người dùng sửa, lỗi nào cũng không được làm sập
        return {"_loi": f"Không đọc được {Path(path).name} (cần sheet 'CongTy'): {e}"}
    return {
        "ten_cong_ty": gt.get("Tên công ty", ""),
        "don_vi_cap_tren": gt.get("Đơn vị cấp trên", ""),
        "chuc_danh": [gt.get(f"Chức danh {i + 1}", "") for i in range(SO_CHUC_DANH)],
        "ho_ten": [gt.get(f"Họ tên {i + 1}", "") for i in range(SO_CHUC_DANH)],
    }
