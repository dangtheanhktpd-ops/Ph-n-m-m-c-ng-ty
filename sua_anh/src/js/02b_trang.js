'use strict';
/* =====================================================================
 * Thao tác trên trang: xoay, xóa, đổi thứ tự, chèn trang từ file khác,
 * dán một lớp lên nhiều trang, chia dấu giáp lai.
 * ===================================================================== */

function capNhatLoai(doc) { doc.kind = doc.pages.length === 1 && !doc.pages[0].nguon ? 'image' : 'pdf'; }

/* Đọc chuỗi kiểu "1-3, 5, 8-" thành danh sách trang (theo thứ tự tăng, không trùng). Sai cú pháp thì trả về null */
function docKhoang(chuoi, n) {
  var chon = {}, ds = [], i, ok = true;
  String(chuoi || '').split(/[,;]/).forEach(function (ph) {
    ph = ph.trim(); if (!ph) return;
    var m = /^(\d+)?\s*(-|–|đến)?\s*(\d+)?$/i.exec(ph);
    if (!m || (!m[1] && !m[3])) { ok = false; return; }
    var a = m[1] ? +m[1] : 1, b = m[2] ? (m[3] ? +m[3] : n) : a;
    if (a > b) { var t = a; a = b; b = t; }
    if (a < 1 || b > n) { ok = false; return; }
    for (i = a; i <= b; i++) chon[i] = 1;
  });
  if (!ok) return null;
  for (i = 1; i <= n; i++) if (chon[i]) ds.push(S.doc.pages[i - 1]);
  return ds.length ? ds : null;
}
A.docKhoang = docKhoang;

/* Ghi vào lịch sử một bước đổi danh sách trang (thêm, xóa, đổi thứ tự) */
function ghiDsTrang(label, truoc, trangTruoc) {
  var doc = S.doc, sau = doc.pages.slice(), trangSau = curPage();
  async function dat(ds, trang) {
    doc.pages = ds.slice(); capNhatLoai(doc);
    var i = doc.pages.indexOf(trang);
    await datTrangHienTai(i < 0 ? 0 : i);
    A.dungDaiTrang(); A.vuaManHinh();
  }
  pushEntry({ label: label, trang: null, undo: function () { return dat(truoc, trangTruoc); }, redo: function () { return dat(sau, trangSau); } });
}
async function sauDoiDsTrang(label, truoc, trangTruoc, iMoi) {
  capNhatLoai(S.doc);
  await datTrangHienTai(iMoi);
  ghiDsTrang(label, truoc, trangTruoc);
  A.dungDaiTrang(); A.vuaManHinh(); A.capNhat();
}

A.xoaTrang = async function (ds) {
  var doc = S.doc; if (!doc) return;
  ds = ds || [curPage()];
  if (ds.length >= doc.pages.length) return A.toast('Phải còn lại ít nhất một trang.', true);
  var truoc = doc.pages.slice(), trangTruoc = curPage(), i0 = S.pageIndex;
  doc.pages = doc.pages.filter(function (p) { return ds.indexOf(p) < 0; });
  var i = doc.pages.indexOf(trangTruoc);
  await sauDoiDsTrang(ds.length > 1 ? 'Xóa ' + ds.length + ' trang' : 'Xóa trang', truoc, trangTruoc, i < 0 ? Math.min(i0, doc.pages.length - 1) : i);
};
/* Đưa trang đang xem lên trước (huong = -1) hoặc ra sau (huong = 1) */
A.chuyenTrang = async function (huong) {
  var doc = S.doc; if (!doc) return;
  var i = S.pageIndex, j = i + huong;
  if (j < 0 || j >= doc.pages.length) return;
  var truoc = doc.pages.slice(), p = curPage();
  doc.pages.splice(i, 1); doc.pages.splice(j, 0, p);
  await sauDoiDsTrang('Đổi thứ tự trang', truoc, p, j);
};
/* Chèn các file (PDF, ảnh) thành trang mới ngay sau trang đang xem */
A.chenTrang = async function (files) {
  var doc = S.doc; if (!doc) return;
  var moi = [], kySo = false, p0 = curPage(), k, f;
  for (k = 0; k < files.length; k++) {
    f = files[k];
    try {
      var dau = new Uint8Array(await f.slice(0, 262144).arrayBuffer());
      if (laPdf(dau.subarray(0, 1024), f.name, f.type)) {
        var kq = await moNguonPdf(new Uint8Array(await f.arrayBuffer()), f.name);
        doc.sources.push(kq.nguon); moi = moi.concat(kq.pages); kySo = kySo || kq.nguon.kySo;
      } else {
        var c = await A.decodeImage(f), tl = tyLeAnh(docDpi(dau) * (c._k || 1), c.width, c.height);
        // ảnh không rõ cỡ in: cho trang rộng bằng trang đang xem
        if (!tl.scale && p0.scale) tl = { scale: c.width / (((c.width > c.height) === (p0.w > p0.h) ? p0.w : p0.h) / p0.scale) };
        moi.push(trangAnh(c, tl));
      }
    } catch (e) { A.loi(new Error('"' + f.name + '": ' + ((e && e.message) || e))); }
  }
  if (!moi.length) return;
  var truoc = doc.pages.slice(), i = S.pageIndex;
  Array.prototype.splice.apply(doc.pages, [i + 1, 0].concat(moi));
  await sauDoiDsTrang('Chèn ' + moi.length + ' trang', truoc, p0, i + 1);
  A.toast('Đã chèn ' + moi.length + ' trang vào sau trang ' + (i + 1) + '.');
  if (kySo) A.thongBaoHop('File có chữ ký số', CANH_BAO_KY_SO);
};
A.themTrangTrang = async function () {
  var doc = S.doc, p0 = curPage(); if (!doc) return;
  var c = mkCanvas(p0.w, p0.h), x = c.getContext('2d');
  x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
  var truoc = doc.pages.slice(), i = S.pageIndex;
  doc.pages.splice(i + 1, 0, trangAnh(c, { scale: p0.scale }, 'Trang trắng'));
  await sauDoiDsTrang('Thêm trang trắng', truoc, p0, i + 1);
};

