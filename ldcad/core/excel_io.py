"""Đọc/ghi Excel đầu vào.

Cấu trúc file:
- Sheet "ThongTin": cột A = mục, cột B = giá trị.
- Sheet "Cot": mỗi dòng một cột điện, theo thứ tự tuyến.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from .models import CHUC_NANG, Cot, DuAn, ThongTin, Tuyen

# (tiêu đề cột Excel, thuộc tính Cot, độ rộng)
COT_EXCEL = [
    ("Tên cột", "ten", 10),
    ("Loại cột", "loai_cot", 14),
    ("Chức năng", "chuc_nang", 13),
    ("Khoảng cột (m)", "khoang_cot", 15),
    ("Góc lái (độ, + phải / - trái)", "goc_lai", 16),
    ("X (m)", "x", 12),
    ("Y (m)", "y", 12),
    ("Xà", "xa", 14),
    ("Móng", "mong", 12),
    ("Tiếp địa", "tiep_dia", 12),
    ("Ghi chú", "ghi_chu", 30),
]
SO_HOC = {"khoang_cot", "goc_lai", "x", "y"}

THONG_TIN_EXCEL = [
    ("Tên công trình", "ten_cong_trinh"),
    ("Địa điểm", "dia_diem"),
    ("Cấp điện áp", "cap_dien_ap"),
    ("Dây dẫn", "day_dan"),
    ("Số pha", "so_pha"),
    ("Tỷ lệ bản vẽ 1:", "ty_le"),
    ("Đơn vị thiết kế", "don_vi_thiet_ke"),
]
TUYEN_EXCEL = [("Tên tuyến", "ten"), ("Hướng đoạn đầu (độ)", "huong_dau")]


class LoiNhapLieu(ValueError):
    pass


def _so(v, ten_cot: str, dong: int):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError as e:
        raise LoiNhapLieu(f"Dòng {dong}, cột '{ten_cot}': '{v}' không phải số") from e


def doc_excel(path: str | Path) -> DuAn:
    wb = load_workbook(path, data_only=True)
    if "Cot" not in wb.sheetnames:
        raise LoiNhapLieu("Thiếu sheet 'Cot'")
    tt = ThongTin()
    tuyen = Tuyen()
    if "ThongTin" in wb.sheetnames:
        ban_do = {nhan: ("tt", attr) for nhan, attr in THONG_TIN_EXCEL}
        ban_do.update({nhan: ("tuyen", attr) for nhan, attr in TUYEN_EXCEL})
        for row in wb["ThongTin"].iter_rows(min_row=1, values_only=True):
            if not row or row[0] not in ban_do or row[1] is None:
                continue
            noi, attr = ban_do[row[0]]
            obj = tt if noi == "tt" else tuyen
            cu = getattr(obj, attr)
            v = row[1]
            if isinstance(cu, (int, float)) and not isinstance(cu, bool):
                v = type(cu)(float(v))
            else:
                v = str(v)
            setattr(obj, attr, v)

    ws = wb["Cot"]
    tieu_de = [str(c.value).strip() if c.value else "" for c in ws[1]]
    vi_tri = {}
    for nhan, attr, _ in COT_EXCEL:
        if nhan in tieu_de:
            vi_tri[attr] = tieu_de.index(nhan)
    if "ten" not in vi_tri:
        raise LoiNhapLieu("Sheet 'Cot' thiếu cột 'Tên cột'")

    for dong, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if row is None or all(v is None for v in row):
            continue
        du_lieu = {}
        for nhan, attr, _ in COT_EXCEL:
            if attr not in vi_tri:
                continue
            v = row[vi_tri[attr]] if vi_tri[attr] < len(row) else None
            if attr in SO_HOC:
                v = _so(v, nhan, dong)
            else:
                v = "" if v is None else str(v).strip()
            du_lieu[attr] = v
        if not du_lieu.get("ten"):
            continue
        if du_lieu.get("goc_lai") is None:
            du_lieu["goc_lai"] = 0.0
        if not du_lieu.get("chuc_nang"):
            du_lieu["chuc_nang"] = "Đỡ"
        tuyen.cot.append(Cot(**du_lieu))
    return DuAn(thong_tin=tt, tuyen=[tuyen])


def ghi_excel(du_an: DuAn, path: str | Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "ThongTin"
    dam = Font(bold=True)
    tuyen = du_an.tuyen[0] if du_an.tuyen else Tuyen()
    for nhan, attr in THONG_TIN_EXCEL:
        ws.append([nhan, getattr(du_an.thong_tin, attr)])
    for nhan, attr in TUYEN_EXCEL:
        ws.append([nhan, getattr(tuyen, attr)])
    for c in ws["A"]:
        c.font = dam
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 40

    wc = wb.create_sheet("Cot")
    wc.append([nhan for nhan, _, _ in COT_EXCEL])
    nen = PatternFill("solid", fgColor="DDEBF7")
    for i, (_, _, w) in enumerate(COT_EXCEL):
        cell = wc.cell(row=1, column=i + 1)
        cell.font = dam
        cell.fill = nen
        wc.column_dimensions[cell.column_letter].width = w
    wc.freeze_panes = "A2"
    for c in tuyen.cot:
        wc.append([getattr(c, attr) for _, attr, _ in COT_EXCEL])

    # danh sách thả xuống cho cột "Chức năng"
    dv = DataValidation(type="list", formula1='"' + ",".join(CHUC_NANG) + '"', allow_blank=True)
    wc.add_data_validation(dv)
    dv.add("C2:C1000")

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return Path(path)
