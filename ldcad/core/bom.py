"""Bảng vật liệu.

1. LIỆT KÊ VẬT LIỆU TỪNG VỊ TRÍ CỘT – dựng theo bảng trong bộ bản vẽ mẫu khu vực Thái Nguyên
   (phần đường dây hạ áp): số cột hiện trạng / mới, trạng thái, loại dây XDM / hiện trạng (thu hồi),
   khoảng cột, cộng dồn, loại cột XDM / hiện trạng, móng, gông cột – phụ kiện, kẹp – cách điện,
   ghíp đấu, bịt đầu cáp, cắt phá hoàn trả, tiếp địa. In A3 ngang, lặp tiêu đề mỗi trang.
   Đường dây trung áp: cùng cách trình bày, nhóm cột vật tư lấy theo bảng mặt cắt dọc của bộ mẫu
   (xà, cổ dề/giằng cột, cầu dao cách ly, cách điện, phụ kiện) – bộ mẫu không có bảng riêng cho trung áp.

2. TỔNG HỢP KHỐI LƯỢNG – cộng theo mã vật tư. Quy ước đọc ô vật tư:
   - số đứng liền trước mã là số lượng: "2KH4x120" = 2 × KH4x120; "2LT10" = cột đôi = 2 cột LT10;
   - nhiều mã nối bằng dấu "+": "3CN-35+2SĐ-35".
   Đây là bảng SƠ BỘ để đối chiếu, kỹ sư phải soát trước khi đưa vào dự toán.
"""
from __future__ import annotations

import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

from .dien_ap import nhom_dien_ap
from .models import DuAn, Tuyen

TRANG_THAI_DAY_GHI = {"Hiện có": "hiện có", "Sửa chữa": "cải tạo", "Xây mới": "xây dựng mới"}
KHONG_TINH = {"", "hiện có", "tận dụng", "cột tba"}     # chữ trong ô vật tư không phải mã vật tư

# ---- cấu trúc cột của bảng liệt kê: (tiêu đề nhóm, [(tiêu đề con, khóa, độ rộng)]) ----
_DAU = [
    ("Số cột", [("Số cột hiện trạng", "ten_cu", 15), ("số cột mới", "ten", 9)]),
    ("Trạng thái", [("", "trang_thai", 14)]),
    ("Loại dây", [("XDM", "day_moi", 26), ("Hiện trạng (thu hồi)", "day_cu", 15)]),
    ("Khoảng cột (m)", [("", "khoang_cot", 8)]),
    ("Cộng dồn (m)", [("", "cong_don", 8)]),
    ("Loại cột", [("XDM", "cot_moi", 22), ("Hiện trạng", "cot_cu", 12)]),
    ("Móng", [("", "mong", 13)]),
]
_HA_AP = _DAU + [
    ("Gông cột, phụ kiện", [("", "co_de", 12), ("", "phu_kien", 11), ("", "bien_bao", 10)]),
    ("Kẹp treo, hãm cáp, cách điện", [("", "kep", 11), ("", "cach_dien", 11)]),
    ("Ghíp đấu", [("", "ghip", 12)]),
    ("Bịt đầu cáp", [("", "bit_dau_cap", 11)]),
    ("Cắt phá hoàn trả bê tông + chụp đầu cột", [("", "cat_pha", 16)]),
    ("Tiếp địa", [("", "tiep_dia", 9)]),
]
_TRUNG_AP = _DAU + [
    ("Xà", [("", "xa", 18)]),
    ("Cổ dề, giằng cột", [("", "co_de", 13)]),
    ("Cầu dao cách ly", [("", "cau_dao", 12)]),
    ("Cách điện", [("", "cach_dien", 17)]),
    ("Phụ kiện", [("", "phu_kien", 13), ("", "bien_bao", 10)]),
    ("Tiếp địa", [("", "tiep_dia", 9)]),
]

