"""Mô hình dữ liệu: Dự án -> Tuyến -> Cột."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# Chức năng cột. Giá trị là chữ hiển thị/nhập trong Excel.
CHUC_NANG = ("Đỡ", "Néo thẳng", "Néo góc", "Néo cuối")


@dataclass
class Cot:
    ten: str                      # Tên cột, vd "1", "12A"
    loai_cot: str = ""            # vd "LT-12B"
    chuc_nang: str = "Đỡ"         # một trong CHUC_NANG
    khoang_cot: float | None = None   # m, tính từ cột trước; cột đầu để trống
    goc_lai: float = 0.0          # độ; + lái phải, - lái trái
    x: float | None = None        # tọa độ (m), nếu có thì ưu tiên dùng
    y: float | None = None
    xa: str = ""
    mong: str = ""
    tiep_dia: str = ""
    ghi_chu: str = ""


@dataclass
class Tuyen:
    ten: str = "Tuyến 1"
    huong_dau: float = 0.0        # phương vị đoạn đầu, độ, tính từ trục X ngược chiều kim đồng hồ
    cot: list[Cot] = field(default_factory=list)

    # ---- hình học ----
    def toa_do(self) -> list[tuple[float, float]]:
        """Tọa độ từng cột. Nếu mọi cột có X,Y thì dùng X,Y; ngược lại
        tính từ khoảng cột và góc lái, bắt đầu tại (0,0)."""
        if self.cot and all(c.x is not None and c.y is not None for c in self.cot):
            return [(float(c.x), float(c.y)) for c in self.cot]
        pts: list[tuple[float, float]] = []
        huong = math.radians(self.huong_dau)
        x = y = 0.0
        for i, c in enumerate(self.cot):
            if i > 0:
                kc = c.khoang_cot or 0.0
                x += kc * math.cos(huong)
                y += kc * math.sin(huong)
            pts.append((x, y))
            # lái phải (+) = quay theo chiều kim đồng hồ
            huong -= math.radians(c.goc_lai or 0.0)
        return pts

    def khoang_cot_thuc(self) -> list[float]:
        """Chiều dài các khoảng cột theo tọa độ (n-1 phần tử)."""
        p = self.toa_do()
        return [math.dist(p[i], p[i + 1]) for i in range(len(p) - 1)]

    def chieu_dai(self) -> float:
        return sum(self.khoang_cot_thuc())


@dataclass
class ThongTin:
    ten_cong_trinh: str = "[cần điền]"
    dia_diem: str = "[cần điền]"
    cap_dien_ap: str = "22 kV"
    day_dan: str = "[cần điền]"
    so_pha: int = 3
    ty_le: int = 2000             # tỷ lệ bản vẽ 1:ty_le
    don_vi_thiet_ke: str = "[cần điền]"


@dataclass
class DuAn:
    thong_tin: ThongTin = field(default_factory=ThongTin)
    tuyen: list[Tuyen] = field(default_factory=list)
