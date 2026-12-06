"""Nạp thư viện bản vẽ chi tiết (file DWG / DXF cũ: xà, móng, tiếp địa, sơ đồ cột...).

Mỗi file đi qua 4 bước:
  1. DWG -> DXF bằng chương trình chuyển đổi ngoài. File DXF thì bỏ qua bước này. Dùng được hai bộ chuyển
     (cùng cách gọi "-y -o <ra.dxf> <vào.dwg>"):
       - dwg2dxf_acs (mã nguồn trong cong_cu/dwg2dxf_acs, dựa trên thư viện ACadSharp) – nên dùng: đọc được
         cả những file DWG đời 2004 / 2007 mà LibreDWG giải mã hỏng;
       - dwg2dxf của LibreDWG.
  2. Chuyển chữ VNI / TCVN3 sang Unicode, đổi kiểu chữ sang Arial / Times (ldcad.drawing.chu_cu).
  3. Lưu bản DXF Unicode + ảnh xem trước để đối chiếu với bản gốc.
  4. Ghi một dòng vào danh mục (Excel): phiên bản DWG, số đối tượng, kích thước, các tiêu đề đọc được.

File gốc không bị sửa. Kết quả nằm trong thư mục xuất (mặc định output/thu_vien, không đưa lên GitHub).

Chạy:  python -m ldcad.thu_vien dau_vao/02_thu_vien_ban_ve_chi_tiet -o output/thu_vien
       (chỉ định chương trình chuyển đổi: --dwg2dxf <đường dẫn>, hoặc biến môi trường LDCAD_DWG2DXF;
        không chỉ định thì tìm dwg2dxf_acs rồi dwg2dxf trong PATH)
"""
from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import ezdxf
from ezdxf import bbox, recover

from .core.config import chuan_bi_dau_ra
from .drawing.chu_cu import chuyen_ban_ve

PHIEN_BAN_DWG = {"AC1009": "R12", "AC1012": "R13", "AC1014": "R14", "AC1015": "2000", "AC1018": "2004",
                 "AC1021": "2007", "AC1024": "2010", "AC1027": "2013", "AC1032": "2018"}


def tim_bo_chuyen(chi_dinh: str | None = None) -> str | None:
    """Đường dẫn chương trình chuyển DWG -> DXF: tham số -> biến môi trường LDCAD_DWG2DXF -> PATH
    (ưu tiên dwg2dxf_acs, rồi dwg2dxf của LibreDWG)."""
    for ung_vien in (chi_dinh, os.environ.get("LDCAD_DWG2DXF")):
        if ung_vien and Path(ung_vien).is_file():
            return str(ung_vien)
    return shutil.which("dwg2dxf_acs") or shutil.which("dwg2dxf")


def phien_ban_dwg(path: Path) -> str:
    try:
        ma = Path(path).read_bytes()[:6].decode("ascii", "replace")
    except OSError:
        return ""
    return PHIEN_BAN_DWG.get(ma, ma)


def dwg_sang_dxf(dwg: Path, dxf: Path, bo_chuyen: str, cho_toi_da: int = 900) -> tuple[str, int]:
    """Chuyển một file. Trả về (lỗi, số lỗi bộ chuyển đổi báo khi giải mã DWG); lỗi = '' là tạo được DXF.
    Số lỗi > 0 nghĩa là DXF có thể thiếu / sai đối tượng -> phải đối chiếu với bản gốc."""
    dxf.parent.mkdir(parents=True, exist_ok=True)
    if dxf.exists():
        dxf.unlink()
    try:
        r = subprocess.run([bo_chuyen, "-y", "-o", str(dxf), str(dwg)], capture_output=True, text=True,
                           errors="replace", timeout=cho_toi_da)
    except subprocess.TimeoutExpired:
        return f"chuyển đổi quá {cho_toi_da} giây", 0
    except OSError as e:
        return f"không chạy được chương trình chuyển đổi: {e}", 0
    so_loi = sum(1 for d in (r.stderr or "").splitlines() if d.lstrip().startswith("ERROR"))
    if not dxf.exists() or dxf.stat().st_size == 0:
        return "chương trình chuyển đổi không tạo ra file DXF: " + " ".join((r.stderr or r.stdout).split())[-200:], so_loi
    return "", so_loi


