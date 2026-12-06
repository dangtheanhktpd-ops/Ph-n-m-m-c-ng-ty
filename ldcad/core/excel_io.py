"""Đọc/ghi Excel đầu vào.

Cấu trúc file:
- Sheet "ThongTin": cột A = mục, cột B = giá trị.
- Sheet "Cot": mỗi dòng một cột điện, theo thứ tự tuyến.
"""
from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .models import CHUC_NANG, TRANG_THAI_COT, TRANG_THAI_DAY, Cot, DuAn, ThongTin, Tuyen

# (tiêu đề cột Excel, thuộc tính Cot, độ rộng)
COT_EXCEL = [
    ("Tên cột", "ten", 10),
    ("Loại cột", "loai_cot", 14),
    ("Chức năng", "chuc_nang", 13),
    ("Trạng thái cột", "trang_thai", 13),
    ("Trạng thái dây (từ cột trước)", "trang_thai_day", 16),
    ("Dây (từ cột trước)", "day", 14),
    ("Khoảng cột (m)", "khoang_cot", 15),
    ("Góc lái (độ, + phải / - trái)", "goc_lai", 16),
    ("X - Bắc (m)", "x", 13),
    ("Y - Đông (m)", "y", 13),
    ("Xà", "xa", 14),
    ("Móng", "mong", 12),
    ("Tiếp địa", "tiep_dia", 12),
    ("Số cột hiện trạng", "ten_cu", 13),
    ("Dây hiện trạng (thu hồi)", "day_cu", 15),
    ("Loại cột hiện trạng", "loai_cot_cu", 14),
    ("Cổ dề / gông cột", "co_de", 14),
    ("Cầu dao", "cau_dao", 12),
    ("Cách điện", "cach_dien", 15),
    ("Phụ kiện", "phu_kien", 13),
    ("Biển báo", "bien_bao", 10),
    ("Kẹp / hãm cáp", "kep", 13),
    ("Ghíp đấu", "ghip", 12),
    ("Bịt đầu cáp", "bit_dau_cap", 12),
    ("Cắt phá hoàn trả", "cat_pha", 14),
    ("Ghi chú", "ghi_chu", 30),
]
# các cột chỉ phục vụ bảng vật liệu (giao diện cho ẩn/hiện cả nhóm)
COT_VAT_TU = ("xa", "mong", "tiep_dia", "ten_cu", "day_cu", "loai_cot_cu", "co_de", "cau_dao",
              "cach_dien", "phu_kien", "bien_bao", "kep", "ghip", "bit_dau_cap", "cat_pha")
SO_HOC = {"khoang_cot", "goc_lai", "x", "y"}
# tên gọi chấp nhận cho tiêu đề cột (so sánh không phân biệt hoa thường, bỏ phần trong ngoặc)
BI_DANH = {
    "ten": ("tên cột", "tên", "số hiệu cột"),
    "loai_cot": ("loại cột",),
    "chuc_nang": ("chức năng",),
    "trang_thai": ("trạng thái cột",),
    "trang_thai_day": ("trạng thái dây",),
    "day": ("dây", "loại dây", "dây dẫn"),
    "khoang_cot": ("khoảng cột", "kc"),
    "goc_lai": ("góc lái",),
    "x": ("x",),
    "y": ("y",),
    "xa": ("xà",),
    "mong": ("móng",),
    "tiep_dia": ("tiếp địa",),
    "ghi_chu": ("ghi chú",),
    "ten_cu": ("số cột hiện trạng", "số cột cũ", "tên cột cũ"),
    "day_cu": ("dây hiện trạng", "dây thu hồi", "dây cũ"),
    "loai_cot_cu": ("loại cột hiện trạng", "loại cột cũ"),
    "co_de": ("cổ dề / gông cột", "cổ dề", "gông cột", "giằng cột", "cổ dề/giằng cột", "cổ dề, giằng cột"),
    "cau_dao": ("cầu dao", "cầu dao cách ly"),
    "cach_dien": ("cách điện",),
    "phu_kien": ("phụ kiện",),
    "bien_bao": ("biển báo",),
    "kep": ("kẹp / hãm cáp", "kẹp treo", "kẹp", "hãm cáp", "kẹp treo, hãm cáp"),
    "ghip": ("ghíp đấu", "ghíp"),
    "bit_dau_cap": ("bịt đầu cáp",),
    "cat_pha": ("cắt phá hoàn trả", "cắt phá hoàn trả bê tông"),
}
QUAN_TRONG = ("loai_cot", "chuc_nang", "khoang_cot", "goc_lai")