/* Điểm (x,y) của trang rộng W cao H sau khi xoay trang do_ độ theo chiều kim đồng hồ */
function xoayDiem(L, do_, W, Hh) {
  var x = L.cx, y = L.cy;
  if (do_ === 90) { L.cx = Hh - y; L.cy = x; L.rot += Math.PI / 2; }
  else if (do_ === 270) { L.cx = y; L.cy = W - x; L.rot -= Math.PI / 2; }
  else if (do_ === 180) { L.cx = W - x; L.cy = Hh - y; L.rot += Math.PI; }
}
/* Xoay trang (90, 180, 270 độ theo chiều kim đồng hồ). Trang PDF còn nguyên thì chỉ đổi góc xoay của trang,
 * nội dung gốc không bị đụng tới; trang đã sửa điểm ảnh hoặc trang ảnh thì xoay ảnh. */
A.xoayTrang = async function (do_, ds) {
  var doc = S.doc; if (!doc) return;
  ds = ds || [curPage()];
  var buoc = [], k, p;
  for (k = 0; k < ds.length; k++) {
    p = ds[k];
    var truoc = snapPage(p), W = p.w, Hh = p.h;
    if (p.nguon && !p.baseModified) {
      p.layers.forEach(function (L) { if (!L.isBase) xoayDiem(L, do_, W, Hh); });
      p.rot = (p.rot + do_) % 360;
      var pg = await p.nguon.js.getPage(p.src + 1), vp = datKhung(p, pg), nen = p.layers[0];
      if (p.loaded && nen && nen.isBase) {
        var c = mkCanvas(p.w, p.h), ctx = c.getContext('2d');
        ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height);
        await pg.render({ canvasContext: ctx, viewport: vp }).promise;
        nen.canvas = c; nen.cx = p.w / 2; nen.cy = p.h / 2; nen.sx = nen.sy = 1; nen.rot = 0;
      }
    } else {
      p.layers.forEach(function (L) { xoayDiem(L, do_, W, Hh); });
      if (do_ !== 180) { p.w = Hh; p.h = W; }
      var goc = p.layers[0];
      if (goc && (goc.isBase || goc.locked)) bakeToPage(goc, p);
      p.baseModified = true;
    }
    buoc.push({ p: p, truoc: truoc, sau: snapPage(p) });
  }
  pushEntry({
    label: 'Xoay ' + (ds.length > 1 ? ds.length + ' trang' : 'trang'), trang: ds.length === 1 ? ds[0] : null,
    undo: function () { buoc.forEach(function (b) { restorePage(b.p, b.truoc); }); A.dungDaiTrang(); A.vuaManHinh(); },
    redo: function () { buoc.forEach(function (b) { restorePage(b.p, b.sau); }); A.dungDaiTrang(); A.vuaManHinh(); },
  });
  S.sel = null; S.crop = null;
  A.dungDaiTrang(); A.capNhat(); A.vuaManHinh();
};