def noi_dong_bi_cat(du_lieu: bytes) -> tuple[bytes, int]:
    """Sửa lỗi của dwg2dxf (LibreDWG): chuỗi dài hơn 255 ký tự bị ngắt xuống dòng mà không ghi mã
    nhóm cho phần sau, làm lệch toàn bộ cấu trúc file. Ở vị trí phải là mã nhóm mà dòng không phải
    số nguyên thì đó là phần nối của chuỗi trước -> ghép lại. Trả về (dữ liệu đã sửa, số chỗ ghép)."""
    dong = du_lieu.split(b"\n")
    ra: list[bytes] = []
    so_ghep = 0
    i, n = 0, len(dong)
    while i < n:
        ma = dong[i].strip()
        if i + 1 >= n:                              # dòng lẻ cuối file (thường là dòng trống)
            ra.append(dong[i])
            break
        if ra and not (ma.isdigit() or (ma[:1] == b"-" and ma[1:].isdigit())):
            duoi = b"\r" if ra[-1].endswith(b"\r") else b""
            ra[-1] = ra[-1].rstrip(b"\r") + dong[i].rstrip(b"\r") + duoi
            so_ghep += 1
            i += 1
            continue
        ra.append(dong[i])
        ra.append(dong[i + 1])
        i += 2
    return b"\n".join(ra), so_ghep


def mo_dxf(path: Path):
    """Mở DXF do chương trình chuyển đổi tạo ra: sửa dòng bị cắt, đọc ở chế độ phục hồi (có kiểm tra
    và tự sửa bảng, handle...). Trả về (doc, ghi chú)."""
    import io

    du_lieu, so_ghep = noi_dong_bi_cat(Path(path).read_bytes())
    doc, kiem = recover.read(io.BytesIO(du_lieu))
    ghi_chu = []
    if so_ghep:
        ghi_chu.append(f"ghép {so_ghep} dòng chữ dài bị cắt")
    if kiem.errors:
        ghi_chu.append(f"{len(kiem.errors)} lỗi cấu trúc không tự sửa được")
    return doc, "; ".join(ghi_chu)