# nhóm vật tư trong bảng tổng hợp: (tên nhóm, khóa trong dòng liệt kê, đơn vị)
_NHOM_TONG_HOP = [
    ("Móng", "mong", "móng"), ("Xà", "xa", "bộ"), ("Cổ dề / gông cột", "co_de", "bộ"),
    ("Cầu dao cách ly", "cau_dao", "bộ"), ("Cách điện", "cach_dien", "bộ"),
    ("Phụ kiện", "phu_kien", "bộ"), ("Biển báo", "bien_bao", "cái"), ("Kẹp / hãm cáp", "kep", "bộ"),
    ("Ghíp đấu", "ghip", "cái"), ("Bịt đầu cáp", "bit_dau_cap", "cái"),
    ("Cắt phá hoàn trả", "cat_pha", "vị trí"), ("Tiếp địa", "tiep_dia", "bộ"),
]


def la_ha_ap(du_an: DuAn) -> bool:
    return nhom_dien_ap(du_an.thong_tin.cap_dien_ap) == "HẠ ÁP"


def cau_truc_cot(du_an: DuAn):
    return _HA_AP if la_ha_ap(du_an) else _TRUNG_AP


CHUA_GHI_MA = "(chưa ghi mã)"
CHUA_GHI_DAY = "(chưa ghi loại dây)"
# chữ đứng ngay sau số mà là đơn vị thì số đó thuộc về mã, không phải số lượng: "35KV-XNĐ", "12M..."
_DON_VI_SAU_SO = ("KV", "KVA", "V", "A", "M", "MM", "MM2", "KN", "KG")
_LOI_CAP = re.compile(r"(\d+)\s*[x×]\s*\d", re.IGNORECASE)        # "4x120", "3 X 95", "4×120"


def _tach_so_luong(phan: str) -> tuple[float, str]:
    """'2KH4x120' -> (2, 'KH4x120'); '35KV-XNĐ' -> (1, '35KV-XNĐ'); '12B' -> (1, '12B'); '2' -> (2, '')."""
    if phan.isdigit():
        return float(phan), ""                       # chỉ ghi số lượng, không ghi mã
    m = re.match(r"^(\d+)\s*(.+)$", phan)
    if m:
        ma = m.group(2).strip()
        dau = re.match(r"[^\W\d_]+", ma)             # cụm chữ cái đầu của phần mã
        la_ma = bool(dau) and ma[0].isupper() and len(ma) >= 2 and dau.group(0).upper() not in _DON_VI_SAU_SO
        if la_ma:
            return float(m.group(1)), ma
    return 1.0, phan


def tach_ma(o: str) -> list[tuple[float, str]]:
    """Ô vật tư -> [(số lượng, mã)].
    '3CN-35+2SĐ-35' -> [(3, 'CN-35'), (2, 'SĐ-35')] ; 'CDLT-1' -> [(1, 'CDLT-1')] ; 'Hiện có' -> [].
    Số chỉ được hiểu là số lượng khi đứng liền trước một mã bắt đầu bằng chữ in hoa (kể cả Đ, Ô...)
    dài từ 2 ký tự và không phải đơn vị (kV, m...). Ô chỉ có số ('2') = 2 cái chưa ghi mã."""
    kq = []
    for phan in (o or "").split("+"):
        phan = phan.strip()
        if phan.lower() in KHONG_TINH:
            continue
        kq.append(_tach_so_luong(phan))
    return kq


def tach_day(o: str) -> list[tuple[float, str]]:
    """Ô loại dây -> [(số mạch, mã dây)]. Khác ô vật tư: dấu '+' nằm TRONG mã cáp thì không tách
    ('Cu/XLPE/PVC 3x95+1x50' là một cáp); '+' giữa hai loại dây thì tách ('VX4x35+VX2x35').
    '2AL/XLPE4x120' = 2 mạch."""
    o = (o or "").strip()
    if o.lower() in KHONG_TINH:
        return []
    cac_phan, hien = [], ""
    for phan in o.split("+"):
        if hien and re.match(r"\s*\d+\s*[x×]\s*\d", phan, re.IGNORECASE):
            hien += "+" + phan                       # phần lõi của cùng một cáp
        else:
            if hien.strip():
                cac_phan.append(hien.strip())
            hien = phan
    if hien.strip():
        cac_phan.append(hien.strip())
    return [_tach_so_luong(p_) for p_ in cac_phan]


