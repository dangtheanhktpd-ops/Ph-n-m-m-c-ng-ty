"""Chuyển chữ tiếng Việt bảng mã cũ sang Unicode.

Bản vẽ CAD cũ thường gõ bằng phông VNI (VNI-Times, VNI-Helve...) hoặc TCVN3/ABC (.VnTime,
.VnArial, VnAvantH...). Chữ lưu trong file không phải Unicode: mở bằng phông khác sẽ ra
"Tyû leä", "§ÊU NèI". Phần mềm chuyển về Unicode để dùng phông Arial/Times và để tìm kiếm được.

- TCVN3: mỗi ký tự một mã (bảng 1-1). Phông "H" (.VnTimeH, VnAvantH, VH...) là phông chữ hoa:
  cùng mã nhưng hiển thị chữ hoa -> chuyển xong thì viết hoa.
- VNI: nguyên âm gốc + ký tự dấu đứng sau ("a" + "ù" = "á", "o" + "à" = "ồ").
"""
from __future__ import annotations

import re
import unicodedata

# ---------------- TCVN3 (ABC) ----------------
_TCVN3 = {
    0xA1: "Ă", 0xA2: "Â", 0xA3: "Ê", 0xA4: "Ô", 0xA5: "Ơ", 0xA6: "Ư", 0xA7: "Đ",
    0xA8: "ă", 0xA9: "â", 0xAA: "ê", 0xAB: "ô", 0xAC: "ơ", 0xAD: "ư", 0xAE: "đ",
    0xB5: "à", 0xB6: "ả", 0xB7: "ã", 0xB8: "á", 0xB9: "ạ",
    0xBB: "ằ", 0xBC: "ẳ", 0xBD: "ẵ", 0xBE: "ắ",
    0xC6: "ặ", 0xC7: "ầ", 0xC8: "ẩ", 0xC9: "ẫ", 0xCA: "ấ", 0xCB: "ậ",
    0xCC: "è", 0xCE: "ẻ", 0xCF: "ẽ", 0xD0: "é", 0xD1: "ẹ",
    0xD2: "ề", 0xD3: "ể", 0xD4: "ễ", 0xD5: "ế", 0xD6: "ệ",
    0xD7: "ì", 0xD8: "ỉ", 0xDC: "ĩ", 0xDD: "í", 0xDE: "ị",
    0xDF: "ò", 0xE1: "ỏ", 0xE2: "õ", 0xE3: "ó", 0xE4: "ọ",
    0xE5: "ồ", 0xE6: "ổ", 0xE7: "ỗ", 0xE8: "ố", 0xE9: "ộ",
    0xEA: "ờ", 0xEB: "ở", 0xEC: "ỡ", 0xED: "ớ", 0xEE: "ợ",
    0xEF: "ù", 0xF1: "ủ", 0xF2: "ũ", 0xF3: "ú", 0xF4: "ụ",
    0xF5: "ừ", 0xF6: "ử", 0xF7: "ữ", 0xF8: "ứ", 0xF9: "ự",
    0xFA: "ỳ", 0xFB: "ỷ", 0xFC: "ỹ", 0xFD: "ý", 0xFE: "ỵ",
}
_TCVN3_BANG = {chr(k): v for k, v in _TCVN3.items()}


def tcvn3_sang_unicode(s: str, phong_hoa: bool = False) -> str:
    kq = "".join(_TCVN3_BANG.get(c, c) for c in s)
    return kq.upper() if phong_hoa else kq


# ---------------- VNI ----------------
_SAC, _HUYEN, _HOI, _NGA, _NANG = "́", "̀", "̉", "̃", "̣"
_MU, _TRANG, _MOC = "̂", "̆", "̛"            # mũ (â ê ô), trăng (ă), móc (ơ ư)

# ký tự dấu đứng sau nguyên âm -> (dấu phụ của nguyên âm, dấu thanh)
_VNI_DAU = {
    "ù": ("", _SAC), "ø": ("", _HUYEN), "û": ("", _HOI), "õ": ("", _NGA), "ï": ("", _NANG),
    "â": (_MU, ""), "á": (_MU, _SAC), "à": (_MU, _HUYEN), "å": (_MU, _HOI), "ã": (_MU, _NGA), "ä": (_MU, _NANG),
    "ê": (_TRANG, ""), "é": (_TRANG, _SAC), "è": (_TRANG, _HUYEN), "ú": (_TRANG, _HOI), "ü": (_TRANG, _NGA),
    "ë": (_TRANG, _NANG),
}
_VNI_DAU.update({k.upper(): v for k, v in list(_VNI_DAU.items())})
# nguyên âm gốc: ký tự -> (chữ cái, dấu phụ có sẵn)
_VNI_GOC = {c: (c, "") for c in "aeiouyAEIOUY"}
_VNI_GOC.update({"ô": ("o", _MOC), "Ô": ("O", _MOC), "ö": ("u", _MOC), "Ö": ("U", _MOC)})
# ký tự đứng một mình
_VNI_DON = {"í": "í", "ì": "ì", "æ": "ỉ", "ó": "ĩ", "ò": "ị", "ô": "ơ", "ö": "ư", "ñ": "đ", "î": "ỵ",
            "Í": "Í", "Ì": "Ì", "Æ": "Ỉ", "Ó": "Ĩ", "Ò": "Ị", "Ô": "Ơ", "Ö": "Ư", "Ñ": "Đ", "Î": "Ỵ"}
