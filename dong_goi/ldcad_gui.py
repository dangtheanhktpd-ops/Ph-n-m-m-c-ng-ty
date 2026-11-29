"""Điểm vào của bản đóng gói LDCAD.exe (PyInstaller)."""
import sys

from ldcad.core.config import chuan_bi_dau_ra

chuan_bi_dau_ra()

from ldcad.app.main_window import chay  # noqa: E402 – phải chuẩn bị đầu ra trước khi nạp giao diện

sys.exit(chay())
