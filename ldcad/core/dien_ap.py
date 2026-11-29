"""Đọc cấp điện áp người dùng nhập ('22 kV', '0,4kV', '380V'...)."""
from __future__ import annotations

import re


_SO = r"(\d+(?:[.,]\d+)?)"


def cap_dien_ap_kv(text: str) -> float | None:
    """'22 kV' -> 22.0 ; '0,4kV' -> 0.4 ; '380V' / '380/220 V' -> 0.38 ; '3 pha 0,4kV' -> 0.4 ;
    không đọc được -> None. Ưu tiên số đi liền đơn vị kV/V; không ghi đơn vị thì hiểu là kV."""
    t = (text or "").lower()
    m = re.search(_SO + r"(?:\s*/\s*" + _SO + r")?\s*(kv|v)\b", t)
    if m:
        u = float(m.group(1).replace(",", "."))
        return u / 1000 if m.group(3) == "v" else u
    m = re.search(_SO, t)
    return float(m.group(1).replace(",", ".")) if m else None


def nhom_dien_ap(text: str) -> str:
    """'HẠ ÁP' (≤ 1 kV) | 'TRUNG ÁP' (≤ 35 kV) | 'CAO ÁP' | '' nếu không rõ."""
    u = cap_dien_ap_kv(text)
    if u is None:
        return ""
    return "HẠ ÁP" if u <= 1 else "TRUNG ÁP" if u <= 35 else "CAO ÁP"
