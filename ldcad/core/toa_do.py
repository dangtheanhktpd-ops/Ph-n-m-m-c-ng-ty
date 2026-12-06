"""Nhập tọa độ cột từ KML/KMZ (Google Earth), Excel, CSV (kinh độ – vĩ độ WGS-84) và đổi sang
tọa độ phẳng VN-2000 (X = Bắc, Y = Đông) theo kinh tuyến trục của tỉnh.

Cách đổi (3 bước, viết bằng công thức, không cần thư viện ngoài):
 1. Kinh độ, vĩ độ WGS-84 -> tọa độ không gian X, Y, Z.
 2. Chuyển sang Hệ VN-2000 bằng 7 tham số (3 dịch chuyển gốc, 3 góc xoay, 1 hệ số tỷ lệ).
 3. Chiếu hình trụ ngang (Transverse Mercator) lên mặt phẳng: múi 3° hệ số k0 = 0,9999 hoặc
    múi 6° k0 = 0,9996; kinh tuyến trục do người dùng chọn; cộng 500 000 m vào Y.

Nguồn số liệu và mức đã kiểm chứng: xem THAM_SO_NGUON bên dưới. Tọa độ lấy từ Google Earth / máy GPS
cầm tay chỉ chính xác cỡ vài mét – đủ để dựng mặt bằng sơ bộ, KHÔNG thay cho số liệu khảo sát đo đạc.
"""
from __future__ import annotations

import csv
import io
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, replace
from pathlib import Path

from .excel_io import LoiNhapLieu, chuan_hoa
from .models import Cot

# ---- Ellipsoid WGS-84 (Hệ VN-2000 dùng chính ellipsoid này, định vị lại cho lãnh thổ Việt Nam) ----
A = 6378137.0
F = 1 / 298.257223563
E2 = F * (2 - F)
K0_MUI_3, K0_MUI_6 = 0.9999, 0.9996
Y_GIA = 500_000.0                 # cộng vào Y (Đông) để không có tọa độ âm

# ---- 7 tham số tính chuyển VN-2000 -> WGS-84 ----
# dịch chuyển gốc (m), góc xoay (giây), hệ số tỷ lệ k = 1 + K_PPM·10⁻⁶
DX, DY, DZ = -191.90441429, -39.30318279, -111.45032835
RX_GIAY, RY_GIAY, RZ_GIAY = -0.00928836, 0.01975479, -0.00427372
K_PPM = 0.252906278
_GIAY = math.pi / (180 * 3600)

# ---- Kinh tuyến trục múi chiếu 3° theo tỉnh (bản đồ địa chính) – để gợi ý trong hộp thoại nhập tọa độ ----
# Xếp theo đúng bảng của văn bản (xem THAM_SO_NGUON): 63 tỉnh, thành phố THEO ĐỊA GIỚI TRƯỚC 01/7/2025.
# Sau sáp nhập, một tỉnh mới có thể có 2–3 kinh tuyến trục (mỗi vùng giữ kinh tuyến trục của tỉnh cũ),
# nên chọn theo tên tỉnh cũ mới ra đúng một giá trị.
_KINH_TUYEN_TRUC_THEO_BANG = [
    (103.00, "Lai Châu, Điện Biên"),
    (104.00, "Sơn La"),
    (104.50, "Kiên Giang, Cà Mau"),
    (104.75, "Lào Cai, Yên Bái, Nghệ An, Phú Thọ, An Giang"),
    (105.00, "Thanh Hóa, Vĩnh Phúc, Đồng Tháp, Cần Thơ, Bạc Liêu, Hậu Giang, Hà Nội, Ninh Bình, Hà Nam"),
    (105.50, "Hà Giang, Hải Dương, Hà Tĩnh, Bắc Ninh, Hưng Yên, Thái Bình, Nam Định, Tây Ninh, Vĩnh Long, "
             "Sóc Trăng, Trà Vinh"),
    (105.75, "Cao Bằng, Long An, Tiền Giang, Bến Tre, Hải Phòng, Hồ Chí Minh, Bình Dương"),
    (106.00, "Tuyên Quang, Hòa Bình, Quảng Bình"),
    (106.25, "Quảng Trị, Bình Phước"),
    (106.50, "Bắc Kạn, Thái Nguyên"),
    (107.00, "Bắc Giang, Thừa Thiên Huế"),
    (107.25, "Lạng Sơn"),
    (107.50, "Kon Tum"),
    (107.75, "Quảng Ninh, Đồng Nai, Bà Rịa - Vũng Tàu, Quảng Nam, Lâm Đồng, Đà Nẵng"),
    (108.00, "Quảng Ngãi"),
    (108.25, "Ninh Thuận, Khánh Hòa, Bình Định"),
    (108.50, "Đắk Lắk, Đắk Nông, Phú Yên, Gia Lai, Bình Thuận"),
]