def _so_soi(loai_day: str, so_pha: int) -> int:
    """Cáp vặn xoắn / cáp nhiều lõi ('4x120', '3 X 95+1x50') tính theo mét cáp (hệ số 1);
    dây đơn hoặc cáp 1 lõi ('AC-70', '1x240') nhân số pha."""
    m = _LOI_CAP.search(loai_day)
    return 1 if (m and int(m.group(1)) > 1) else so_pha


def _so_hien(x: float):
    """Số ghi trong bảng: tối đa 1 chữ số lẻ, số tròn thì bỏ phần lẻ."""
    x = round(x + 1e-9, 1)
    return int(x) if x == int(x) else x


def lap_liet_ke(tuyen: Tuyen, day_dan: str) -> list[dict]:
    """Mỗi cột một dòng (dict theo khóa của cấu trúc cột).
    Cộng dồn = tổng các khoảng cột ĐÃ GHI trong bảng, để người đọc cộng lại luôn khớp."""
    dong = []
    cong_don = 0.0
    kc = [None] + tuyen.khoang_cot_thuc()
    for i, c in enumerate(tuyen.cot):
        co_san = c.trang_thai == "Hiện có"
        day_co_san = c.trang_thai_day == "Hiện có"
        kc_ghi = _so_hien(kc[i]) if i > 0 else None
        if i > 0:
            cong_don += kc_ghi
        if i == 0:
            day_moi = day_cu = ""
        elif day_co_san:                             # dây giữ nguyên: ghi ở cột hiện trạng, không ghi XDM
            day_moi, giu = "", (c.day_cu or c.day or day_dan)
            day_cu = f"{giu} (giữ nguyên)" if giu else ""
        else:
            day_moi, day_cu = (c.day or day_dan), c.day_cu
        dong.append({
            "ten_cu": c.ten_cu, "ten": c.ten,
            "trang_thai": TRANG_THAI_DAY_GHI.get(c.trang_thai_day, c.trang_thai_day) if i > 0 else "",
            "day_moi": day_moi, "day_cu": day_cu,
            "khoang_cot": kc_ghi,
            "cong_don": _so_hien(cong_don) if i > 0 else None,
            "cot_moi": "tận dụng" if co_san else c.loai_cot,
            "cot_cu": c.loai_cot if co_san else c.loai_cot_cu,
            "mong": c.mong or ("Hiện có" if co_san else ""),
            "xa": c.xa, "co_de": c.co_de, "cau_dao": c.cau_dao, "cach_dien": c.cach_dien,
            "phu_kien": c.phu_kien, "bien_bao": c.bien_bao, "kep": c.kep, "ghip": c.ghip,
            "bit_dau_cap": c.bit_dau_cap, "cat_pha": c.cat_pha, "tiep_dia": c.tiep_dia,
        })
    return dong


