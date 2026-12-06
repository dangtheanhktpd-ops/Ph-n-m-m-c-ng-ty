"""Mô hình dữ liệu: Dự án -> Tuyến -> Cột."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# Chức năng cột. Giá trị là chữ hiển thị/nhập trong Excel.
CHUC_NANG = ("Đỡ", "Néo thẳng", "Néo góc", "Néo cuối")
# Trạng thái cột / đoạn dây – quyết định ký hiệu và nét vẽ trên mặt bằng.
TRANG_THAI_COT = ("Hiện có", "Xây mới", "Thay mới")
TRANG_THAI_DAY = ("Hiện có", "Sửa chữa", "Xây mới")


@dataclass
class Cot:
    ten: str                      # Tên cột, vd "1", "12A"
    loai_cot: str = ""            # vd "LT-12B"
    chuc_nang: str = "Đỡ"         # một trong CHUC_NANG
    khoang_cot: float | None = None   # m, tính từ cột trước; cột đầu để trống
    goc_lai: float = 0.0          # độ; + lái phải, - lái trái
    x: float | None = None        # tọa độ VN-2000 (m): X = hướng Bắc, Y = hướng Đông
    y: float | None = None        # nếu MỌI cột có X,Y thì vẽ theo tọa độ
    xa: str = ""
    mong: str = ""
    tiep_dia: str = ""
    ghi_chu: str = ""
    trang_thai: str = "Xây mới"       # trạng thái cột, một trong TRANG_THAI_COT
    trang_thai_day: str = "Xây mới"   # đoạn dây từ cột trước tới cột này, một trong TRANG_THAI_DAY
    day: str = ""                     # loại dây của đoạn đó, vd "VX-4x120"; trống = dây dẫn chung của dự án
    # ---- số liệu cho bảng vật liệu từng vị trí cột (để trống nếu không có) ----
    # Số lượng ghi liền trước mã: "2KH4x120" = 2 bộ KH4x120; nhiều mã nối bằng "+": "3CN-35+2SĐ-35"
    ten_cu: str = ""                  # số cột hiện trạng (trước cải tạo)
    day_cu: str = ""                  # dây hiện trạng thu hồi của đoạn từ cột trước
    loai_cot_cu: str = ""             # loại cột hiện trạng bị thay (khi cột "Thay mới")
    co_de: str = ""                   # cổ dề / gông cột / giằng cột
    cau_dao: str = ""                 # cầu dao cách ly
    cach_dien: str = ""               # cách điện (sứ, chuỗi néo)
    phu_kien: str = ""                # phụ kiện khác (kẹp cáp, khóa...)
    bien_bao: str = ""                # biển báo
    kep: str = ""                     # kẹp treo / hãm cáp (hạ áp)
    ghip: str = ""                    # ghíp đấu
    bit_dau_cap: str = ""             # bịt đầu cáp
    cat_pha: str = ""                 # cắt phá hoàn trả bê tông + chụp đầu cột


@dataclass
class Tuyen:
    ten: str = "Tuyến 1"
    huong_dau: float = 0.0        # phương vị đoạn đầu, độ, tính từ trục X ngược chiều kim đồng hồ
    cot: list[Cot] = field(default_factory=list)

    # ---- hình học ----
    def dung_xy(self) -> bool:
        return bool(self.cot) and all(c.x is not None and c.y is not None for c in self.cot)

    def xy_mot_phan(self) -> bool:
        """Có cột nhập X,Y nhưng không đủ -> đang bỏ qua tọa độ."""
        return not self.dung_xy() and any(c.x is not None or c.y is not None for c in self.cot)

    def toa_do(self) -> list[tuple[float, float]]:
        """Tọa độ bản vẽ (ngang, đứng) của từng cột.
        - Mọi cột có X,Y (VN-2000): ngang = Y (Đông), đứng = X (Bắc).
        - Ngược lại: tính từ khoảng cột + góc lái, bắt đầu tại (0,0)."""
        if self.dung_xy():
            return [(float(c.y), float(c.x)) for c in self.cot]
        pts: list[tuple[float, float]] = []
        huong = math.radians(self.huong_dau)
        x = y = 0.0
        n = len(self.cot)
        for i, c in enumerate(self.cot):
            if i > 0:
                kc = c.khoang_cot or 0.0
                x += kc * math.cos(huong)
                y += kc * math.sin(huong)
            pts.append((x, y))
            # lái phải (+) = quay theo chiều kim đồng hồ; cột đầu/cuối không có góc lái
            if 0 < i < n - 1:
                huong -= math.radians(c.goc_lai or 0.0)
        return pts

    def goc_lai_thuc(self) -> list[float]:
        """Góc lái tại từng cột (độ, + phải / - trái) tính từ hình học; đầu/cuối = 0."""
        p = self.toa_do()
        kq = [0.0] * len(p)
        for i in range(1, len(p) - 1):
            a1 = math.atan2(p[i][1] - p[i - 1][1], p[i][0] - p[i - 1][0])
            a2 = math.atan2(p[i + 1][1] - p[i][1], p[i + 1][0] - p[i][0])
            if p[i] == p[i - 1] or p[i] == p[i + 1]:
                continue
            d = math.degrees(a1 - a2)               # quay cùng chiều kim đồng hồ = dương
            kq[i] = round((d + 180) % 360 - 180, 2)
        return kq

    def khoang_cot_thuc(self) -> list[float]:
        """Chiều dài các khoảng cột theo tọa độ (n-1 phần tử)."""
        p = self.toa_do()
        return [math.dist(p[i], p[i + 1]) for i in range(len(p) - 1)]

    def chieu_dai(self) -> float:
        return sum(self.khoang_cot_thuc())


@dataclass
class ThongTin:
    # Ô để trống thì khung tên để trống.
    ten_cong_trinh: str = ""
    dia_diem: str = ""
    cap_dien_ap: str = "22 kV"
    day_dan: str = ""
    so_pha: int = 3
    ty_le: int = 2000             # tỷ lệ mong muốn 1:ty_le (tự tăng nếu tuyến không vừa khổ A3)
    don_vi_thiet_ke: str = ""
    don_vi_cap_tren: str = ""
    thoi_gian: str = ""           # vd "2/2025"
    so_ban_ve: str = ""           # BVS / ký hiệu bản vẽ, vd "2025-CQT-KVPY-BS-01"
    quy_cach: str = "Thái Nguyên" # bộ quy cách thể hiện theo Điện lực (xem drawing/quy_cach)
    giai_doan: str = ""           # vd "B.C.K.T.K.T", "T.K.B.V.T.C"
    ten_ban_ve: str = ""          # trống = phần mềm tự đặt
    hang_muc: str = ""            # vd "PHẦN ĐƯỜNG DÂY TRUNG ÁP"; trống = tự suy từ cấp điện áp
    he_toa_do: str = ""           # ghi dưới bảng kê cột, vd "VN-2000, kinh tuyến trục 106°30', múi chiếu 3°"


@dataclass
class DuAn:
    thong_tin: ThongTin = field(default_factory=ThongTin)
    tuyen: list[Tuyen] = field(default_factory=list)
    canh_bao_nhap: list[str] = field(default_factory=list, compare=False)   # cảnh báo khi đọc file
