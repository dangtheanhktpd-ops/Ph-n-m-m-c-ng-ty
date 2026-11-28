"""Bảng thống kê vật tư sơ bộ (mốc 1: đếm theo số liệu nhập)."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from .models import DuAn


def lap_bang_vat_tu(du_an: DuAn, cfg: dict[str, float]) -> list[tuple[str, str, str, float]]:
    """Trả về danh sách (nhóm, tên vật tư, đơn vị, số lượng)."""
    dong: list[tuple[str, str, str, float]] = []
    for tuyen in du_an.tuyen:
        for nhom, attr, dv in (("Cột", "loai_cot", "cột"), ("Xà", "xa", "bộ"),
                               ("Móng", "mong", "móng"), ("Tiếp địa", "tiep_dia", "bộ")):
            dem = Counter(getattr(c, attr) for c in tuyen.cot if getattr(c, attr))
            for ten, sl in sorted(dem.items()):
                dong.append((nhom, ten, dv, float(sl)))
        # dây dẫn: cộng theo loại dây của từng khoảng cột (trống = dây dẫn chung của dự án)
        so_pha = du_an.thong_tin.so_pha
        theo_loai: dict[str, float] = {}
        for c, d in zip(tuyen.cot[1:], tuyen.khoang_cot_thuc()):
            loai = c.day or du_an.thong_tin.day_dan
            theo_loai[loai] = theo_loai.get(loai, 0.0) + d
        for loai, dai in theo_loai.items():
            dong.append(("Dây dẫn", loai, "m", round(dai * so_pha * cfg["he_so_day"], 1)))
    return dong


def ghi_bang_vat_tu(du_an: DuAn, cfg: dict[str, float], path: str | Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "VatTu"
    ws.append([f"BẢNG THỐNG KÊ VẬT TƯ SƠ BỘ – {du_an.thong_tin.ten_cong_trinh}"])
    ws.append(["STT", "Nhóm", "Tên vật tư", "Đơn vị", "Số lượng"])
    for c in ws[1] + ws[2]:
        c.font = Font(bold=True)
    for i, (nhom, ten, dv, sl) in enumerate(lap_bang_vat_tu(du_an, cfg), start=1):
        ws.append([i, nhom, ten, dv, sl])
    ws.append([])
    ws.append(["Ghi chú: dây dẫn = chiều dài tuyến × số pha × hệ số dây "
               f"({cfg['he_so_day']:g}, giả định – cần xác minh). Chưa gồm phụ kiện, sứ, khóa néo."])
    for col, w in zip("ABCDE", (6, 12, 30, 8, 12)):
        ws.column_dimensions[col].width = w
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return Path(path)
