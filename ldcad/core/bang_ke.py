"""Bảng kê cột: mỗi vị trí cột một dòng – số hiệu, loại cột, chức năng, khoảng cột, cộng dồn,
góc lái, tọa độ VN-2000, móng, xà, tiếp địa.

Số liệu lấy thẳng từ tuyến đã nhập, không tính toán gì thêm:
- khoảng cột, cộng dồn: cùng cách làm tròn với bảng liệt kê vật liệu để hai bảng luôn khớp nhau;
- góc lái: tính từ hình học tuyến (tọa độ hoặc khoảng cột + góc lái đã nhập), ghi độ–phút,
  tách cột Trái / Phải; góc dưới 5 phút không ghi;
- tọa độ: chỉ ghi khi MỌI cột đều có X, Y (VN-2000). Tuyến nhập theo khoảng cột + góc lái thì để trống.
"""
from __future__ import annotations

from openpyxl.styles import Alignment, Font

from .bom import _KHUNG, _PHONG, _ghi_dau_bang, _so_hien, _them_cong_trinh, _trang_in_a3
from .models import DuAn, Tuyen

TIEU_DE = "BẢNG KÊ CỘT"
# (tiêu đề nhóm, [(tiêu đề con, khóa, độ rộng)]) – dùng chung cho sheet Excel và tờ bảng trên bản vẽ
CAU_TRUC = [
    ("STT", [("", "stt", 6)]),
    ("Số hiệu cột", [("", "ten", 11)]),
    ("Loại cột", [("", "loai_cot", 16)]),
    ("Chức năng", [("", "chuc_nang", 13)]),
    ("Trạng thái cột", [("", "trang_thai", 12)]),
    ("Khoảng cột (m)", [("", "khoang_cot", 10)]),
    ("Cộng dồn (m)", [("", "cong_don", 10)]),
    ("Góc lái", [("Trái", "goc_trai", 10), ("Phải", "goc_phai", 10)]),
    ("Tọa độ VN-2000 (m)", [("X (Bắc)", "x", 16), ("Y (Đông)", "y", 15)]),
    ("Móng", [("", "mong", 13)]),
    ("Xà", [("", "xa", 16)]),
    ("Tiếp địa", [("", "tiep_dia", 11)]),
    ("Ghi chú", [("", "ghi_chu", 32)]),
]
GHI_CHU_KHONG_TOA_DO = ("Tuyến nhập theo khoảng cột và góc lái, chưa có tọa độ VN-2000 của các cột "
                        "nên bảng không ghi tọa độ.")


GOC_NHO_NHAT_PHUT = 5      # góc lái nhỏ hơn mức này (phút) coi là tuyến thẳng, không ghi


def do_phut(goc: float) -> str:
    """Góc (độ thập phân, lấy trị tuyệt đối) -> 'độ°phút\'' làm tròn tới phút.
    Dưới 5 phút -> '': tọa độ làm tròn tới cm đã đủ sinh ra góc lệch cỡ 1 phút ở khoảng cột ngắn,
    ghi ra chỉ gây nhiễu."""
    phut = round(abs(goc) * 60)
    if phut < GOC_NHO_NHAT_PHUT:
        return ""
    return f"{phut // 60}°{phut % 60:02d}'"


def lap_bang_ke_cot(tuyen: Tuyen) -> list[dict]:
    """Mỗi cột một dòng (dict theo khóa của CAU_TRUC)."""
    kc = [None] + tuyen.khoang_cot_thuc()
    goc = tuyen.goc_lai_thuc()
    co_xy = tuyen.dung_xy()
    cong_don = 0.0
    dong = []
    for i, c in enumerate(tuyen.cot):
        kc_ghi = _so_hien(kc[i]) if i > 0 else None
        if i > 0:
            cong_don += kc_ghi
        dong.append({
            "stt": i + 1, "ten": c.ten, "loai_cot": c.loai_cot, "chuc_nang": c.chuc_nang,
            "trang_thai": c.trang_thai,
            "khoang_cot": kc_ghi,
            "cong_don": _so_hien(cong_don) if i > 0 else None,
            "goc_trai": do_phut(goc[i]) if goc[i] < 0 else "",
            "goc_phai": do_phut(goc[i]) if goc[i] > 0 else "",
            "x": round(float(c.x), 3) if co_xy else None,
            "y": round(float(c.y), 3) if co_xy else None,
            "mong": c.mong or ("Hiện có" if c.trang_thai == "Hiện có" else ""),
            "xa": c.xa, "tiep_dia": c.tiep_dia, "ghi_chu": c.ghi_chu,
        })
    return dong