/* Ghi lịch sử cho việc thêm lớp vào nhiều trang cùng lúc. them = [{p, L}], bo = lớp gốc bị bỏ khỏi trang p0 (nếu có) */
function ghiLopNhieuTrang(label, them, p0, bo) {
  var viTriBo = bo ? p0.layers.indexOf(bo) : -1;
  function lam() {
    them.forEach(function (t) { t.p.layers.push(t.L); });
    if (bo) { var i = p0.layers.indexOf(bo); if (i >= 0) p0.layers.splice(i, 1); }
  }
  function hoan() {
    them.forEach(function (t) { var i = t.p.layers.indexOf(t.L); if (i >= 0) t.p.layers.splice(i, 1); });
    if (bo && p0.layers.indexOf(bo) < 0) p0.layers.splice(Math.min(viTriBo, p0.layers.length), 0, bo);
  }
  function sau() {
    var p = curPage();
    if (!layerById(p, S.activeId)) S.activeId = p.layers.length ? p.layers[p.layers.length - 1].id : null;
    A.dungDaiTrang();
  }
  lam(); sau();
  pushEntry({ label: label, trang: null, undo: function () { hoan(); sau(); }, redo: function () { lam(); sau(); } });
  A.capNhat();
}
/* Dán lớp đang chọn lên các trang khác, cùng vị trí và cùng cỡ thật */
A.danNhieuTrang = function (ds) {
  var L = activeLayer(), p0 = curPage(); if (!L) return 0;
  if (L.isBase) { A.toast('Hãy chọn lớp dấu / chữ ký cần dán, không phải trang gốc.', true); return 0; }
  ds = ds.filter(function (p) { return p !== p0; });
  if (!ds.length) { A.toast('Không có trang nào khác để dán.'); return 0; }
  if (L.canvas.width * L.canvas.height * ds.length > 500e6) { A.toast('Lớp này quá lớn để dán lên ' + ds.length + ' trang. Hãy dùng hình nhỏ hơn hoặc dán ít trang hơn.', true); return 0; }
  if (!L.anhId) L.anhId = 'A' + Date.now().toString(36) + (_dem++);       // cùng một hình: khi xuất PDF chỉ nhúng một lần
  var them = ds.map(function (p) {
    var n = cloneLayer(L);
    n.id = 'L' + (_dem++); n.canvas = cloneCanvas(L.canvas); n.locked = false;
    var f = p.scale && p0.scale ? p.scale / p0.scale : 1;
    n.cx = L.cx / p0.w * p.w; n.cy = L.cy / p0.h * p.h; n.sx = L.sx * f; n.sy = L.sy * f;
    return { p: p, L: n };
  });
  ghiLopNhieuTrang('Dán lớp lên ' + ds.length + ' trang', them, p0, null);
  return ds.length;
};
/* Chia lớp đang chọn (hình con dấu) thành các dải dọc, mỗi trang một dải áp sát mép phải: dấu giáp lai.
 * toiDa: số trang tối đa cho một con dấu; viTri: vị trí theo chiều cao trang (0 = trên cùng, 1 = dưới cùng). */
A.giapLai = function (ds, toiDa, viTri, boGoc) {
  var L = activeLayer(), p0 = curPage(); if (!L) return 0;
  if (L.isBase) { A.toast('Hãy chọn lớp con dấu, không phải trang gốc.', true); return 0; }
  var n = ds.length;
  if (n < 2) { A.toast('Dấu giáp lai cần từ 2 trang trở lên.', true); return 0; }
  // hình con dấu đúng như đang hiển thị (đã co giãn, xoay) ở độ phân giải của trang đang xem
  var m = layerMatrix(L), w = L.canvas.width, hh = L.canvas.height, xs = [], ys = [];
  [[0, 0], [w, 0], [w, hh], [0, hh]].forEach(function (q) { var t = m.transformPoint({ x: q[0], y: q[1] }); xs.push(t.x); ys.push(t.y); });
  var x0 = Math.floor(Math.min.apply(null, xs)), y0 = Math.floor(Math.min.apply(null, ys));
  var bw = Math.ceil(Math.max.apply(null, xs)) - x0, bh = Math.ceil(Math.max.apply(null, ys)) - y0;
  var c0 = mkCanvas(bw, bh), cx = c0.getContext('2d');
  cx.translate(-x0, -y0); cx.transform(m.a, m.b, m.c, m.d, m.e, m.f);
  cx.imageSmoothingQuality = 'high'; cx.drawImage(L.canvas, 0, 0); cx.setTransform(1, 0, 0, 1, 0, 0);
  var bb = alphaBBox(c0, 6); if (!bb) { A.toast('Lớp này đang trống.', true); return 0; }
  c0 = copyRegion(c0, bb); bw = bb.w; bh = bb.h;
  toiDa = clamp(Math.round(toiDa) || 5, 2, 50);
  var soNhom = Math.ceil(n / toiDa), co = Math.floor(n / soNhom), du = n % soNhom, them = [], i = 0, g, k;
  for (g = 0; g < soNhom; g++) {
    var soTrang = co + (g < du ? 1 : 0);
    for (k = 0; k < soTrang; k++, i++) {
      var p = ds[i], a = Math.round(k * bw / soTrang), b = Math.round((k + 1) * bw / soTrang);
      if (b - a < 1) continue;
      var f = p.scale && p0.scale ? p.scale / p0.scale : 1;
      var N = mkLayer(copyRegion(c0, { x: a, y: 0, w: b - a, h: bh }), { name: 'Giáp lai ' + (k + 1) + '/' + soTrang, opacity: L.opacity, blend: L.blend });
      N.sx = N.sy = f; N.cx = p.w - (b - a) * f / 2; N.cy = clamp(p.h * viTri, bh * f / 2, p.h - bh * f / 2);
      them.push({ p: p, L: N });
    }
  }
  ghiLopNhieuTrang('Đóng dấu giáp lai ' + n + ' trang', them, p0, boGoc ? L : null);
  return soNhom;
};
