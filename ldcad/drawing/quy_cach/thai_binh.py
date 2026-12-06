"""Quy cách mặt bằng theo bản vẽ mẫu Điện lực Thái Bình (PDF anh gửi 28/11/2026,
công trình sửa chữa lớn đường dây 0,4 kV).

Số đo lấy từ bản scan (giả định bản gốc A3 in thu nhỏ ra A4), sai số ~±0,1 mm
(chữ), ~1 mm (khung). Có file DWG/DXF gốc thì chỉnh lại tại đây.

Đặc điểm: dây hiện có nét liền, dây SỬA CHỮA nét ẩn; cột hiện có ● ■, xây mới ○;
số hiệu cột chữ đậm, tên có '/' viết dạng phân số; khoảng cột chữ nằm ngang;
ô GHI CHÚ nằm ngay trên khung tên.
"""
from __future__ import annotations

from ezdxf.enums import TextEntityAlignment as CL

from .chung import QuyCach, chia_dong, la_cot_vuong, rong_chu, vi_tri_hop


class ThaiBinh(QuyCach):
    ten = "Thái Bình"
    LE = (25.0, 5.0, 5.0, 5.0)
    KICH_THUOC_COT = 2.0
    NET_COT_MOI = 0.25
    CACH_CHU_COT = 1.5            # từ tâm cột tới số hiệu cột
    CACH_CHU_KC = 1.2             # từ đường dây tới chữ khoảng cột

    CHU = {
        "so_hieu_cot": ("VN_ARIAL_DAM", 2.3),   # "2.14", phân số "2.4/1.3"
        "khoang_cot": ("VN_ARIAL", 2.0),        # "37", "50"
        "ghi_chu_tieu_de": ("VN_ARIAL_DAM", 1.8),
        "ghi_chu": ("VN_ARIAL", 1.8),
        "kt_don_vi_1": ("VN_ARIAL", 2.4),
        "kt_don_vi_2": ("VN_ARIAL_DAM", 2.4),
        "kt_cong_trinh": ("VN_TIMES_DAM", 2.0),
        "kt_ten_ban_ve": ("VN_TIMES_DAM", 2.4),
        "kt_chuc_danh": ("VN_ARIAL", 2.3),
        "kt_ho_ten": ("VN_TIMES", 2.3),
        "kt_o_nho": ("VN_ARIAL", 2.3),          # Tỷ lệ / Thời gian / BVS
    }
    # "Nét hiện" = nét liền; "nét ẩn" = nét đứt DZ_NET_AN (gạch 4,3 – hở 3,0 mm in ra giấy)
    NET_DAY = {
        "Hiện có": ("DZ_DAY_HIEN_CO", "CONTINUOUS", 0.35, 7),
        "Sửa chữa": ("DZ_DAY_SUA_CHUA", "DZ_NET_AN", 0.50, 7),
        # Bản mẫu không có đường dây xây mới; dùng nét liền đậm 0,50 [cần xác minh]
        "Xây mới": ("DZ_DAY_XAY_MOI", "CONTINUOUS", 0.50, 1),
    }
    NET_DUT = [("DZ_NET_AN", [7.3, 4.3, -3.0], "Nét ẩn (đường dây sửa chữa) __ __ __")]

    # ---- khung tên (mm), đo trên trang mặt bằng của bản mẫu ----
    COT = [25.0, 29.0, 18.0, 23.0, 27.0, 20.0]   # chức danh | họ tên | chữ ký | tỷ lệ | thời gian | BVS
    CAO_DAU = 13.5
    CAO_HANG = 6.3
    CHUC_DANH = ["Phó giám đốc", "Trưởng phòng", "Kiểm soát", "Thiết kế", "Khảo sát"]
    RONG_KT = sum(COT)                             # 142
    CAO_KT = CAO_DAU + CAO_HANG * len(CHUC_DANH)   # 45
    RONG_GC = sum(COT[2:])                         # 88 – ô ghi chú thẳng cột chữ ký
    CAO_GC = 33.0

    # ================= ký hiệu & tuyến =================
    def tao_block_ky_hieu(self, doc) -> None:
        r = self.KICH_THUOC_COT / 2
        lw_moi = int(self.NET_COT_MOI * 100)

        def tron_dac(b, c=(0, 0)):
            b.add_circle(c, r)
            h = b.add_hatch(color=256)
            h.paths.add_edge_path().add_arc(c, r, 0, 360)

        def vuong_dac(b):
            pts = [(-r, -r), (r, -r), (r, r), (-r, r)]
            b.add_lwpolyline(pts, close=True)
            h = b.add_hatch(color=256)
            h.paths.add_polyline_path(pts, is_closed=True)

        tron_dac(doc.blocks.new("DZ_COT_HIEN_CO_TRON"))
        vuong_dac(doc.blocks.new("DZ_COT_HIEN_CO_VUONG"))
        doc.blocks.new("DZ_COT_XAY_MOI").add_circle((0, 0), r, dxfattribs={"lineweight": lw_moi})
        # Thay mới: cột cũ (đặc) + cột mới (○) ngay cạnh  [cần xác minh quy ước]
        for ten, ve_cu in (("DZ_COT_THAY_MOI_TRON", tron_dac), ("DZ_COT_THAY_MOI_VUONG", vuong_dac)):
            b = doc.blocks.new(ten)
            ve_cu(b)
            b.add_circle((0, 2 * r + 0.2), r * 0.8, dxfattribs={"lineweight": lw_moi})

    def ten_block_cot(self, cot) -> str:
        vuong = la_cot_vuong(cot.loai_cot)
        if cot.trang_thai == "Hiện có":
            return "DZ_COT_HIEN_CO_VUONG" if vuong else "DZ_COT_HIEN_CO_TRON"
        if cot.trang_thai == "Thay mới":
            return "DZ_COT_THAY_MOI_VUONG" if vuong else "DZ_COT_THAY_MOI_TRON"
        return "DZ_COT_XAY_MOI"

    def kieu_cot(self, cot):
        cu = cot.trang_thai in ("Hiện có", "Thay mới")
        return (cu and la_cot_vuong(cot.loai_cot), cu, cot.trang_thai == "Thay mới")

    def _hop_chu(self, text: str, loai: str) -> tuple[float, float]:
        """(rộng, cao) mm của nhãn; tên có '/' được viết dạng phân số 2 tầng."""
        style, h = self.CHU[loai]
        dam = style.endswith("DAM")
        if "/" in text:
            tren, duoi = text.rsplit("/", 1)
            return max(rong_chu(tren, h, dam), rong_chu(duoi, h, dam)), 2 * h + 1.2
        return rong_chu(text, h, dam), h

    def ve_nhan_cot(self, msp, cot, p, n, k: float, vat_can: list) -> None:
        loai, layer = "so_hieu_cot", "DZ_SO_HIEU_COT"
        r = self.KICH_THUOC_COT / 2
        w, h = self._hop_chu(cot.ten, loai)
        cach = self.CACH_CHU_COT + (2 * r + 0.2 if cot.trang_thai == "Thay mới" else 0)
        tam = vi_tri_hop(p, n, cach, w, h, k)
        vat_can.append((tam[0] - w / 2 * k, tam[1] - h / 2 * k, tam[0] + w / 2 * k, tam[1] + h / 2 * k))
        if "/" in cot.ten:
            tren, duoi = cot.ten.rsplit("/", 1)
            g = 0.6 * k                       # khe giữa chữ và gạch phân số
            nho_ra = 0.4 * k                  # gạch dài hơn chữ mỗi bên
            self.chu(msp, tren, (tam[0], tam[1] + g), loai, k, layer, CL.BOTTOM_CENTER)
            msp.add_line((tam[0] - w / 2 * k - nho_ra, tam[1]), (tam[0] + w / 2 * k + nho_ra, tam[1]),
                         dxfattribs={"layer": layer, "lineweight": 25})
            self.chu(msp, duoi, (tam[0], tam[1] - g), loai, k, layer, CL.TOP_CENTER)
        else:
            self.chu(msp, cot.ten, tam, loai, k, layer)

    def ve_khoang_cot(self, msp, L, a, b, n_trai, k: float, vat_can: list) -> None:
        # chữ nằm ngang, phía phải tuyến (ngược phía số hiệu cột)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        s = f"{L:.0f}"
        w, h = self._hop_chu(s, "khoang_cot")
        pos = vi_tri_hop(mid, (-n_trai[0], -n_trai[1]), self.CACH_CHU_KC, w, h, k)
        self.chu(msp, s, pos, "khoang_cot", k, "DZ_KHOANG_COT")

    # ================= khung tên & ghi chú =================
    def _chu_giai(self, du_an) -> list[tuple]:
        day = {c.trang_thai_day for t in du_an.tuyen for c in t.cot[1:]}
        cot = {c.trang_thai for t in du_an.tuyen for c in t.cot}
        u = du_an.thong_tin.cap_dien_ap.replace(" ", "").upper() or "[cấp điện áp]"
        dong = [("day", "Hiện có", f"- Đường dây {u} hiện có"),
                ("day", "Sửa chữa", f"- Đường dây {u} sửa chữa")]
        if "Xây mới" in day:
            dong.append(("day", "Xây mới", f"- Đường dây {u} xây dựng mới"))
        dong.append(("cot", None, None))
        if "Thay mới" in cot:
            dong.append(("cot_thay", None, None))
        return dong

    def _cao_ghi_chu(self, chu_giai) -> float:
        return max(self.CAO_GC, 14.5 + 4.2 * len(chu_giai))

    def cac_vung_tuyen(self, du_an):
        x0, y0, x1, y1 = self.vung_ve()
        cao_gc = self._cao_ghi_chu(self._chu_giai(du_an))
        return [
            (x0 + 5, y0 + self.CAO_KT + cao_gc + 5, x1 - 5, y1 - 5),     # trên dải khung tên
            (x0 + 5, y0 + 5, x1 - self.RONG_KT - 5, y1 - 5),             # bên trái khung tên
        ]

    def _block_khung_ten(self, doc) -> str:
        ten = "KHUNG_TEN_A3"
        if ten in doc.blocks:
            return ten
        b = doc.blocks.new(ten)
        W, H = self.RONG_KT, self.CAO_KT
        x0 = -W
        xs = [x0]
        for w in self.COT:
            xs.append(xs[-1] + w)
        y_dau = H - self.CAO_DAU
        ys = [y_dau - i * self.CAO_HANG for i in range(len(self.CHUC_DANH) + 1)]

        def ln(p, q):
            b.add_line(p, q, dxfattribs={"lineweight": self.LW_MANH, "layer": "0"})

        b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                         dxfattribs={"lineweight": self.LW_KHUNG, "layer": "0"})
        x_phai = xs[3]
        ln((x0, y_dau), (0, y_dau))
        ln((x_phai, 0), (x_phai, H))
        for y in ys[1:-1]:
            ln((x0, y), (x_phai, y))
        for x in xs[1:3]:
            ln((x, 0), (x, y_dau))
        y_tbv = ys[3]                                # tên bản vẽ chiếm 3 hàng trên
        ln((x_phai, y_tbv), (0, y_tbv))
        ln((x_phai, ys[4]), (0, ys[4]))
        for x in xs[4:6]:
            ln((x, 0), (x, y_tbv))

        xm_trai = (x0 + x_phai) / 2
        self.attdef(b, "DON_VI_CAP_TREN", (xm_trai, y_dau + self.CAO_DAU * 0.68), "kt_don_vi_1",
                    CL.MIDDLE_CENTER, nhac="Đơn vị cấp trên")
        self.attdef(b, "DON_VI", (xm_trai, y_dau + self.CAO_DAU * 0.3), "kt_don_vi_2",
                    CL.MIDDLE_CENTER, nhac="Đơn vị lập bản vẽ", he_so_rong=0.9)
        xm_phai = x_phai / 2
        for j in range(3):
            self.attdef(b, f"CONG_TRINH_{j + 1}", (xm_phai, y_dau + self.CAO_DAU * (0.77 - j * 0.27)),
                        "kt_cong_trinh", CL.MIDDLE_CENTER, nhac=f"Công trình (dòng {j + 1})")
        for i, cd in enumerate(self.CHUC_DANH, start=1):
            yc = (ys[i - 1] + ys[i]) / 2
            self.attdef(b, f"CHUC_DANH_{i}", (xs[0] + 1.5, yc), "kt_chuc_danh", mac_dinh=cd,
                        nhac=f"Chức danh {i}")
            self.attdef(b, f"HO_TEN_{i}", (xs[1] + 1.5, yc), "kt_ho_ten", nhac=f"Họ tên {i}")
        for j in range(3):
            yy = ys[0] - (j + 0.5) * (ys[0] - y_tbv) / 3
            self.attdef(b, f"TEN_BAN_VE_{j + 1}", (xm_phai, yy), "kt_ten_ban_ve", CL.MIDDLE_CENTER,
                        nhac=f"Tên bản vẽ (dòng {j + 1})")
        for i, (nhan, tag) in enumerate((("Tỷ lệ", "TY_LE"), ("Thời gian", "THOI_GIAN"), ("BVS", "BVS"))):
            xm = (xs[3 + i] + xs[4 + i]) / 2
            self.chu(b, nhan, (xm, (ys[3] + ys[4]) / 2), "kt_o_nho")
            self.attdef(b, tag, (xm, (ys[4] + ys[5]) / 2), "kt_o_nho", CL.MIDDLE_CENTER, nhac=nhan)
        return ten

    def _block_ghi_chu(self, doc, chu_giai) -> str:
        ten = "KHUNG_GHI_CHU_A3"
        if ten in doc.blocks:
            return ten
        b = doc.blocks.new(ten)
        W, H = self.RONG_GC, self._cao_ghi_chu(chu_giai)
        x0 = -W
        b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                         dxfattribs={"lineweight": self.LW_MANH, "layer": "0"})
        self.chu(b, "GHI CHÚ:", (x0 + 2, H - 2.8), "ghi_chu_tieu_de", align=CL.MIDDLE_LEFT)
        rong = rong_chu("GHI CHÚ:", self.CHU["ghi_chu_tieu_de"][1], dam=True)
        b.add_line((x0 + 2, H - 4.1), (x0 + 2 + rong, H - 4.1),
                   dxfattribs={"layer": "0", "lineweight": self.LW_MANH})
        for i in range(2):
            self.attdef(b, f"GHI_CHU_{i + 1}", (x0 + 2, H - 6.8 - i * 3.0), "ghi_chu",
                        nhac=f"Ghi chú dòng {i + 1}")
        d = self.KICH_THUOC_COT
        for i, (loai, tt, nhan) in enumerate(chu_giai):
            y = H - 14.5 - i * 4.2
            if loai == "day":
                self.chu(b, nhan, (x0 + 2, y), "ghi_chu", align=CL.MIDDLE_LEFT)
                _, lt, lw, _ = self.NET_DAY[tt]
                b.add_line((x0 + 50, y), (x0 + 80, y), dxfattribs={
                    "layer": "0", "linetype": lt, "lineweight": int(round(lw * 100))})
            elif loai == "cot":
                self.chu(b, "-Cột điện hiện có", (x0 + 2, y), "ghi_chu", align=CL.MIDDLE_LEFT)
                b.add_blockref("DZ_COT_HIEN_CO_TRON", (x0 + 30, y), dxfattribs={"layer": "0"})
                b.add_blockref("DZ_COT_HIEN_CO_VUONG", (x0 + 30 + 2 * d, y), dxfattribs={"layer": "0"})
                b.add_blockref("DZ_COT_XAY_MOI", (x0 + 50, y), dxfattribs={"layer": "0"})
                self.chu(b, "- Cột điện xây dựng mới", (x0 + 52, y), "ghi_chu", align=CL.MIDDLE_LEFT)
            elif loai == "cot_thay":
                b.add_blockref("DZ_COT_THAY_MOI_TRON", (x0 + 4, y - 0.6), dxfattribs={"layer": "0"})
                self.chu(b, "- Cột điện thay mới (cột cũ thu hồi)", (x0 + 8, y), "ghi_chu",
                         align=CL.MIDDLE_LEFT)
        return ten

    def ten_mat_bang(self, du_an) -> str:
        return f"MẶT BẰNG TUYẾN ĐƯỜNG DÂY {du_an.thong_tin.cap_dien_ap}".strip()

    def gia_tri_khung_ten(self, du_an, ty_le: int, cong_ty: dict, to=None) -> dict[str, str]:
        """Giá trị điền vào thuộc tính. Ô không có số liệu -> để trống.
        Bộ Thái Bình giữ chức danh in sẵn của bản mẫu; chỉ lấy tên đơn vị từ hồ sơ công ty.
        to: tờ của bộ hồ sơ – tên bản vẽ, ký hiệu, tỷ lệ lấy theo tờ."""
        tt = du_an.thong_tin
        gt = {
            "DON_VI_CAP_TREN": tt.don_vi_cap_tren or cong_ty.get("don_vi_cap_tren", ""),
            "DON_VI": tt.don_vi_thiet_ke or cong_ty.get("ten_cong_ty", ""),
            "TY_LE": to.ty_le if to else f"1/{ty_le}",
            "THOI_GIAN": tt.thoi_gian,
            "BVS": to.ky_hieu if to else tt.so_ban_ve,
        }
        ct = f"CT: {tt.ten_cong_trinh}" if tt.ten_cong_trinh else ""
        for i, s in enumerate(chia_dong(ct, 3, 48), start=1):
            gt[f"CONG_TRINH_{i}"] = s
        ten_bv = to.ten if to else (tt.ten_ban_ve or self.ten_mat_bang(du_an))
        for i, s in enumerate(chia_dong(ten_bv, 3, 26, can_giua=True), start=1):
            gt[f"TEN_BAN_VE_{i}"] = s
        return {k: ("" if v is None else str(v)) for k, v in gt.items()}

    def ve_khung(self, doc, lay, du_an, ty_le: int, cong_ty: dict, to=None) -> None:
        blk_kt = self._block_khung_ten(doc)
        _, y0, x1, _ = self.vung_ve()
        ref = lay.add_blockref(blk_kt, (x1, y0), dxfattribs={"layer": "KHUNG_TEN"})
        ref.add_auto_attribs(self.gia_tri_khung_ten(du_an, ty_le, cong_ty, to))
        trai, phai = sum(self.COT[:3]) - 3, sum(self.COT[3:]) - 3
        self.ep_vua_o(ref, {"DON_VI_CAP_TREN": trai, "DON_VI": trai, "CONG_TRINH": phai,
                            "TEN_BAN_VE": phai, "CHUC_DANH": self.COT[0] - 2, "HO_TEN": self.COT[1] - 2,
                            "THOI_GIAN": self.COT[4] - 1.5, "BVS": self.COT[5] - 1.5})
        if to is None or to.chu_giai:              # ô ghi chú ký hiệu chỉ có ở tờ mặt bằng
            blk_gc = self._block_ghi_chu(doc, self._chu_giai(du_an))
            ref = lay.add_blockref(blk_gc, (x1, y0 + self.CAO_KT), dxfattribs={"layer": "KHUNG_TEN"})
            ref.add_auto_attribs({"GHI_CHU_1": "", "GHI_CHU_2": ""})