def dong_tong(tuyen: Tuyen) -> str:
    """Dòng tổng dưới bảng: số vị trí cột và chiều dài tuyến (= cộng dồn của cột cuối)."""
    dong = lap_bang_ke_cot(tuyen)
    dai = dong[-1]["cong_don"] if len(dong) > 1 else 0
    return f"Tổng: {len(dong)} vị trí cột; chiều dài tuyến {str(dai).replace('.', ',')} m."


def ghi_chu_bang_ke(du_an: DuAn) -> list[str]:
    """Các dòng ghi dưới bảng kê cột."""
    kq = []
    for t in du_an.tuyen:
        if not t.cot:
            continue
        ten = f"{t.ten} – " if len(du_an.tuyen) > 1 else ""
        kq.append(ten + dong_tong(t))
    if any(t.cot and not t.dung_xy() for t in du_an.tuyen):
        kq.append(GHI_CHU_KHONG_TOA_DO)
    if any(t.dung_xy() for t in du_an.tuyen):
        kq.append("Hệ tọa độ: " + (du_an.thong_tin.he_toa_do or
                                   "[cần điền] kinh tuyến trục, múi chiếu (ô 'Hệ tọa độ' của dự án)") + ".")
    kq.append("Khoảng cột tính từ cột liền trước. Góc lái ghi độ–phút, làm tròn tới phút; "
              f"dưới 0°{GOC_NHO_NHAT_PHUT:02d}' coi là tuyến thẳng, không ghi.")
    return kq


def ghi_sheet_bang_ke(ws, du_an: DuAn) -> None:
    """Sheet 'BangKeCot' trong file bảng Excel: in A3 ngang, lặp tiêu đề mỗi trang."""
    khoa = _ghi_dau_bang(ws, _them_cong_trinh(TIEU_DE, du_an), CAU_TRUC)
    n = len(khoa)
    r = 4
    nhieu_tuyen = len(du_an.tuyen) > 1
    for stt, tuyen in enumerate(du_an.tuyen, start=1):
        if nhieu_tuyen:                              # dòng nhóm theo tuyến / lộ
            ws.cell(r, 1, f"{stt}. {tuyen.ten.upper()}")
            for c in range(1, n + 1):
                ws.cell(r, c).border = _KHUNG
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=n)
            ws.cell(r, 1).font = Font(name=_PHONG, size=11, bold=True)
            ws.row_dimensions[r].height = 20
            r += 1
        for d in lap_bang_ke_cot(tuyen):
            for c, k in enumerate(khoa, start=1):
                o = ws.cell(r, c, d[k])
                if isinstance(d[k], str) and d[k].startswith("="):
                    o.data_type = "s"
                if k in ("x", "y"):
                    o.number_format = "0.00#"
                o.font = Font(name=_PHONG, size=11)
                o.border = _KHUNG
                o.alignment = Alignment(horizontal="left" if k == "ghi_chu" else "center",
                                        vertical="center", shrink_to_fit=True)
            ws.row_dimensions[r].height = 20
            r += 1
    r += 1
    for s in ghi_chu_bang_ke(du_an):
        o = ws.cell(r, 1, s)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=n)
        o.font = Font(name=_PHONG, size=10, italic=True)
        r += 1
    ws.freeze_panes = "A4"
    _trang_in_a3(ws, "2:3")
