"""Đọc file cấu hình quy tắc (templates/cau_hinh.xlsx).

Kỹ sư tự sửa giá trị trong Excel, không cần sửa code.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook, load_workbook

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"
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