def lap_bang_vat_tu(du_an: DuAn, cfg: dict[str, float]) -> list[tuple[str, str, str, float]]:
    """Tổng hợp khối lượng: danh sách (nhóm, mã vật tư, đơn vị, số lượng).
    Chỉ cộng các nhóm CÓ CỘT trong bảng liệt kê của cấp điện áp này, để hai bảng luôn khớp nhau."""
    cong: dict[tuple[str, str, str], float] = {}

    def them(nhom, ma, dv, sl):
        if sl:
            khoa = (nhom, ma or CHUA_GHI_MA, dv)
            cong[khoa] = cong.get(khoa, 0.0) + sl

    co_cot = {k for _, con in cau_truc_cot(du_an) for _, k, _ in con}
    so_pha = du_an.thong_tin.so_pha
    for tuyen in du_an.tuyen:
        kc = [0.0] + tuyen.khoang_cot_thuc()
        for i, (c, r) in enumerate(zip(tuyen.cot, lap_liet_ke(tuyen, du_an.thong_tin.day_dan))):
            for sl, ma in tach_ma(r["cot_moi"]):
                them("Cột trồng mới", ma, "cột", sl)
            if c.trang_thai == "Hiện có":
                for sl, ma in tach_ma(c.loai_cot):
                    them("Cột tận dụng", ma, "cột", sl)
            else:
                for sl, ma in tach_ma(c.loai_cot_cu):
                    them("Cột thu hồi", ma, "cột", sl)
            for nhom, khoa, dv in _NHOM_TONG_HOP:
                if khoa in co_cot:
                    for sl, ma in tach_ma(r[khoa]):
                        them(nhom, ma, dv, sl)
            if i > 0 and c.trang_thai_day != "Hiện có":          # dây giữ nguyên không tính khối lượng
                for sl, ma in (tach_day(r["day_moi"]) or [(1.0, CHUA_GHI_DAY)]):
                    them("Dây dẫn xây dựng mới", ma, "m", kc[i] * sl * _so_soi(ma, so_pha) * cfg["he_so_day"])
                for sl, ma in tach_day(r["day_cu"]):
                    them("Dây dẫn thu hồi", ma, "m", kc[i] * sl * _so_soi(ma, so_pha))
    thu_tu = ["Cột trồng mới", "Cột tận dụng", "Cột thu hồi"] + [n for n, _, _ in _NHOM_TONG_HOP] + \
             ["Dây dẫn xây dựng mới", "Dây dẫn thu hồi"]
    return [(n, ma, dv, round(sl, 1)) for (n, ma, dv), sl in
            sorted(cong.items(), key=lambda kv: (thu_tu.index(kv[0][0]), kv[0][1]))]


def canh_bao_vat_lieu(du_an: DuAn) -> list[str]:
    """Những chỗ số liệu vật tư có thể bị hiểu sai – để người dùng soát trước khi dùng bảng."""
    kq = []
    co_cot = {k for _, con in cau_truc_cot(du_an) for _, k, _ in con}
    ten_nhom = {k: n for n, k, _ in _NHOM_TONG_HOP}
    bang = "hạ áp" if la_ha_ap(du_an) else "trung áp"
    for tuyen in du_an.tuyen:
        for i, c in enumerate(tuyen.cot):
            for khoa, nhom in ten_nhom.items():
                if khoa not in co_cot and getattr(c, khoa):
                    kq.append(f"Cột {c.ten}: ô '{nhom}' có số liệu nhưng bảng vật liệu {bang} không có "
                              f"cột này – không đưa vào bảng")
            if c.trang_thai == "Hiện có" and c.mong and c.mong.lower() != "hiện có":
                kq.append(f"Cột {c.ten}: cột hiện có nhưng có ghi móng '{c.mong}' – đang tính là móng làm mới")
            if i > 0 and c.trang_thai_day != "Hiện có" and not (c.day or du_an.thong_tin.day_dan):
                kq.append(f"Cột {c.ten}: đoạn dây tới cột này chưa ghi loại dây")
            for khoa in ("xa", "co_de", "cau_dao", "cach_dien", "phu_kien", "bien_bao", "kep", "ghip",
                         "bit_dau_cap", "cat_pha", "tiep_dia", "mong"):
                for phan in (getattr(c, khoa) or "").split("+"):
                    phan = phan.strip()
                    m = re.match(r"^(\d+)\s*\D", phan)
                    if m and _tach_so_luong(phan)[0] == 1.0 and int(m.group(1)) != 1:
                        kq.append(f"Cột {c.ten}: '{phan}' – số đứng đầu được hiểu là một phần của mã, "
                                  f"không phải số lượng; nếu là số lượng hãy ghi cách ra bằng mã in hoa")
    return kq


# ---------------- ghi Excel ----------------
_VIEN = Side(style="thin", color="000000")
_KHUNG = Border(left=_VIEN, right=_VIEN, top=_VIEN, bottom=_VIEN)
_PHONG = "Times New Roman"


