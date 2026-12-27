'use strict';
/* =====================================================================
 * Vùng chọn: chữ nhật, chọn theo màu (đũa thần), xóa / tô / tách thành lớp.
 * Vùng chọn lưu thành một "mặt nạ" cỡ bằng trang (độ trong suốt = mức chọn).
 * ===================================================================== */

function datVungChon(mask, rect, bbox) {
  var bb = bbox || alphaBBox(mask, 3);
  if (!bb) { S.sel = null; A.capNhat(); return false; }
  var tint = mkCanvas(mask.width, mask.height), t = tint.getContext('2d');
  t.drawImage(mask, 0, 0);
  t.globalCompositeOperation = 'source-in';
  t.fillStyle = 'rgba(61,139,240,.30)'; t.fillRect(0, 0, tint.width, tint.height);
  S.sel = { mask: mask, bbox: bb, tint: tint, rect: rect || null };
  A.capNhat();
  return true;
}
A.chonChuNhat = function (x, y, w, hh) {
  var p = curPage(); if (!p) return;
  var r = clampRect({ x: x, y: y, w: w, h: hh }, p.w, p.h);
  if (r.w < 1 || r.h < 1) return A.boChon();
  var m = mkCanvas(p.w, p.h), c = m.getContext('2d');
  c.fillStyle = '#fff'; c.fillRect(r.x, r.y, r.w, r.h);
  datVungChon(m, r, r);
};
A.boChon = function () { if (S.sel) { S.sel = null; A.capNhat(); } };
A.chonTatCa = function () { var p = curPage(); if (p) A.chonChuNhat(0, 0, p.w, p.h); };
A.daoVungChon = function () {
  var p = curPage(); if (!p) return;
  if (!S.sel) return A.chonTatCa();
  var m = mkCanvas(p.w, p.h), c = m.getContext('2d');
  c.fillStyle = '#fff'; c.fillRect(0, 0, p.w, p.h);
  c.globalCompositeOperation = 'destination-out'; c.drawImage(S.sel.mask, 0, 0);
  datVungChon(m, null);
};

/* Loang màu từ điểm (x0,y0): trả về mảng 0/255 đánh dấu các điểm cùng màu */
function loangMau(img, x0, y0, tol, lienKe) {
  var w = img.width, hh = img.height, d = img.data, out = new Uint8Array(w * hh);
  var i0 = (y0 * w + x0) * 4, r0 = d[i0], g0 = d[i0 + 1], b0 = d[i0 + 2], a0 = d[i0 + 3];
  function khop(p) {
    var i = p * 4, a = d[i + 3];
    if (a0 < 8) return a < 8 + tol;                 // bấm vào chỗ trong suốt: chọn phần trong suốt
    if (Math.abs(a - a0) > tol) return false;
    return Math.abs(d[i] - r0) <= tol && Math.abs(d[i + 1] - g0) <= tol && Math.abs(d[i + 2] - b0) <= tol;
  }
  var p, n = w * hh;
  if (!lienKe) { for (p = 0; p < n; p++) if (khop(p)) out[p] = 255; return out; }
  var ngan = [x0, y0], x, y, xl, xr, i, k, ny, trongDoan, q;
  while (ngan.length) {
    y = ngan.pop(); x = ngan.pop();
    p = y * w + x;
    if (out[p] || !khop(p)) continue;
    xl = x; while (xl > 0 && !out[p - (x - xl) - 1] && khop(p - (x - xl) - 1)) xl--;
    xr = x; while (xr < w - 1 && !out[p + (xr - x) + 1] && khop(p + (xr - x) + 1)) xr++;
    for (i = xl; i <= xr; i++) out[y * w + i] = 255;
    for (k = 0; k < 2; k++) {
      ny = k ? y + 1 : y - 1;
      if (ny < 0 || ny >= hh) continue;
      trongDoan = false;
      for (i = xl; i <= xr; i++) {
        q = ny * w + i;
        if (!out[q] && khop(q)) { if (!trongDoan) { ngan.push(i, ny); trongDoan = true; } }
        else trongDoan = false;
      }
    }
  }
  return out;
}
A.loangMau = loangMau;

