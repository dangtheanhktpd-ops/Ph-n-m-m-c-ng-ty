"""Các bộ quy cách thể hiện bản vẽ, chọn theo Điện lực (ô "Quy cách" của dự án)."""
from __future__ import annotations

from .chung import QuyCach
from .thai_binh import ThaiBinh
from .thai_nguyen import ThaiNguyen

MAC_DINH = "Thái Nguyên"
_CAC_BO: dict[str, QuyCach] = {qc.ten: qc for qc in (ThaiNguyen(), ThaiBinh())}
DANH_SACH = tuple(_CAC_BO)


def lay_quy_cach(ten: str | None) -> QuyCach:
    """Bộ quy cách theo tên; tên trống -> mặc định. Tên lạ -> KeyError (đã chặn ở bước kiểm tra)."""
    return _CAC_BO[(ten or MAC_DINH).strip()]