def _khoa_abc(ten: str) -> str:
    """Khóa xếp tên tỉnh theo vần chữ cái, bỏ dấu (Đ xếp cùng D)."""
    s = unicodedata.normalize("NFD", ten.replace("Đ", "D").replace("đ", "d"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


# tên tỉnh (trước 01/7/2025) -> kinh tuyến trục, độ thập phân; xếp theo vần để dễ tìm trong danh sách
KINH_TUYEN_TRUC: dict[str, float] = dict(sorted(
    ((tinh.strip(), kt) for kt, ds in _KINH_TUYEN_TRUC_THEO_BANG for tinh in ds.split(",")),
    key=lambda c: _khoa_abc(c[0])))

# ---- Nguồn số liệu (đọc ngày 06/12/2026) và mức đã kiểm chứng ----
THAM_SO_NGUON = {
    "7 tham số": (
        "Quyết định 05/2007/QĐ-BTNMT ngày 27/02/2007 (hiệu lực 29/4/2007) của Bộ Tài nguyên và Môi trường về sử "
        "dụng hệ thống tham số tính chuyển giữa Hệ tọa độ quốc tế WGS-84 và Hệ tọa độ quốc gia VN-2000, Điều 1. "
        "Giá trị: đã đối chiếu với bản đăng trên chinhphu.vn và với cơ sở dữ liệu EPSG v12.029, phép chuyển "
        "EPSG:6960 'VN-2000 to WGS 84 (2)'. Hiệu lực: có tên trong danh mục văn bản còn hiệu lực tính đến "
        "01/10/2026 (QĐ 3754/QĐ-BNNMT, đọc qua trang thứ cấp) – cần tra lại khi dùng lâu dài."),
    "chiều và quy ước góc xoay": (
        "Quyết định 05/2007 KHÔNG in công thức. Chiều (bộ số trên là VN-2000 -> WGS-84) và quy ước góc xoay "
        "(Coordinate Frame) lấy theo EPSG:6960 và theo công thức của Công văn 1123/ĐĐBĐ-CNTĐ ngày 26/10/2007 "
        "của Cục Đo đạc và Bản đồ được trích trong bài báo chuyên ngành (chưa đọc được bản gốc công văn). "
        "Kết quả tính: trùng PROJ 9.8.1 dưới 0,001 mm trên 206 điểm; trùng điểm thử đăng trên Tạp chí Khoa học "
        "Đo đạc và Bản đồ số 28 (6/2016) dưới 1 mm. Nếu quy ước góc xoay ngược lại thì lệch khoảng 0,76 m."),
    "lưới chiếu": (
        "Thông tư 973/2001/TT-TCĐC ngày 20/6/2001 (ellipsoid WGS-84; k0 = 0,9996 múi 6°, 0,9999 múi 3°) và "
        "Thông tư 26/2024/TT-BTNMT ngày 26/11/2024, Điều 3, Điều 5 (múi 3°, k0 = 0,9999, Y cộng 500 km) – "
        "đọc qua trang thứ cấp; khớp định nghĩa các hệ 'VN-2000 / TM-3' của EPSG."),
    "kinh tuyến trục theo tỉnh": (
        "Phụ lục số 01 Thông tư 26/2024/TT-BTNMT (63 tỉnh; trùng Phụ lục số 02 Thông tư 25/2014/TT-BTNMT và "
        "bảng của Thông tư 973/2001/TT-TCĐC) – ba bản đều đọc qua trang thứ cấp, CHƯA đối chiếu Công báo. "
        "Đã đối chiếu: khớp toàn bộ với bảng 34 tỉnh sau sáp nhập tại Điều 8 khoản 5 Thông tư "
        "23/2025/TT-BNNMT ngày 20/6/2025 (hiệu lực 01/7/2025; đọc trực tiếp bản PDF của Bộ Nông nghiệp và "
        "Môi trường), văn bản này cũng quy định giữ nguyên kinh tuyến trục đã dùng trước sáp nhập. "
        "Bảng là quy định cho BẢN ĐỒ ĐỊA CHÍNH; số liệu khảo sát công trình có thể dùng kinh tuyến trục khác – "
        "phải theo đúng tài liệu được cấp."),
}

# Giới hạn hợp lý của số liệu nhập (lãnh thổ Việt Nam, có nới): phát hiện đảo kinh độ / vĩ độ
VI_DO_MIN, VI_DO_MAX, KINH_DO_MIN, KINH_DO_MAX = 5.0, 25.0, 100.0, 120.0
NUA_MUI_3 = 1.5                   # độ: xa kinh tuyến trục hơn mức này là ra ngoài múi 3°


# ============================ đổi tọa độ ============================
def _khong_gian(vi_do: float, kinh_do: float, h: float = 0.0) -> tuple[float, float, float]:
    b, l = math.radians(vi_do), math.radians(kinh_do)
    n = A / math.sqrt(1 - E2 * math.sin(b) ** 2)
    return ((n + h) * math.cos(b) * math.cos(l), (n + h) * math.cos(b) * math.sin(l),
            (n * (1 - E2) + h) * math.sin(b))


def _trac_dia(x: float, y: float, z: float) -> tuple[float, float, float]:
    """X, Y, Z -> (vĩ độ, kinh độ, độ cao) trên ellipsoid WGS-84; lặp tới khi hội tụ."""
    l = math.atan2(y, x)
    p = math.hypot(x, y)
    b = math.atan2(z, p * (1 - E2))
    for _ in range(12):
        n = A / math.sqrt(1 - E2 * math.sin(b) ** 2)
        b_moi = math.atan2(z + E2 * n * math.sin(b), p)
        if abs(b_moi - b) < 1e-14:
            b = b_moi
            break
        b = b_moi
    n = A / math.sqrt(1 - E2 * math.sin(b) ** 2)
    h = p / math.cos(b) - n if abs(b) < math.radians(80) else z / math.sin(b) - n * (1 - E2)
    return math.degrees(b), math.degrees(l), h


def wgs84_sang_vn2000_trac_dia(vi_do: float, kinh_do: float, h: float = 0.0) -> tuple[float, float, float]:
    """(vĩ độ, kinh độ, độ cao) WGS-84 -> (vĩ độ, kinh độ, độ cao) Hệ VN-2000.

    7 tham số được định nghĩa cho chiều VN-2000 -> WGS-84:
        [X']       [X0]       [  1    rz   -ry ] [X]
        [Y']   =   [Y0] + k · [ -rz    1    rx ] [Y]          (X', Y', Z' là WGS-84)
        [Z']       [Z0]       [  ry  -rx     1 ] [Z]
    Chiều ngược lại (dùng ở đây) là phép nghịch đảo: trừ dịch chuyển, chia k, xoay ngược."""
    xw, yw, zw = _khong_gian(vi_do, kinh_do, h)
    rx, ry, rz = RX_GIAY * _GIAY, RY_GIAY * _GIAY, RZ_GIAY * _GIAY
    k = 1 + K_PPM * 1e-6
    u, v, w = (xw - DX) / k, (yw - DY) / k, (zw - DZ) / k
    x = u - rz * v + ry * w
    y = rz * u + v - rx * w
    z = -ry * u + rx * v + w
    return _trac_dia(x, y, z)


def chieu_tm(vi_do: float, kinh_do: float, kinh_tuyen_truc: float, k0: float = K0_MUI_3) -> tuple[float, float]:
    """Phép chiếu hình trụ ngang (Transverse Mercator), chuỗi Krüger bậc 4 theo n – sai số dưới 1 mm
    trong phạm vi múi chiếu. Trả về (X = Bắc, Y = Đông đã cộng 500 km), mét."""
    n = F / (2 - F)
    a_ = A / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    al = (n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16 + 41 * n ** 4 / 180,
          13 * n ** 2 / 48 - 3 * n ** 3 / 5 + 557 * n ** 4 / 1440,
          61 * n ** 3 / 240 - 103 * n ** 4 / 140,
          49561 * n ** 4 / 161280)
    b = math.radians(vi_do)
    dl = math.radians(kinh_do - kinh_tuyen_truc)
    c = 2 * math.sqrt(n) / (1 + n)
    t = math.sinh(math.atanh(math.sin(b)) - c * math.atanh(c * math.sin(b)))
    xi = math.atan2(t, math.cos(dl))
    eta = math.atanh(math.sin(dl) / math.sqrt(1 + t * t))
    bac = xi + sum(a_j * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j, a_j in enumerate(al, start=1))
    dong = eta + sum(a_j * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j, a_j in enumerate(al, start=1))
    return k0 * a_ * bac, Y_GIA + k0 * a_ * dong


def wgs84_sang_vn2000(vi_do: float, kinh_do: float, kinh_tuyen_truc: float, mui: int = 3,
                      h: float = 0.0) -> tuple[float, float]:
    """Kinh độ, vĩ độ WGS-84 (độ thập phân) -> tọa độ phẳng VN-2000 (X Bắc, Y Đông), mét.
    mui = 3 (k0 = 0,9999 – bản đồ địa chính, khảo sát công trình) hoặc 6 (k0 = 0,9996)."""
    if mui not in (3, 6):
        raise ValueError("Múi chiếu chỉ nhận 3 hoặc 6 (độ)")
    b, l, _ = wgs84_sang_vn2000_trac_dia(vi_do, kinh_do, h)
    return chieu_tm(b, l, kinh_tuyen_truc, K0_MUI_3 if mui == 3 else K0_MUI_6)


def ghi_do_phut(goc: float) -> str:
    """106.5 -> "106°30'"."""
    phut = round(goc * 60)
    return f"{phut // 60}°{phut % 60:02d}'"


def mo_ta_he_toa_do(kinh_tuyen_truc: float, mui: int = 3) -> str:
    return f"VN-2000, kinh tuyến trục {ghi_do_phut(kinh_tuyen_truc)}, múi chiếu {mui}°"


# ============================ đọc điểm ============================
@dataclass
class Diem:
    ten: str
    vi_do: float
    kinh_do: float
    x: float | None = None        # VN-2000 Bắc (m) – có sau khi đổi
    y: float | None = None        # VN-2000 Đông (m)


_DO_PHUT_GIAY = re.compile(
    r"""^\s*(?P<dau>[-+]?)\s*(?P<do>\d+(?:[.,]\d+)?)\s*(?:°|º|d|độ)?\s*
        (?:(?P<phut>\d+(?:[.,]\d+)?)\s*(?:'|′|’|m|phút)?\s*)?
        (?:(?P<giay>\d+(?:[.,]\d+)?)\s*(?:"|″|”|''|s|giây)?\s*)?
        (?P<huong>[NSEW])?\s*$""", re.VERBOSE | re.IGNORECASE)


def doc_goc(v, mo_ta: str) -> float | None:
    """Đọc kinh độ / vĩ độ: số thập phân (21.5936 hoặc 21,5936) hoặc độ–phút–giây (21°35'37.1\").
    Ô trống -> None. Sai -> LoiNhapLieu."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = _DO_PHUT_GIAY.match(str(v).strip())
    if not m:
        raise LoiNhapLieu(f"{mo_ta}: '{v}' không phải kinh độ / vĩ độ hợp lệ")
    so = [float((m.group(k) or "0").replace(",", ".")) for k in ("do", "phut", "giay")]
    if so[1] >= 60 or so[2] >= 60:
        raise LoiNhapLieu(f"{mo_ta}: '{v}' có phút hoặc giây ≥ 60")
    goc = so[0] + so[1] / 60 + so[2] / 3600
    am = m.group("dau") == "-" or (m.group("huong") or "").upper() in ("S", "W")
    return -goc if am else goc


def _kiem_tra_diem(ds: list[Diem]) -> None:
    for d in ds:
        if not (VI_DO_MIN <= d.vi_do <= VI_DO_MAX and KINH_DO_MIN <= d.kinh_do <= KINH_DO_MAX):
            dao = VI_DO_MIN <= d.kinh_do <= VI_DO_MAX and KINH_DO_MIN <= d.vi_do <= KINH_DO_MAX
            raise LoiNhapLieu(
                f"Điểm '{d.ten}': vĩ độ {d.vi_do:g}, kinh độ {d.kinh_do:g} nằm ngoài lãnh thổ Việt Nam"
                + (" – có vẻ kinh độ và vĩ độ đang bị đảo cột" if dao else " – kiểm tra lại số liệu"))


# ---- KML / KMZ ----
_KMZ_TOI_DA = 50 * 1024 * 1024          # không giải nén file KML lớn bất thường trong KMZ


def _ten_the(e) -> str:
    return e.tag.rsplit("}", 1)[-1]


def _bo_toa_do(text: str) -> list[tuple[float, float]]:
    """Nội dung thẻ <coordinates>: 'kinh,vĩ[,cao] kinh,vĩ[,cao] …' -> [(vĩ, kinh)]."""
    kq = []
    for bo in (text or "").split():
        phan = bo.split(",")
        if len(phan) >= 2:
            try:
                kq.append((float(phan[1]), float(phan[0])))
            except ValueError as e:
                raise LoiNhapLieu(f"KML: tọa độ '{bo}' không hợp lệ") from e
    return kq


def _doc_noi_dung_kml(du_lieu: bytes) -> tuple[list[Diem], str]:
    if b"<!DOCTYPE" in du_lieu or b"<!ENTITY" in du_lieu:
        raise LoiNhapLieu("KML có khai báo DOCTYPE/ENTITY – không đọc (file KML thông thường không có)")
    try:
        goc = ET.fromstring(du_lieu)
    except ET.ParseError as e:
        raise LoiNhapLieu(f"Không đọc được KML: {e}") from e
    ghim: list[Diem] = []
    duong: list[tuple[str, list[tuple[float, float]]]] = []
    for pm in goc.iter():
        if _ten_the(pm) != "Placemark":
            continue
        ten = next((chuan_hoa(c.text or "") for c in pm if _ten_the(c) == "name"), "")
        for e in pm.iter():
            loai = _ten_the(e)
            if loai == "Point":
                td = next((_bo_toa_do(c.text) for c in e if _ten_the(c) == "coordinates"), [])
                if td:
                    ghim.append(Diem(ten, *td[0]))
            elif loai == "LineString":
                td = next((_bo_toa_do(c.text) for c in e if _ten_the(c) == "coordinates"), [])
                if len(td) >= 2:
                    duong.append((ten, td))
            elif loai == "Track":                          # vết GPS: <gx:coord>kinh vĩ cao</gx:coord>
                td = []
                for c in e:
                    if _ten_the(c) == "coord" and c.text and len(c.text.split()) >= 2:
                        kinh, vi = c.text.split()[:2]
                        td.append((float(vi), float(kinh)))
                if len(td) >= 2:
                    duong.append((ten, td))
    if len(ghim) >= 2:                                     # ưu tiên điểm ghim: mỗi ghim là một vị trí cột
        for i, d in enumerate(ghim, start=1):
            d.ten = d.ten or str(i)
        them = f"; bỏ qua {len(duong)} đường vẽ" if duong else ""
        return ghim, f"{len(ghim)} điểm ghim{them}"
    if duong:
        ten, td = max(duong, key=lambda x: len(x[1]))      # đường nhiều đỉnh nhất
        them = f"; bỏ qua {len(duong) - 1} đường khác" if len(duong) > 1 else ""
        return ([Diem(str(i), vi, kinh) for i, (vi, kinh) in enumerate(td, start=1)],
                f"đường vẽ '{ten}' gồm {len(td)} đỉnh{them}" if ten else f"đường vẽ gồm {len(td)} đỉnh{them}")
    raise LoiNhapLieu("KML không có từ 2 điểm ghim (Placemark) hoặc một đường vẽ (Path) trở lên")


def doc_kml(path: str | Path) -> tuple[list[Diem], str]:
    """Đọc KML/KMZ. Trả về (các điểm theo thứ tự trong file, mô tả đã lấy gì).
    Có từ 2 điểm ghim trở lên -> lấy các điểm ghim (tên ghim = tên cột); không thì lấy các đỉnh của
    đường vẽ nhiều đỉnh nhất (đặt tên 1, 2, 3…)."""
    path = Path(path)
    try:
        if path.suffix.lower() == ".kmz":
            with zipfile.ZipFile(path) as z:
                ten = next((n for n in z.namelist() if n.lower().endswith(".kml")), None)
                if ten is None:
                    raise LoiNhapLieu("File KMZ không chứa file KML")
                if z.getinfo(ten).file_size > _KMZ_TOI_DA:
                    raise LoiNhapLieu("File KML trong KMZ quá lớn")
                du_lieu = z.read(ten)
        else:
            du_lieu = path.read_bytes()
    except (zipfile.BadZipFile, OSError) as e:
        raise LoiNhapLieu(f"Không mở được {path.name}: {e}") from e
    ds, mo_ta = _doc_noi_dung_kml(du_lieu)
    _kiem_tra_diem(ds)
    return ds, mo_ta


# ---- Excel / CSV ----
_BI_DANH_DIEM = {
    "ten": ("tên", "tên cột", "tên điểm", "số hiệu cột", "điểm", "name", "ten", "stt"),
    "vi_do": ("vĩ độ", "vi do", "lat", "latitude", "b", "vĩ độ wgs84", "vĩ độ wgs-84"),
    "kinh_do": ("kinh độ", "kinh do", "lon", "long", "lng", "longitude", "l", "kinh độ wgs84", "kinh độ wgs-84"),
}


def _doc_bang(cac_dong: list[list], nguon: str) -> tuple[list[Diem], str]:
    """Bảng có hàng tiêu đề chứa cột vĩ độ và kinh độ (cột tên không bắt buộc)."""
    def khoa(v) -> str:
        return chuan_hoa(v).lower().split("(")[0].strip() if v is not None else ""

    for i, dong in enumerate(cac_dong[:15]):
        vi_tri = {}
        for j, v in enumerate(dong):
            for attr, ten_goi in _BI_DANH_DIEM.items():
                if khoa(v) in ten_goi and attr not in vi_tri:
                    vi_tri[attr] = j
        if "vi_do" in vi_tri and "kinh_do" in vi_tri:
            break
    else:
        raise LoiNhapLieu(f"{nguon}: không thấy hàng tiêu đề có cột 'Vĩ độ' và 'Kinh độ' (hoặc Lat, Lon)")
    ds = []
    for r, dong in enumerate(cac_dong[i + 1:], start=i + 2):
        def o(attr):
            j = vi_tri.get(attr)
            return dong[j] if j is not None and j < len(dong) else None
        vi, kinh = doc_goc(o("vi_do"), f"{nguon}, dòng {r}, vĩ độ"), doc_goc(o("kinh_do"), f"{nguon}, dòng {r}, kinh độ")
        if vi is None and kinh is None:
            continue
        if vi is None or kinh is None:
            raise LoiNhapLieu(f"{nguon}, dòng {r}: thiếu vĩ độ hoặc kinh độ")
        ten = chuan_hoa(o("ten")) if o("ten") is not None else ""
        if isinstance(o("ten"), float) and o("ten") == int(o("ten")):
            ten = str(int(o("ten")))
        ds.append(Diem(ten or str(len(ds) + 1), vi, kinh))
    if len(ds) < 2:
        raise LoiNhapLieu(f"{nguon}: cần ít nhất 2 điểm có kinh độ, vĩ độ")
    return ds, f"{len(ds)} điểm"


def doc_bang_diem(path: str | Path) -> tuple[list[Diem], str]:
    """Đọc bảng điểm Excel (.xlsx, sheet đầu tiên) hoặc CSV: các cột Tên, Vĩ độ, Kinh độ (WGS-84)."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        tho = path.read_bytes()
        for ma in ("utf-8-sig", "cp1258", "latin-1"):
            try:
                chu = tho.decode(ma)
                break
            except UnicodeDecodeError:
                continue
        dau = chu.splitlines()[0] if chu.strip() else ""
        ngan = max(";\t,", key=dau.count)                # dấu ngăn cột xuất hiện nhiều nhất ở dòng đầu
        cac_dong = [list(d) for d in csv.reader(io.StringIO(chu), delimiter=ngan)]
    else:
        from zipfile import BadZipFile

        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
        try:
            ws = load_workbook(path, data_only=True, read_only=True).worksheets[0]
        except (InvalidFileException, BadZipFile, KeyError, IndexError) as e:
            raise LoiNhapLieu(f"Không đọc được file Excel (.xlsx): {path.name}") from e
        cac_dong = [list(d) for d in ws.iter_rows(values_only=True)]
    ds, mo_ta = _doc_bang(cac_dong, path.name)
    _kiem_tra_diem(ds)
    return ds, mo_ta


DUOI_NHAN = (".kml", ".kmz", ".xlsx", ".csv")


def doc_diem(path: str | Path) -> tuple[list[Diem], str]:
    """Đọc điểm theo đuôi file: .kml/.kmz (Google Earth), .xlsx/.csv (bảng kinh độ – vĩ độ)."""
    duoi = Path(path).suffix.lower()
    if duoi in (".kml", ".kmz"):
        return doc_kml(path)
    if duoi in (".xlsx", ".csv"):
        return doc_bang_diem(path)
    raise LoiNhapLieu(f"Chưa đọc được loại file '{duoi}' (nhận: {', '.join(DUOI_NHAN)})")


def doi_sang_vn2000(ds: list[Diem], kinh_tuyen_truc: float, mui: int = 3) -> list[str]:
    """Tính X, Y VN-2000 cho các điểm (làm tròn tới cm). Trả về các cảnh báo."""
    canh_bao = []
    for d in ds:
        x, y = wgs84_sang_vn2000(d.vi_do, d.kinh_do, kinh_tuyen_truc, mui)
        d.x, d.y = round(x, 2), round(y, 2)
    nua_mui = NUA_MUI_3 if mui == 3 else 3.0
    xa = max(abs(d.kinh_do - kinh_tuyen_truc) for d in ds)
    if xa > nua_mui:
        canh_bao.append(f"Có điểm cách kinh tuyến trục {xa:.2f}° (quá nửa múi {mui}°) – "
                        f"kiểm tra lại kinh tuyến trục đã chọn có đúng của tỉnh không")
    return canh_bao


# ============================ gán vào tuyến ============================
CACH_GAN = {"ten": "Gán theo tên cột", "thu_tu": "Gán theo thứ tự cột", "thay": "Thay cả tuyến bằng các điểm nhập"}


def _khoa_ten(s: str) -> str:
    return chuan_hoa(s).lower()


def goi_y_cach_gan(ds_cot: list[Cot], ds_diem: list[Diem]) -> str:
    """Cách gán hợp lý nhất: tuyến gần như trống -> thay; trùng tên -> theo tên; cùng số lượng -> theo thứ tự."""
    if len(ds_cot) <= 1:
        return "thay"
    ten_cot = {_khoa_ten(c.ten) for c in ds_cot}
    if ten_cot and all(_khoa_ten(d.ten) in ten_cot for d in ds_diem):
        return "ten"
    if len(ds_cot) == len(ds_diem):
        return "thu_tu"
    return "thay"


def gan_toa_do(ds_cot: list[Cot], ds_diem: list[Diem], cach: str,
               goc_toi_da_cot_do: float = 5.0) -> tuple[list[Cot], list[str]]:
    """Đưa tọa độ VN-2000 của các điểm vào danh sách cột (không sửa danh sách gốc).
    Trả về (danh sách cột mới, thông báo cho người dùng)."""
    if any(d.x is None or d.y is None for d in ds_diem):
        raise ValueError("Các điểm chưa được đổi sang VN-2000")
    tin: list[str] = []
    if cach == "thay":
        moi = [Cot(ten=d.ten, x=d.x, y=d.y) for d in ds_diem]
        # gợi ý chức năng theo hình học: đầu/cuối néo cuối, góc lái lớn néo góc – kỹ sư soát lại
        tam = [(c.y, c.x) for c in moi]
        for i, c in enumerate(moi):
            if i in (0, len(moi) - 1):
                c.chuc_nang = "Néo cuối"
            else:
                a1 = math.atan2(tam[i][1] - tam[i - 1][1], tam[i][0] - tam[i - 1][0])
                a2 = math.atan2(tam[i + 1][1] - tam[i][1], tam[i + 1][0] - tam[i][0])
                goc = abs((math.degrees(a1 - a2) + 180) % 360 - 180)
                c.chuc_nang = "Néo góc" if goc > goc_toi_da_cot_do else "Đỡ"
        tin.append(f"Đã tạo {len(moi)} cột từ các điểm nhập. Chức năng cột (đỡ / néo góc / néo cuối) là gợi ý "
                   f"theo góc lái – cần soát lại và nhập loại cột.")
        return moi, tin
    moi = [replace(c) for c in ds_cot]
    if cach == "ten":
        theo_ten = {}
        for d in ds_diem:
            theo_ten.setdefault(_khoa_ten(d.ten), d)
        da_gan = set()
        for c in moi:
            d = theo_ten.get(_khoa_ten(c.ten))
            if d is not None:
                c.x, c.y = d.x, d.y
                da_gan.add(_khoa_ten(c.ten))
        thieu = [c.ten for c in moi if _khoa_ten(c.ten) not in da_gan]
        thua = [d.ten for d in ds_diem if _khoa_ten(d.ten) not in {_khoa_ten(c.ten) for c in moi}]
        tin.append(f"Đã gán tọa độ cho {len(da_gan)}/{len(moi)} cột theo tên.")
        if thieu:
            tin.append("Cột chưa có tọa độ: " + ", ".join(thieu[:20]) + ("…" if len(thieu) > 20 else ""))
        if thua:
            tin.append("Điểm không khớp tên cột nào: " + ", ".join(thua[:20]) + ("…" if len(thua) > 20 else ""))
    elif cach == "thu_tu":
        n = min(len(moi), len(ds_diem))
        for c, d in zip(moi, ds_diem):
            c.x, c.y = d.x, d.y
        tin.append(f"Đã gán tọa độ cho {n}/{len(moi)} cột theo thứ tự.")
        if len(moi) != len(ds_diem):
            tin.append(f"Số cột ({len(moi)}) khác số điểm ({len(ds_diem)}) – kiểm tra lại.")
    else:
        raise ValueError(f"Cách gán '{cach}' không hợp lệ")
    return moi, tin