THONG_TIN_EXCEL = [
    ("Tên công trình", "ten_cong_trinh"),
    ("Địa điểm", "dia_diem"),
    ("Cấp điện áp", "cap_dien_ap"),
    ("Dây dẫn", "day_dan"),
    ("Số pha", "so_pha"),
    ("Tỷ lệ bản vẽ 1:", "ty_le"),
    ("Đơn vị cấp trên", "don_vi_cap_tren"),
    ("Đơn vị thiết kế", "don_vi_thiet_ke"),
    ("Thời gian", "thoi_gian"),
    ("Bản vẽ số", "so_ban_ve"),
    ("Quy cách Điện lực", "quy_cach"),
    ("Giai đoạn", "giai_doan"),
    ("Tên bản vẽ", "ten_ban_ve"),
    ("Hạng mục", "hang_muc"),
    ("Hệ tọa độ", "he_toa_do"),
]
TUYEN_EXCEL = [("Tên tuyến", "ten"), ("Hướng đoạn đầu (độ)", "huong_dau")]


class LoiNhapLieu(ValueError):
    pass


def chuan_hoa(s) -> str:
    """NFC + bỏ khoảng trắng thừa (bộ gõ có thể sinh Unicode tổ hợp NFD)."""
    return " ".join(unicodedata.normalize("NFC", str(s)).split())