def _hop_chu(e) -> tuple[float, float, float, float] | None:
    """Khung bao ước lượng của TEXT / MTEXT theo số ký tự và cỡ chữ. Không dùng bề rộng khai báo của
    MTEXT vì bản vẽ cũ hay khai rất rộng (gấp trăm lần dòng chữ), làm sai vùng vẽ."""
    try:
        if e.dxftype() == "MTEXT":
            dong = e.plain_text().split("\n") or [""]
            h = e.dxf.get("char_height", 1.0) or 1.0
            dai, cao = max(len(d) for d in dong) * h * 0.75, len(dong) * h * 1.6
            rong_khai = e.dxf.get("width", 0) or 0
            if 0 < rong_khai < dai:                     # chữ tự xuống dòng trong bề rộng khai báo
                cao *= math.ceil(dai / rong_khai)
                dai = rong_khai
            ap = e.dxf.get("attachment_point", 1)
            lech_x, lech_y = ((ap - 1) % 3) / 2, 1 - ((ap - 1) // 3) / 2
            goc = e.get_rotation() if hasattr(e, "get_rotation") else e.dxf.get("rotation", 0)
            neo = e.dxf.insert
        else:
            h = e.dxf.get("height", 1.0) or 1.0
            dai, cao = len(e.dxf.text) * h * 0.75 * (e.dxf.get("width", 1.0) or 1.0), h
            can = e.dxf.get("halign", 0)
            lech_x, lech_y = {0: 0.0, 2: 1.0}.get(can, 0.5), 0.0
            neo = e.dxf.insert if can == 0 or not e.dxf.hasattr("align_point") else e.dxf.align_point
            goc = e.dxf.get("rotation", 0)
    except Exception:              # chữ thiếu thuộc tính: bỏ qua
        return None
    c, sn = math.cos(math.radians(goc)), math.sin(math.radians(goc))
    xs, ys = [], []
    for u, v in ((-lech_x * dai, -lech_y * cao), ((1 - lech_x) * dai, -lech_y * cao),
                 ((1 - lech_x) * dai, (1 - lech_y) * cao), (-lech_x * dai, (1 - lech_y) * cao)):
        xs.append(neo.x + u * c - v * sn)
        ys.append(neo.y + u * sn + v * c)
    return min(xs), min(ys), max(xs), max(ys)


def _bao(ds) -> tuple[float, float, float, float]:
    return min(h[0] for h in ds), min(h[1] for h in ds), max(h[2] for h in ds), max(h[3] for h in ds)


def _bo_nhom_lac(hop: list) -> list:
    """Bỏ các nhóm nhỏ đối tượng nằm tách hẳn khỏi phần chính: trên từng trục, tìm khe trống lớn
    nhất giữa các khung bao; nếu khe rộng hơn nửa bề rộng phía đông đối tượng và phía bên kia chỉ
    có dưới 10% số đối tượng thì phía đó là 'lạc'. Lặp đến khi không còn khe như vậy."""
    giu = hop
    for _ in range(20):
        doi = False
        for a, b in ((0, 2), (1, 3)):
            if len(giu) < 2:
                return giu
            ds = sorted(giu, key=lambda h: h[a])
            khe, cat, mep = 0.0, 0, ds[0][b]            # mep: mép xa nhất của các khung đã duyệt
            for i in range(1, len(ds)):
                if ds[i][a] - mep > khe:
                    khe, cat = ds[i][a] - mep, i
                mep = max(mep, ds[i][b])
            if not cat:
                continue
            lon, nho = (ds[:cat], ds[cat:]) if cat >= len(ds) - cat else (ds[cat:], ds[:cat])
            trai_lon = max(h[b] for h in lon) - min(h[a] for h in lon)
            if len(nho) <= max(1, len(ds) // 10) and khe > 0.5 * max(trai_lon, 1e-9):
                giu, doi = lon, True
        if not doi:
            break
    return giu


def phan_tich_vung(lay) -> tuple[tuple[float, float, float, float] | None, int, int]:
    """Khung bao phần chính của bản vẽ, số đối tượng lạc ở xa và số vòng tròn lớn bị bỏ khi tính khung.
    Bản vẽ cũ hay có (1) vài đối tượng lạc ở rất xa, (2) vòng tròn rất lớn trùm ra ngoài bản vẽ;
    tính cả vào thì bản vẽ chỉ còn là một chấm trên ảnh."""
    hop = []                                            # (x0, y0, x1, y1, là vòng tròn?)
    for e in lay:
        loai = e.dxftype()
        if loai in ("TEXT", "MTEXT"):
            h = _hop_chu(e)
            if h:
                hop.append((*h, False))
            continue
        try:
            x = bbox.extents([e], fast=True)
        except Exception:          # đối tượng hỏng: bỏ qua, không dừng cả file
            continue
        if x.has_data:
            hop.append((x.extmin.x, x.extmin.y, x.extmax.x, x.extmax.y, loai == "CIRCLE"))
    if not hop:
        return None, 0, 0
    khac = _bo_nhom_lac([h for h in hop if not h[4]])
    tron = [h for h in hop if h[4]]
    if not khac:
        return _bao(tron), 0, 0
    u = _bao(khac)
    canh_nho = min(u[2] - u[0], u[3] - u[1])
    giu, so_tron = list(khac), 0
    for h in tron:
        ngoai = h[0] < u[0] or h[1] < u[1] or h[2] > u[2] or h[3] > u[3]
        if ngoai and h[2] - h[0] > 0.5 * canh_nho:
            so_tron += 1
        elif not ngoai or _gan(h, u):
            giu.append(h)
    so_lac = len(hop) - len(giu) - so_tron
    return _bao(giu), so_lac, so_tron


def _gan(h, u) -> bool:
    """Hộp h nằm sát khung u (cách không quá 10% cạnh khung)?"""
    lx, ly = 0.1 * (u[2] - u[0]), 0.1 * (u[3] - u[1])
    return h[0] >= u[0] - lx and h[2] <= u[2] + lx and h[1] >= u[1] - ly and h[3] <= u[3] + ly


def vung_chinh(lay) -> tuple[float, float, float, float] | None:
    return phan_tich_vung(lay)[0]


def ve_anh(doc, png: Path, vung=None, rong_inch: float = 18, dpi: int = 110) -> Path:
    """Ảnh xem trước Model (đen trắng). vung = (x0, y0, x1, y1); bỏ trống thì tự tìm vùng chính."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    from .drawing.plan import _chuan_bi_phong_xem_truoc

    _chuan_bi_phong_xem_truoc()
    msp = doc.modelspace()
    vung = vung or vung_chinh(msp)
    if vung is None:
        raise ValueError("Model không có đối tượng nào vẽ được")
    x0, y0, x1, y1 = vung
    le = 0.02 * max(x1 - x0, y1 - y0)
    x0, y0, x1, y1 = x0 - le, y0 - le, x1 + le, y1 + le
    cao = max(3.0, min(rong_inch * (y1 - y0) / max(x1 - x0, 1e-9), 26.0))
    # hình bị chặn chiều cao thì nới vùng vẽ cho đúng tỉ lệ hình (bản vẽ không bị méo, không bị cắt)
    thua_x = (y1 - y0) * rong_inch / cao - (x1 - x0)
    if thua_x > 0:
        x0, x1 = x0 - thua_x / 2, x1 + thua_x / 2
    else:
        thua_y = (x1 - x0) * cao / rong_inch - (y1 - y0)
        y0, y1 = y0 - thua_y / 2, y1 + thua_y / 2
    fig = plt.figure(figsize=(rong_inch, cao))
    try:
        ax = fig.add_axes([0, 0, 1, 1])
        cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK)
        Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(msp, finalize=True)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        fig.set_size_inches(rong_inch, cao)
        png.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(png, dpi=dpi)
    finally:
        plt.close(fig)
    return png


def _chu_cua(e) -> str:
    t = e.plain_text() if e.dxftype() == "MTEXT" else e.dxf.text
    for ma in ("%%U", "%%u", "%%O", "%%o"):         # mã gạch chân / gạch trên của TEXT
        t = str(t).replace(ma, "")
    return " ".join(str(t).split())


def tieu_de(doc, toi_da: int = 8) -> list[str]:
    """Các dòng chữ to nhất trong Model + trong block: thường là tên bản vẽ / tên chi tiết."""
    ung_vien: dict[str, float] = {}
    for blk in doc.blocks:
        if blk.name.lower().startswith("*paper"):
            continue
        for e in blk:
            if e.dxftype() not in ("TEXT", "MTEXT"):
                continue
            t = _chu_cua(e)
            cao = e.dxf.get("char_height" if e.dxftype() == "MTEXT" else "height", 0) or 0
            if len(t) >= 6 and sum(c.isalpha() for c in t) >= 4:
                ung_vien[t] = max(ung_vien.get(t, 0), cao)
    return [t for t, _ in sorted(ung_vien.items(), key=lambda kv: -kv[1])[:toi_da]]


def nap_file(nguon: Path, thu_muc_ra: Path, bo_chuyen: str | None, ve: bool = True) -> dict:
    """Xử lý một file DWG / DXF. Không ném lỗi: mọi trục trặc ghi vào khóa 'loi' / 'ghi_chu'."""
    kq: dict = {"file": nguon.name, "kb": round(nguon.stat().st_size / 1024), "loi": "", "ghi_chu": ""}
    ten = nguon.stem
    dxf_tho = nguon
    if nguon.suffix.lower() == ".dwg":
        kq["phien_ban"] = phien_ban_dwg(nguon)
        if not bo_chuyen:
            kq["loi"] = "chưa có chương trình chuyển DWG sang DXF (dwg2dxf)"
            return kq
        dxf_tho = thu_muc_ra / "_tho" / (ten + ".dxf")
        loi, kq["loi_giai_ma"] = dwg_sang_dxf(nguon, dxf_tho, bo_chuyen)
        if loi:
            kq["loi"] = loi
            return kq
    try:
        doc, ghi_chu = mo_dxf(dxf_tho)
    except Exception as e:                      # DXF hỏng cấu trúc, phục hồi cũng không đọc nổi
        kq["loi"] = (f"bộ chuyển đổi giải mã hỏng file này ({type(e).__name__}) – cần lưu sang DXF bằng "
                     "AutoCAD rồi nạp lại")
        return kq
    if kq.get("loi_giai_ma"):
        ghi_chu = "; ".join(x for x in (ghi_chu, f"bộ chuyển đổi báo {kq['loi_giai_ma']} lỗi khi giải mã DWG – "
                                                  "phải đối chiếu ảnh với bản gốc") if x)
    kq["ghi_chu"] = ghi_chu
    kq.setdefault("phien_ban", PHIEN_BAN_DWG.get(doc.dxfversion, doc.dxfversion))
    msp = doc.modelspace()
    dem = Counter(e.dxftype() for e in msp)
    kq["so_doi_tuong"] = sum(dem.values())
    kq["so_block"] = len([b for b in doc.blocks if not b.name.startswith("*")])
    kq["layout"] = [l.name for l in doc.layouts if l.name != "Model"]
    kq["chu_da_chuyen"] = chuyen_ban_ve(doc)
    kq["tieu_de"] = tieu_de(doc)
    if not kq["so_doi_tuong"]:
        kq["loi"] = "Model trống sau khi chuyển đổi (chỉ đọc được các block) – cần lưu sang DXF bằng AutoCAD rồi nạp lại"
    else:
        vung, so_lac, so_tron = phan_tich_vung(msp)
        if vung:
            kq["kich_thuoc"] = (round(vung[2] - vung[0], 1), round(vung[3] - vung[1], 1))
        them = []
        if so_lac:
            them.append(f"{so_lac} đối tượng nằm tách xa phần chính (không nằm trong ảnh)")
        if so_tron:
            them.append(f"{so_tron} vòng tròn lớn trùm ra ngoài bản vẽ (không tính khi căn ảnh) – xem bản gốc có không")
        kq["ghi_chu"] = "; ".join(x for x in [kq["ghi_chu"], *them] if x)
        if ve and vung:
            try:
                kq["anh"] = ve_anh(doc, thu_muc_ra / "anh" / (ten + ".png"), vung).name
            except Exception as e:              # lỗi dựng ảnh không được làm mất bản DXF đã chuyển
                kq["ghi_chu"] = "; ".join(x for x in (kq["ghi_chu"], f"không dựng được ảnh: {str(e)[:120]}") if x)
    dich = thu_muc_ra / "dxf" / (ten + ".dxf")
    dich.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.saveas(dich)
        kq["dxf"] = dich.name
    except Exception as e:
        kq["loi"] = "; ".join(x for x in (kq["loi"], f"không lưu được DXF Unicode: {str(e)[:150]}") if x)
    return kq


def ghi_danh_muc(ds: list[dict], path: Path) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "ThuVien"
    cot = ["TT", "Thư mục", "File gốc", "Dung lượng (KB)", "Phiên bản", "Số đối tượng", "Số block",
           "Kích thước vùng vẽ (đơn vị bản vẽ)", "Chữ đã chuyển mã", "Tiêu đề đọc được", "Kết quả", "Ghi chú"]
    ws.append(cot)
    for i, k in enumerate(ds, 1):
        kt = k.get("kich_thuoc")
        ws.append([i, k.get("thu_muc", ""), k["file"], k["kb"], k.get("phien_ban", ""), k.get("so_doi_tuong"),
                   k.get("so_block"), f"{kt[0]:g} x {kt[1]:g}" if kt else "",
                   ", ".join(f"{a}: {b}" for a, b in (k.get("chu_da_chuyen") or {}).items()),
                   "\n".join(k.get("tieu_de") or []), "LỖI: " + k["loi"] if k["loi"] else "Đọc được",
                   k.get("ghi_chu", "")])
    for c in ws[1]:
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    for j, rong in enumerate([5, 28, 44, 10, 10, 10, 9, 18, 18, 60, 30, 34], 1):
        ws.column_dimensions[get_column_letter(j)].width = rong
    for hang in ws.iter_rows(min_row=2):
        for c in hang:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def nap_thu_muc(thu_muc: Path, thu_muc_ra: Path, bo_chuyen: str | None, ve: bool = True, bao=print) -> list[dict]:
    """Xử lý mọi file .dwg / .dxf trong thư mục (kể cả thư mục con), ghi danh mục Excel."""
    thu_muc = Path(thu_muc)
    files = sorted(p for p in thu_muc.rglob("*") if p.suffix.lower() in (".dwg", ".dxf") and p.is_file())
    ds = []
    for i, p in enumerate(files, 1):
        con = p.parent.relative_to(thu_muc)
        k = nap_file(p, Path(thu_muc_ra) / con, bo_chuyen, ve)
        k["thu_muc"] = str(con) if str(con) != "." else ""
        ds.append(k)
        bao(f"[{i}/{len(files)}] {p.name}: " + ("LỖI – " + k["loi"] if k["loi"] else
                                                  f"{k.get('so_doi_tuong', 0)} đối tượng, chữ chuyển mã {k.get('chu_da_chuyen')}"))
    ghi_danh_muc(ds, Path(thu_muc_ra) / "danh_muc_thu_vien.xlsx")
    return ds


def main(argv=None) -> int:
    chuan_bi_dau_ra()
    ap = argparse.ArgumentParser(description="Nạp thư viện bản vẽ chi tiết DWG/DXF: chuyển DXF Unicode + ảnh + danh mục")
    ap.add_argument("thu_muc", help="thư mục chứa file .dwg / .dxf")
    ap.add_argument("-o", "--out", default="output/thu_vien")
    ap.add_argument("--dwg2dxf", help="đường dẫn chương trình chuyển DWG sang DXF (dwg2dxf_acs hoặc dwg2dxf của LibreDWG)")
    ap.add_argument("--khong-anh", action="store_true", help="không dựng ảnh xem trước (nhanh hơn)")
    a = ap.parse_args(argv)
    if not Path(a.thu_muc).is_dir():
        print(f"[Lỗi] Không thấy thư mục {a.thu_muc}")
        return 1
    bo_chuyen = tim_bo_chuyen(a.dwg2dxf)
    if not bo_chuyen:
        print("[Cảnh báo] Chưa có chương trình chuyển DWG sang DXF: chỉ xử lý được file .dxf. "
              "Trong AutoCAD có thể lưu bản vẽ dạng DXF (Save As) rồi chạy lại.")
    ds = nap_thu_muc(Path(a.thu_muc), Path(a.out), bo_chuyen, ve=not a.khong_anh)
    loi = [k for k in ds if k["loi"]]
    print(f"Xong: {len(ds) - len(loi)}/{len(ds)} file đọc được. Danh mục: {Path(a.out) / 'danh_muc_thu_vien.xlsx'}")
    return 0 if ds and not loi else 2 if ds else 1


if __name__ == "__main__":
    sys.exit(main())
