"""Chuyển toàn bộ chữ bảng mã cũ (VNI, TCVN3) trong một bản vẽ DXF sang Unicode.

Dùng khi nạp bản vẽ thư viện / bản vẽ cũ của công ty (xà, móng, tiếp địa, khung tên...) để:
chữ đọc được bằng phông Arial/Times, tìm kiếm được, và in ra không lỗi dấu trên máy khác.

Bảng mã xác định theo phông của kiểu chữ; với MTEXT còn theo phông ghi lẫn trong đoạn văn
(mã \\f...;). Mỗi bản vẽ chỉ chuyển MỘT lần (chuyển lần hai sẽ làm hỏng chữ) – hàm tự chặn.
"""
from __future__ import annotations

import re
from collections import Counter

from ..core.ma_cu import bang_ma_cua_phong, giai_ma_thoat, sang_unicode

DA_CHUYEN = "LDCAD_DA_CHUYEN_UNICODE"          # đánh dấu trong bản vẽ: đã chuyển rồi
# phông Symbol: chữ Latin hiển thị thành chữ Hy Lạp (hay dùng cho ký hiệu đường kính, góc...)
_SYMBOL = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                   "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖαβχδεφγηιϕκλμνοπθρστυϖωξψζ"))
# vài dấu của phông Symbol có hình khác hẳn ký tự gõ vào ("$" hiện thành "∃": que hàn loại ∃42).
# Không đổi \ ^ { } vì đó là ký tự điều khiển của MTEXT.
_SYMBOL.update({'"': "∀", "$": "∃", "'": "∋", "@": "≅", "~": "∼"})
_CO_THAM_SO = set("HACcQTWp")                  # mã định dạng MTEXT có tham số, kết thúc bằng ';'


def _la_symbol(phong: str) -> bool:
    return (phong or "").strip().lower().replace("\\", "/").split("/")[-1].startswith("symbol")


def _chuyen_doan(s: str, phong: str) -> str:
    if _la_symbol(phong):
        return "".join(_SYMBOL.get(c, c) for c in s)
    return sang_unicode(s, phong)


def _phong_unicode(ten: str) -> str:
    """Tên họ phông Unicode thay cho phông cũ trong mã \\f của MTEXT."""
    return "Times New Roman" if "time" in ten.lower() else "Arial"


def chuyen_mtext(s: str, phong_mac_dinh: str) -> str:
    """Chuyển nội dung MTEXT: giữ nguyên mã định dạng, chỉ đổi chữ; phông cũ trong mã \\f
    được đổi sang Arial / Times New Roman."""
    s = giai_ma_thoat(s)
    kq: list[str] = []
    ngan_xep: list[str] = []
    phong = phong_mac_dinh
    doan: list[str] = []

    def xa():
        if doan:
            kq.append(_chuyen_doan("".join(doan), phong))
            doan.clear()

    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            d = s[i + 1]
            if d in "\\{}":
                doan.append(s[i:i + 2])
                i += 2
            elif d in "fF":
                j = s.find(";", i)
                if j < 0:
                    doan.append(s[i:])
                    break
                xa()
                phan = s[i + 2:j].split("|")
                phong = phan[0]
                cu = bang_ma_cua_phong(phong)[0] != "unicode" or _la_symbol(phong)
                ten_moi = _phong_unicode(phong) if cu else phong
                kq.append("\\" + d + "|".join([ten_moi] + phan[1:]) + ";")
                i = j + 1
            elif d in _CO_THAM_SO:
                j = s.find(";", i)
                if j < 0:
                    doan.append(s[i:])
                    break
                xa()
                kq.append(s[i:j + 1])
                i = j + 1
            elif d in "UM" and s[i + 2:i + 3] == "+":       # mã ký tự không giải được: giữ nguyên
                xa()
                dai = 7 if d == "U" else 8
                kq.append(s[i:i + dai])
                i += dai
            else:                                   # \P, \L, \O, \~ ... (không có tham số)
                xa()
                kq.append(s[i:i + 2])
                i += 2
        elif c == "{":
            xa()
            ngan_xep.append(phong)
            kq.append(c)
            i += 1
        elif c == "}":
            xa()
            phong = ngan_xep.pop() if ngan_xep else phong_mac_dinh
            kq.append(c)
            i += 1
        else:
            doan.append(c)
            i += 1
    xa()
    return "".join(kq)


def _phong_thay_the(font_cu: str) -> str:
    """File phông Unicode cho kiểu chữ đang dùng phông cũ (giữ đậm / nghiêng nếu nhận ra)."""
    goc = font_cu.lower().replace("\\", "/").split("/")[-1].rsplit(".", 1)[0]
    goc = re.sub(r"_\d+$", "", goc)
    times = "time" in goc
    dam = goc.endswith(("b", "bi", "bd"))
    nghieng = goc.endswith("i") and not goc.endswith("vni")
    if times:
        return {(0, 0): "times.ttf", (1, 0): "timesbd.ttf", (0, 1): "timesi.ttf", (1, 1): "timesbi.ttf"}[(dam, nghieng)]
    return {(0, 0): "arial.ttf", (1, 0): "arialbd.ttf", (0, 1): "ariali.ttf", (1, 1): "arialbi.ttf"}[(dam, nghieng)]


def chuyen_ban_ve(doc) -> dict[str, int]:
    """Chuyển mọi TEXT / MTEXT / ATTRIB / ATTDEF trong bản vẽ sang Unicode và đổi kiểu chữ sang
    phông Unicode. Trả về số đối tượng đã đổi, theo bảng mã của kiểu chữ. Gọi lần hai không làm gì."""
    if DA_CHUYEN in doc.appids:
        return {}
    phong_cua_kieu: dict[str, str] = {}
    for st in doc.styles:
        f = st.dxf.get("font", "") or ""
        if bang_ma_cua_phong(f)[0] == "unicode" and not _la_symbol(f) \
                and bang_ma_cua_phong(st.dxf.name)[0] != "unicode":
            f = st.dxf.name                     # phông không rõ nhưng tên kiểu chữ là VNI / .Vn...
        phong_cua_kieu[st.dxf.name.lower()] = f

    dem: Counter = Counter()

    def chuyen(e):
        f = phong_cua_kieu.get((e.dxf.get("style", "Standard") or "Standard").lower(), "")
        nhan = "symbol" if _la_symbol(f) else bang_ma_cua_phong(f)[0]
        if e.dxftype() == "MTEXT":
            cu, moi = e.text, chuyen_mtext(e.text, f)
            if moi != cu:
                e.text = moi
        else:
            cu = e.dxf.text
            moi = _chuyen_doan(giai_ma_thoat(cu), f)
            if moi != cu:
                e.dxf.text = moi
        if moi != cu:
            dem[nhan if nhan != "unicode" else "khac"] += 1

    for blk in doc.blocks:                      # gồm cả *Model_Space, *Paper_Space và các block
        for e in blk:
            loai = e.dxftype()
            if loai in ("TEXT", "MTEXT", "ATTDEF"):
                chuyen(e)
            elif loai == "INSERT":
                for a in e.attribs:
                    chuyen(a)
    for st in doc.styles:
        f = phong_cua_kieu[st.dxf.name.lower()]
        if bang_ma_cua_phong(f)[0] != "unicode" or _la_symbol(f):
            st.dxf.font = _phong_thay_the(f)
            st.discard_extended_font_data()     # tên họ phông cũ (.VnArial...) ghi kèm: bỏ, kẻo vẫn bị dùng
    doc.appids.add(DA_CHUYEN)
    return dict(dem)
