"""Đóng gói LĐ-CAD thành thư mục chạy độc lập (không cần cài Python).

    pip install -r requirements.txt pyinstaller
    python dong_goi/dong_goi.py

Kết quả: dist/LDCAD/ gồm file chạy (LDCAD.exe trên Windows), templates/, samples/, HUONG_DAN.txt.
Đóng gói trên hệ điều hành nào thì chạy được trên hệ điều hành đó (bản Windows phải dựng trên Windows).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
DICH = GOC / "dist" / "LDCAD"


def main() -> int:
    lenh = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", "LDCAD",
        "--distpath", str(GOC / "dist"), "--workpath", str(GOC / "build"), "--specpath", str(GOC / "build"),
        "--paths", str(GOC),
        "--collect-submodules", "ezdxf", "--collect-data", "ezdxf",
        "--hidden-import", "matplotlib.backends.backend_agg",
        "--hidden-import", "matplotlib.backends.backend_pdf",
        "--exclude-module", "tkinter", "--exclude-module", "pytest", "--exclude-module", "pandas",
        str(GOC / "dong_goi" / "ldcad_gui.py"),
    ]
    kq = subprocess.run(lenh, cwd=GOC)
    if kq.returncode:
        return kq.returncode
    for ten in ("templates", "samples"):
        shutil.copytree(GOC / ten, DICH / ten, dirs_exist_ok=True)
    for ten in ("HUONG_DAN.txt", "Chay thu voi so lieu mau.bat"):
        shutil.copy2(GOC / "dong_goi" / ten, DICH / ten)
    print("Đã đóng gói:", DICH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