def _trang_in_a3(ws, hang_lap: str) -> None:
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = 8                      # A3
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = hang_lap                   # lặp tiêu đề mỗi trang
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.oddFooter.center.text = "Trang &P/&N"


def _ghi_dau_bang(ws, tieu_de: str, cau_truc) -> list[str]:
    """Tiêu đề bảng (hàng 1) + tiêu đề cột hai tầng (hàng 2–3). Trả về danh sách khóa theo cột."""
    khoa = [k for _, con in cau_truc for _, k, _ in con]
    n = len(khoa)
    ws.cell(1, 1, tieu_de)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    ws.cell(1, 1).font = Font(name=_PHONG, size=13, bold=True)
    ws.cell(1, 1).alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 24

    giua = Alignment(horizontal="center", vertical="center", wrap_text=True)
    col = 1
    for nhom, con in cau_truc:                       # tiêu đề 2 tầng (hàng 2–3)
        co_con = any(t for t, _, _ in con)
        ws.cell(2, col, nhom)
        if co_con:
            ws.merge_cells(start_row=2, start_column=col, end_row=2, end_column=col + len(con) - 1)
            for j, (t, _, _) in enumerate(con):
                ws.cell(3, col + j, t)
        elif len(con) == 1:
            ws.merge_cells(start_row=2, start_column=col, end_row=3, end_column=col)
        else:                                        # nhóm nhiều cột không có tiêu đề con
            ws.merge_cells(start_row=2, start_column=col, end_row=2, end_column=col + len(con) - 1)
        for j, (_, _, rong) in enumerate(con):
            ws.column_dimensions[get_column_letter(col + j)].width = rong
        col += len(con)
    ws.row_dimensions[2].height = 44
    ws.row_dimensions[3].height = 34
    for r in (2, 3):
        for c in range(1, n + 1):
            o = ws.cell(r, c)
            o.font = Font(name=_PHONG, size=11)
            o.alignment = giua
            o.border = _KHUNG
    return khoa


def tieu_de_liet_ke(du_an: DuAn) -> str:
    nhom = nhom_dien_ap(du_an.thong_tin.cap_dien_ap)
    return f"LIỆT KÊ VẬT LIỆU TỪNG VỊ TRÍ CỘT ĐƯỜNG DÂY {nhom}".rstrip()


def _them_cong_trinh(tieu_de: str, du_an: DuAn) -> str:
    ct = du_an.thong_tin.ten_cong_trinh
    return f"{tieu_de} – {ct}" if ct else tieu_de


def _ghi_liet_ke(ws, du_an: DuAn) -> None:
    khoa = _ghi_dau_bang(ws, _them_cong_trinh(tieu_de_liet_ke(du_an), du_an), cau_truc_cot(du_an))
    n = len(khoa)

    r = 4
    for stt, tuyen in enumerate(du_an.tuyen, start=1):
        ws.cell(r, 1, f"{stt}. {tuyen.ten.upper()}")  # dòng nhóm theo tuyến / lộ
        for c in range(1, n + 1):
            ws.cell(r, c).border = _KHUNG
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=n)
        ws.cell(r, 1).font = Font(name=_PHONG, size=11, bold=True)
        ws.row_dimensions[r].height = 20
        r += 1
        for d in lap_liet_ke(tuyen, du_an.thong_tin.day_dan):
            for c, k in enumerate(khoa, start=1):
                o = ws.cell(r, c, d[k])
                if isinstance(d[k], str) and d[k].startswith("="):
                    o.data_type = "s"
                o.font = Font(name=_PHONG, size=11)
                o.border = _KHUNG
                o.alignment = Alignment(horizontal="left" if k in ("ten_cu", "ten") else "center",
                                        vertical="center", shrink_to_fit=True)
            ws.row_dimensions[r].height = 20
            r += 1
    ws.freeze_panes = "A4"
    _trang_in_a3(ws, "2:3")