/* Đũa thần: bấm tại (px,py) trên trang, chọn vùng cùng màu của lớp đang chọn */
A.duaThan = function (px, py, them) {
  var p = curPage(), L = activeLayer(); if (!p || !L) return;
  var q = toLocal(L, px, py), x0 = Math.floor(q.x), y0 = Math.floor(q.y), c = L.canvas;
  if (x0 < 0 || y0 < 0 || x0 >= c.width || y0 >= c.height) { if (!them) A.boChon(); return; }
  var img = c.getContext('2d').getImageData(0, 0, c.width, c.height);
  var out = loangMau(img, x0, y0, S.wand.tol, S.wand.contiguous), d = img.data, i, n = out.length;
  for (i = 0; i < n; i++) { d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = 255; d[i * 4 + 3] = out[i]; }
  var mk = mkCanvas(c.width, c.height); mk.getContext('2d').putImageData(img, 0, 0);

  // đưa mặt nạ của lớp về tọa độ trang
  var m = layerMatrix(L), kq = mkCanvas(p.w, p.h), k = kq.getContext('2d');
  k.setTransform(m.a, m.b, m.c, m.d, m.e, m.f);
  k.imageSmoothingEnabled = !isIdentity(L);
  k.drawImage(mk, 0, 0);
  k.setTransform(1, 0, 0, 1, 0, 0);
  var e = S.wand.expand | 0, f = S.wand.feather | 0, t, tc, j;
  if (e > 0) {                                     // nới rộng: vẽ lệch ra các phía
    t = mkCanvas(p.w, p.h); tc = t.getContext('2d'); tc.drawImage(kq, 0, 0);
    for (j = 0; j < 12; j++) tc.drawImage(kq, Math.round(Math.cos(j * Math.PI / 6) * e), Math.round(Math.sin(j * Math.PI / 6) * e));
    kq = t;
  }
  if (f > 0) {                                     // làm mềm mép
    t = mkCanvas(p.w, p.h); tc = t.getContext('2d'); tc.filter = 'blur(' + f + 'px)'; tc.drawImage(kq, 0, 0);
    kq = t;
  }
  if (them && S.sel) kq.getContext('2d').drawImage(S.sel.mask, 0, 0);
  if (!datVungChon(kq, null)) A.toast('Không chọn được vùng nào.');
};

/* Khung của vùng chọn tính theo điểm ảnh của lớp L */
function khungChonTrenLop(L) {
  var b = S.sel.bbox, inv = layerMatrix(L).inverse(), xs = [], ys = [];
  [[b.x, b.y], [b.x + b.w, b.y], [b.x + b.w, b.y + b.h], [b.x, b.y + b.h]].forEach(function (q) {
    var t = inv.transformPoint({ x: q[0], y: q[1] }); xs.push(t.x); ys.push(t.y);
  });
  var x0 = Math.min.apply(null, xs) - 2, y0 = Math.min.apply(null, ys) - 2;
  return clampRect({ x: x0, y: y0, w: Math.max.apply(null, xs) + 2 - x0, h: Math.max.apply(null, ys) + 2 - y0 }, L.canvas.width, L.canvas.height);
}
/* Mặt nạ vùng chọn cắt theo khung r của lớp L (tọa độ lớp) */
function matNaTrenLop(L, r) {
  var c = mkCanvas(r.w, r.h), x = c.getContext('2d'), inv = layerMatrix(L).inverse();
  x.translate(-r.x, -r.y);
  x.transform(inv.a, inv.b, inv.c, inv.d, inv.e, inv.f);
  x.imageSmoothingEnabled = !isIdentity(L);
  x.drawImage(S.sel.mask, 0, 0);
  x.setTransform(1, 0, 0, 1, 0, 0);
  return c;
}
/* Trong khung r của lớp: giữ ảnh cũ ở ngoài vùng chọn, ảnh mới ở trong vùng chọn */
function tronTheoVungChon(L, truoc, r) {
  var c = L.canvas, mk = matNaTrenLop(L, r);
  var sau = copyRegion(c, r), sc = sau.getContext('2d');
  sc.globalCompositeOperation = 'destination-in'; sc.drawImage(mk, 0, 0);
  var cu = copyRegion(truoc, r), cc = cu.getContext('2d');
  cc.globalCompositeOperation = 'destination-out'; cc.drawImage(mk, 0, 0);
  var ctx = ctxSach(c);
  ctx.clearRect(r.x, r.y, r.w, r.h);
  ctx.drawImage(cu, r.x, r.y);
  ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(sau, r.x, r.y);
  ctx.restore();
}