def doc_so(v, mo_ta: str):
    """Đọc số; chấp nhận dấu phẩy thập phân. Ô trống -> None. Sai -> LoiNhapLieu."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        f = float(str(v).strip().replace(",", "."))
    except ValueError as e:
        raise LoiNhapLieu(f"{mo_ta}: '{v}' không phải số") from e
    if not math.isfinite(f):
        raise LoiNhapLieu(f"{mo_ta}: '{v}' không phải số hợp lệ")
    return f


def _khoa_tieu_de(s: str) -> str:
    s = chuan_hoa(s).lower().split("(")[0]
    return s.split(" - ")[0].strip()


# Tiêu đề có ghi chú "hiện trạng / thu hồi / cũ" trong ngoặc thì là ô của phần HIỆN TRẠNG:
# "Loại dây (hiện trạng)" -> dây thu hồi, không phải dây xây mới.
_HIEN_TRANG = {"day": "day_cu", "loai_cot": "loai_cot_cu", "ten": "ten_cu",
               "day_cu": "day_cu", "loai_cot_cu": "loai_cot_cu", "ten_cu": "ten_cu"}


def _thuoc_tinh_cua_tieu_de(td: str) -> str | None:
    k = _khoa_tieu_de(td)
    attr = next((a for a, ten_goi in BI_DANH.items() if k in ten_goi), None)
    trong_ngoac = " ".join(re.findall(r"\(([^)]*)\)", chuan_hoa(td).lower()))
    if attr and re.search(r"hiện trạng|thu hồi|\bcũ\b", trong_ngoac):
        return _HIEN_TRANG.get(attr)                 # không có ô hiện trạng tương ứng -> không nhận
    return attr


def _tim_cot(tieu_de: list[str]) -> tuple[dict[str, int], list[str]]:
    """(vị trí cột theo thuộc tính, các tiêu đề không nhận ra).
    So khớp CHÍNH XÁC theo tên gọi (sau khi bỏ phần trong ngoặc), không phụ thuộc thứ tự cột –
    để 'Dây néo' không bị đọc nhầm thành 'Dây'."""
    vi_tri: dict[str, int] = {}
    la: list[str] = []
    for j, td in enumerate(tieu_de):
        if not _khoa_tieu_de(td):
            continue
        attr = _thuoc_tinh_cua_tieu_de(td)
        if attr is None or attr in vi_tri:
            la.append(td)
        else:
            vi_tri[attr] = j
    return vi_tri, la


def doc_excel(path: str | Path) -> DuAn:
    try:
        wb = load_workbook(path, data_only=True)
    except (InvalidFileException, BadZipFile, KeyError) as e:
        raise LoiNhapLieu(f"Không đọc được file Excel (.xlsx): {Path(path).name}") from e
    if "Cot" not in wb.sheetnames:
        raise LoiNhapLieu("Thiếu sheet 'Cot'")
    tt = ThongTin()
    tuyen = Tuyen()
    canh_bao: list[str] = []
    if "ThongTin" in wb.sheetnames:
        ban_do = {chuan_hoa(nhan): ("tt", attr) for nhan, attr in THONG_TIN_EXCEL}
        ban_do.update({chuan_hoa(nhan): ("tuyen", attr) for nhan, attr in TUYEN_EXCEL})
        for dong, row in enumerate(wb["ThongTin"].iter_rows(min_row=1, values_only=True), start=1):
            if not row or row[0] is None or chuan_hoa(row[0]) not in ban_do or len(row) < 2:
                continue
            noi, attr = ban_do[chuan_hoa(row[0])]
            obj = tt if noi == "tt" else tuyen
            cu = getattr(obj, attr)
            v = row[1]
            if isinstance(cu, (int, float)) and not isinstance(cu, bool):
                v = doc_so(v, f"Sheet ThongTin, dòng {dong} ('{row[0]}')")
                if v is None:
                    continue
                v = type(cu)(v)
            else:                               # giữ xuống dòng (Alt+Enter) để người dùng tự ngắt dòng
                v = "" if v is None else "\n".join(
                    d for d in (chuan_hoa(x) for x in str(v).splitlines()) if d)
            setattr(obj, attr, v)

    ws = wb["Cot"]
    tieu_de = [chuan_hoa(c.value) if c.value is not None else "" for c in ws[1]]
    vi_tri, la = _tim_cot(tieu_de)
    if "ten" not in vi_tri:
        raise LoiNhapLieu("Sheet 'Cot' thiếu cột 'Tên cột'")
    for td in la:
        canh_bao.append(f"Sheet 'Cot': không nhận ra cột '{td}' – bỏ qua")
    nhan_cot = {attr: nhan for nhan, attr, _ in COT_EXCEL}
    for attr in QUAN_TRONG:
        if attr not in vi_tri:
            canh_bao.append(f"Sheet 'Cot' không có cột '{nhan_cot[attr]}' – coi như để trống")

    for dong, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if row is None or all(v is None or (isinstance(v, str) and not v.strip()) for v in row):
            continue
        du_lieu = {}
        for nhan, attr, _ in COT_EXCEL:
            if attr not in vi_tri:
                continue
            v = row[vi_tri[attr]] if vi_tri[attr] < len(row) else None
            if attr in SO_HOC:
                v = doc_so(v, f"Dòng {dong}, cột '{nhan}'")
            else:
                v = "" if v is None else chuan_hoa(v)
            du_lieu[attr] = v
        if not du_lieu.get("ten"):
            canh_bao.append(f"Dòng {dong} có số liệu nhưng thiếu tên cột – đã bỏ qua")
            continue
        if du_lieu.get("goc_lai") is None:
            du_lieu["goc_lai"] = 0.0
        if not du_lieu.get("chuc_nang"):
            du_lieu["chuc_nang"] = "Đỡ"
        for attr in ("trang_thai", "trang_thai_day"):
            if not du_lieu.get(attr):
                du_lieu[attr] = "Xây mới"
        tuyen.cot.append(Cot(**du_lieu))
    return DuAn(thong_tin=tt, tuyen=[tuyen], canh_bao_nhap=canh_bao)


def _gan_chuoi(ws) -> None:
    """Chuỗi bắt đầu bằng '=' giữ nguyên là chữ, không thành công thức."""
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"


def ghi_excel(du_an: DuAn, path: str | Path) -> Path:
    """Ghi số liệu. Nếu file đã có thì chỉ thay 2 sheet ThongTin/Cot, giữ các sheet khác."""
    path = Path(path)
    if path.exists():
        wb = load_workbook(path)
        for ten in ("ThongTin", "Cot"):
            if ten in wb.sheetnames:
                del wb[ten]
        ws = wb.create_sheet("ThongTin", 0)
    else:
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
    _gan_chuoi(ws)

    wc = wb.create_sheet("Cot", 1)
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
    _gan_chuoi(wc)

    # danh sách thả xuống
    for attr, ds in (("chuc_nang", CHUC_NANG), ("trang_thai", TRANG_THAI_COT),
                     ("trang_thai_day", TRANG_THAI_DAY)):
        cot = get_column_letter([a for _, a, _ in COT_EXCEL].index(attr) + 1)
        dv = DataValidation(type="list", formula1='"' + ",".join(ds) + '"', allow_blank=True)
        wc.add_data_validation(dv)
        dv.add(f"{cot}2:{cot}1000")

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
