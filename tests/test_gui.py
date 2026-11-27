import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from ldcad.app.main_window import CuaSoChinh  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_mo_mau_va_sua_o(app):
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    assert w.bang.rowCount() == 10
    assert w.so_loi == 0
    w.bang.item(1, 1).setText("")       # xóa loại cột C2
    w.cap_nhat()
    assert w.so_loi == 1
    w.bang.item(1, 3).setText("abc")    # khoảng cột sai định dạng
    w.cap_nhat()
    assert w.so_loi >= 2


def test_them_xoa_cot(app):
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    w.bang.selectRow(9)
    w.them_cot()
    assert w.bang.rowCount() == 11
    w.xoa_cot()
    assert w.bang.rowCount() == 10