TIEU_DE_TONG_HOP = "TỔNG HỢP KHỐI LƯỢNG VẬT LIỆU (SƠ BỘ)"


def ghi_chu_tong_hop(cfg: dict[str, float]) -> list[str]:
    """Ghi chú dưới bảng tổng hợp (dùng chung cho bảng Excel và tờ bảng trong bộ hồ sơ)."""
    return [
        "Ghi chú:",
        "- Số đứng liền trước mã in hoa là số lượng (2KH4x120 = 2 bộ KH4x120; 2LT10 = cột đôi, tính 2 cột); "
        "nhiều mã nối bằng dấu +. Số đi liền đơn vị (35KV-...) hoặc mã 1 chữ (12B) được giữ nguyên là mã.",
        f"- Dây dẫn xây dựng mới = chiều dài khoảng cột × số mạch × hệ số dây {cfg['he_so_day']:g} "
        "(giả định – cần xác minh); dây đơn và cáp 1 lõi (1x240) nhân thêm số pha, "
        "cáp nhiều lõi (4x120, 3x95+1x50) tính theo mét cáp.",
        "- Dây thu hồi tính theo chiều dài khoảng cột, không nhân hệ số dây. Dây hiện có giữ nguyên không tính.",
        "- Bảng sơ bộ để đối chiếu; kỹ sư soát lại trước khi đưa vào dự toán.",
    ]


def _ghi_tong_hop(ws, du_an: DuAn, cfg: dict[str, float]) -> None:
    ws.append([_them_cong_trinh(TIEU_DE_TONG_HOP, du_an)])
    ws.append(["STT", "Nhóm", "Mã vật tư", "Đơn vị", "Số lượng"])
    for i, (nhom, ten, dv, sl) in enumerate(lap_bang_vat_tu(du_an, cfg), start=1):
        ws.append([i, nhom, ten, dv, sl])
        if isinstance(ten, str) and ten.startswith("="):
            ws.cell(ws.max_row, 3).data_type = "s"
    cuoi = ws.max_row
    for row in ws.iter_rows(min_row=2, max_row=cuoi, max_col=5):
        for o in row:
            o.font = Font(name=_PHONG, size=11, bold=o.row == 2)
            o.border = _KHUNG
    ws["A1"].font = Font(name=_PHONG, size=13, bold=True)
    ghi_chu = ghi_chu_tong_hop(cfg)
    for i, dong in enumerate(ghi_chu):               # ghi chú gộp ngang bảng, tự xuống dòng
        r = cuoi + 2 + i
        o = ws.cell(r, 1, dong)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
        o.font = Font(name=_PHONG, size=10, italic=i > 0, bold=i == 0)
        o.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 15 * max(1, -(-len(dong) // 95))
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=5)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 36
    for row in ws.iter_rows(min_row=2, max_row=cuoi, max_col=5):
        row[0].alignment = Alignment(horizontal="center")
        row[3].alignment = Alignment(horizontal="center")
    for col, w in zip("ABCDE", (6, 26, 30, 10, 12)):
        ws.column_dimensions[col].width = w
    ws.page_setup.paperSize = 9                      # A4 đứng, vừa 1 trang ngang
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "2:2"


def ghi_bang_vat_lieu(du_an: DuAn, cfg: dict[str, float], path: str | Path) -> Path:
    """Ghi file Excel 3 sheet: liệt kê vật liệu từng vị trí cột (A3 ngang) + tổng hợp khối lượng
    + bảng kê cột (tọa độ, góc lái, khoảng cột, loại cột, móng, xà)."""
    from .bang_ke import ghi_sheet_bang_ke           # nạp muộn: bang_ke dùng lại kiểu trình bày ở đây

    wb = Workbook()
    ws = wb.active
    ws.title = "LietKeTungCot"
    _ghi_liet_ke(ws, du_an)
    _ghi_tong_hop(wb.create_sheet("TongHop"), du_an, cfg)
    ghi_sheet_bang_ke(wb.create_sheet("BangKeCot"), du_an)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return Path(path)