_MU_CHO, _TRANG_CHO = set("aeoAEO"), set("aA")


def vni_sang_unicode(s: str) -> str:
    kq = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in _VNI_GOC and i + 1 < n and s[i + 1] in _VNI_DAU:
            chu, phu_san = _VNI_GOC[c]
            phu, thanh = _VNI_DAU[s[i + 1]]
            hop_le = (not phu or (not phu_san and ((phu == _MU and chu in _MU_CHO)
                                                   or (phu == _TRANG and chu in _TRANG_CHO))))
            if hop_le:
                kq.append(unicodedata.normalize("NFC", chu + (phu_san or phu) + thanh))
                i += 2
                continue
        kq.append(_VNI_DON.get(c, c))
        i += 1
    return "".join(kq)


# ---------------- mã thoát của AutoCAD ----------------
# \M+nXXXX: ký tự 2 byte của bảng mã Đông Á (n: 1 Nhật, 2 Đài Loan, 3 Hàn, 4 Johab, 5 Trung Quốc).
# Bản vẽ Việt Nam đi qua máy cài AutoCAD bản Đông Á hay bị đổi "§" thành \M+18198, "×" thành
# \M+1817E... Giải ra ký tự gốc thì mới chuyển mã TCVN3 / VNI được.
_MIF = {"1": "cp932", "2": "cp950", "3": "cp949", "4": "johab", "5": "gbk"}
_RE_THOAT = re.compile(r"\\M\+([1-5])([0-9A-Fa-f]{4})|\\U\+([0-9A-Fa-f]{4})")


def giai_ma_thoat(s: str) -> str:
    r"""Đổi \M+nXXXX và \U+XXXX thành ký tự thật (giữ nguyên nếu không giải được, hoặc nếu
    ký tự giải ra là dấu điều khiển của MTEXT: \ { })."""
    def thay(m):
        try:
            c = bytes.fromhex(m.group(2)).decode(_MIF[m.group(1)]) if m.group(1) else chr(int(m.group(3), 16))
        except (UnicodeDecodeError, ValueError):
            return m.group(0)
        return m.group(0) if c in "\\{}" or len(c) != 1 else c
    return _RE_THOAT.sub(thay, s) if "\\" in s else s


# ---------------- nhận biết bảng mã ----------------
_NGUYEN_AM = set(_VNI_GOC)
_CHI_TCVN3 = {chr(k) for k in _TCVN3} - set(_VNI_DAU) - set(_VNI_DON)      # mã chỉ TCVN3 dùng
_CHI_VNI = (set(_VNI_DAU) | set(_VNI_DON)) - {chr(k) for k in _TCVN3}      # mã chỉ VNI dùng


def doan_bang_ma(s: str) -> str:
    """Đoán bảng mã theo chính nội dung: 'vni' | 'tcvn3' | '' (không đủ căn cứ).
    Căn cứ chắc: ký tự chỉ một bảng mã dùng; ký tự dấu của VNI mà không đứng sau nguyên âm
    thì không thể là VNI (ví dụ TCVN3 "lÖ" = "lệ": "Ö" đứng sau phụ âm)."""
    t = v = 0
    for i, c in enumerate(s):
        if c < "\x80":
            continue
        if c in _CHI_TCVN3:
            t += 1
        elif c in _CHI_VNI:
            v += 1
        elif c in _VNI_DAU and (i == 0 or s[i - 1] not in _NGUYEN_AM):
            t += 1
    if t and not v:
        return "tcvn3"
    if v and not t:
        return "vni"
    return ""


def bang_ma_cua_phong(ten_phong: str) -> tuple[str, bool]:
    """Tên phông / tên kiểu chữ -> ('vni' | 'tcvn3' | 'unicode', phông chữ hoa?).
    Ví dụ: 'VNI-Times', 'VHELVCN.TTF' (VNI-Helve-Condense) -> vni ; '.VnTime', 'VNARIAL.TTF'
    -> tcvn3 ; '.VnTimeH', 'VHARIALB.TTF', 'VnAvantH', 'vntimeh.shx' -> tcvn3 chữ hoa ;
    'arial.ttf', 'romans.shx' -> unicode (không chuyển)."""
    t = (ten_phong or "").strip().lower().replace("\\", "/").split("/")[-1]
    goc = t.rsplit(".", 1)[0] if t.endswith((".ttf", ".shx", ".ttc", ".otf")) else t
    goc = goc.lstrip(".")
    goc = re.sub(r"_\d+$", "", goc)               # "Vnarial_1.ttf": bản sao phông do Windows đánh số
    if goc.startswith(("vni", "vhelv")):           # VHELV*.TTF là file của họ VNI-Helve
        return "vni", False
    if goc.startswith("vh"):
        return "tcvn3", True
    if goc.startswith("vn"):
        return "tcvn3", goc.endswith("h")
    return "unicode", False


def sang_unicode(s: str, ten_phong: str) -> str:
    """Chuyển chuỗi về Unicode theo bảng mã của phông; phông Unicode thì giữ nguyên.
    Nếu nội dung cho thấy rõ bảng mã khác với tên phông (bản vẽ cũ hay gán nhầm kiểu chữ)
    thì theo nội dung."""
    ma, hoa = bang_ma_cua_phong(ten_phong)
    if ma == "unicode":
        return s
    doan = doan_bang_ma(s)
    if doan and doan != ma:
        ma, hoa = doan, False
    if ma == "vni":
        return vni_sang_unicode(s)
    return tcvn3_sang_unicode(s, hoa)
