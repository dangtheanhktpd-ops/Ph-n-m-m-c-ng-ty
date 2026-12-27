"""Ghép mã nguồn trong src/ và thư viện trong vendor/ thành MỘT file SuaAnh.html.

Chạy:  python sua_anh/dung.py

File kết quả tự chứa mọi thứ (không cần mạng, không cần cài đặt): bấm đúp là mở
bằng trình duyệt. Chỉ dùng thư viện chuẩn của Python.
"""
from __future__ import annotations

import pathlib
import sys

GOC = pathlib.Path(__file__).resolve().parent
KET_QUA = GOC / "SuaAnh.html"


def doc(duong_dan: str) -> str:
    return (GOC / duong_dan).read_text(encoding="utf-8")


def an_toan_trong_script(ma: str, ten: str) -> str:
    """Mã nhúng trong thẻ <script> không được chứa chuỗi làm trình duyệt đóng thẻ sớm."""
    if "</script" in ma.lower():
        raise SystemExit(f"{ten}: có chuỗi '</script' – không nhúng trực tiếp được")
    # '<!--' trong thẻ script làm đổi cách trình duyệt tìm thẻ đóng; '<\!--' trong JS vẫn là '<!--'
    return ma.replace("<!--", "<\\!--")


def main() -> int:
    khung = doc("src/khung.html")
    cac_file = sorted((GOC / "src" / "js").glob("*.js"))
    app = "\n".join(f"/* ===== {f.name} ===== */\n" + f.read_text(encoding="utf-8") for f in cac_file)
    app = "(function () {\n" + app + "\n})();"
    phan = {
        "/*{{CSS}}*/": doc("src/giao_dien.css"),
        "/*{{PDFJS}}*/": an_toan_trong_script(doc("vendor/pdf.min.js"), "pdf.min.js"),
        "/*{{PDFLIB}}*/": an_toan_trong_script(doc("vendor/pdf-lib.min.js"), "pdf-lib.min.js"),
        "/*{{PDFWORKER}}*/": an_toan_trong_script(doc("vendor/pdf.worker.min.js"), "pdf.worker.min.js"),
        "/*{{AGPSD}}*/": an_toan_trong_script(doc("vendor/ag-psd.min.js"), "ag-psd.min.js"),
        "/*{{APP}}*/": an_toan_trong_script(app, "mã phần mềm"),
    }
    for cho, noi_dung in phan.items():
        if khung.count(cho) != 1:
            raise SystemExit(f"khung.html phải có đúng một chỗ {cho}")
        khung = khung.replace(cho, noi_dung)
    KET_QUA.write_text(khung, encoding="utf-8", newline="\n")
    print(f"Đã dựng {KET_QUA.name}: {KET_QUA.stat().st_size / 1e6:.2f} MB, {len(cac_file)} file mã nguồn")
    return 0


if __name__ == "__main__":
    sys.exit(main())
