"""Đọc cấp điện áp người dùng nhập ('22 kV', '0,4kV', '380V'...)."""
from __future__ import annotations

import re


def cap_dien_ap_kv(text: str) -> float | None:
    """'22 kV' -> 22.0 ; '0,4kV' -> 0.4 ; '380V' / '380/220 V' -> 0.38 ; không đọc được -> None.
    Không ghi đơn vị thì hiểu là kV."""
    m = re.search(r"(\d+(?:[.,]\d+)?)(?:\s*/\s*\d+(?:[.,]\d+)?)?\s*(kv|v)?", (text or "").lower())
    if not m:
        return None
    u = float(m.group(1).replace(",", "."))
    return u / 1000 if m.group(2) == "v" else u


def nhom_dien_ap(text: str) -> str:
    """'HẠ ÁP' (≤ 1 kV) | 'TRUNG ÁP' (≤ 35 kV) | 'CAO ÁP' | '' nếu không rõ."""
    u = cap_dien_ap_kv(text)
    if u is None:
        return ""
    return "HẠ ÁP" if u <= 1 else "TRUNG ÁP" if u <= 35 else "CAO ÁP"