function xoaTrongVungChon(L) {
  var r = khungChonTrenLop(L), inv = layerMatrix(L).inverse();
  pixelEdit(L, 'Xóa trong vùng chọn', function (ctx) {
    ctx.globalCompositeOperation = 'destination-out';
    ctx.setTransform(inv.a, inv.b, inv.c, inv.d, inv.e, inv.f);
    ctx.imageSmoothingEnabled = !isIdentity(L);
    ctx.drawImage(S.sel.mask, 0, 0);
  }, r);
}
A.xoaVungChon = function () {
  var L = activeLayer(); if (!L) return;
  if (!S.sel) return A.toast('Chưa có vùng chọn. Dùng công cụ chọn vùng hoặc chọn theo màu trước.');
  group('Xóa trong vùng chọn', function () { rasterizeIfText(L); xoaTrongVungChon(L); });
  A.capNhat();
};
A.toVungChon = function (mau) {
  var L = activeLayer(); if (!L) return;
  group('Tô màu', function () {
    rasterizeIfText(L);
    if (!S.sel) {
      pixelEdit(L, 'Tô màu', function (ctx) { ctx.fillStyle = mau; ctx.fillRect(0, 0, L.canvas.width, L.canvas.height); });
      return;
    }
    var r = khungChonTrenLop(L);
    if (r.w < 1 || r.h < 1) return;
    var mk = matNaTrenLop(L, r), mc = mk.getContext('2d');
    mc.setTransform(1, 0, 0, 1, 0, 0);
    mc.globalCompositeOperation = 'source-in'; mc.fillStyle = mau; mc.fillRect(0, 0, r.w, r.h);
    pixelEdit(L, 'Tô màu', function (ctx) { ctx.drawImage(mk, r.x, r.y); }, r);
  });
  A.capNhat();
};
/* Lấy phần ảnh trong vùng chọn của lớp L ra một canvas cỡ bằng khung bao vùng chọn (tọa độ trang) */
function layVungChon(L) {
  var b = S.sel.bbox, c = mkCanvas(b.w, b.h), x = c.getContext('2d'), m = layerMatrix(L);
  x.translate(-b.x, -b.y);
  x.save(); x.transform(m.a, m.b, m.c, m.d, m.e, m.f);
  x.imageSmoothingEnabled = !isIdentity(L); x.imageSmoothingQuality = 'high';
  x.drawImage(L.canvas, 0, 0); x.restore();
  x.globalCompositeOperation = 'destination-in'; x.drawImage(S.sel.mask, 0, 0);
  x.globalCompositeOperation = 'source-over'; x.setTransform(1, 0, 0, 1, 0, 0);
  return c;
}
A.layVungChon = layVungChon;
A.tachVungChon = function (cat) {
  var p = curPage(), L = activeLayer(); if (!L) return null;
  if (!S.sel) { A.toast('Chưa có vùng chọn.'); return null; }
  var c = layVungChon(L), b = S.sel.bbox, N = null;
  if (!alphaBBox(c)) { A.toast('Trong vùng chọn, lớp này không có gì.'); return null; }
  group(cat ? 'Cắt vùng chọn thành lớp mới' : 'Sao chép vùng chọn thành lớp mới', function () {
    if (cat) { rasterizeIfText(L); xoaTrongVungChon(L); }
    record('Lớp mới', function () {
      N = mkLayer(c, { name: 'Lớp tách ' + p.layers.length });
      N.cx = b.x + b.w / 2; N.cy = b.y + b.h / 2;
      p.layers.splice(p.layers.indexOf(L) + 1, 0, N);
      S.activeId = N.id;
    });
  });
  S.sel = null;
  A.chonCongCu('move');
  A.capNhat();
  return N;
};
A.catTheoVungChon = function () {
  if (!S.sel) return A.toast('Chưa có vùng chọn.');
  A.cropPage(S.sel.bbox);
};
