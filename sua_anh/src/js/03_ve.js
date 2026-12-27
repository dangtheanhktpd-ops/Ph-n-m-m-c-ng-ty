'use strict';
/* =====================================================================
 * Hiển thị: khung vẽ chính (ảnh), khung phụ (vùng chọn, tay nắm, con trỏ),
 * phóng to / thu nhỏ / kéo.
 * ===================================================================== */
var cvChinh, cvPhu, _canVe = true, _canVePhu = true, _oCaro = null;

function kichThuocKhung() { var r = cvPhu.getBoundingClientRect(); return { w: r.width, h: r.height }; }
function p2s(x, y) { return { x: x * S.zoom + S.panX, y: y * S.zoom + S.panY }; }
function s2p(x, y) { return { x: (x - S.panX) / S.zoom, y: (y - S.panY) / S.zoom }; }

A.render = function () { _canVe = true; _canVePhu = true; };
A.renderPhu = function () { _canVePhu = true; };

/* Tâm phần trang đang nhìn thấy (tọa độ trang) */
A.tamNhin = function () {
  var k = kichThuocKhung(), p = curPage();
  var g = s2p(k.w / 2, k.h / 2);
  if (p) { g.x = clamp(g.x, 0, p.w); g.y = clamp(g.y, 0, p.h); }
  return g;
};
A.vuaManHinh = function () {
  var p = curPage(); if (!p) return;
  var k = kichThuocKhung();
  if (k.w < 10 || k.h < 10) return;
  S.zoom = clamp(Math.min((k.w - 48) / p.w, (k.h - 48) / p.h), 0.02, 8);
  S.panX = (k.w - p.w * S.zoom) / 2; S.panY = (k.h - p.h * S.zoom) / 2;
  A.capNhatTiLe(); A.render();
};
A.zoomTai = function (heSo, sx, sy) {
  if (!curPage()) return;
  var k = kichThuocKhung();
  if (sx == null) { sx = k.w / 2; sy = k.h / 2; }
  var z = clamp(S.zoom * heSo, 0.02, 32), g = s2p(sx, sy);
  S.zoom = z; S.panX = sx - g.x * z; S.panY = sy - g.y * z;
  A.capNhatTiLe(); A.render();
};
A.zoom100 = function () { A.zoomTai(1 / S.zoom); };
/* Đưa khung b (tọa độ trang) vào giữa phần nhìn thấy; chuaPhai = bề rộng bị hộp thoại bên phải che */
A.zoomVung = function (b, chuaPhai) {
  var k = kichThuocKhung(), w = Math.max(240, k.w - (chuaPhai || 0));
  S.zoom = clamp(Math.min((w - 80) / b.w, (k.h - 80) / b.h), 0.02, 8);
  S.panX = (w - b.w * S.zoom) / 2 - b.x * S.zoom; S.panY = (k.h - b.h * S.zoom) / 2 - b.y * S.zoom;
  A.capNhatTiLe(); A.render();
};
A.capNhatTiLe = function () { $('#nut-ti-le').textContent = Math.round(S.zoom * 100) + '%'; };

function datCo(cv) {
  var r = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  var w = Math.max(1, Math.round(r.width * dpr)), hh = Math.max(1, Math.round(r.height * dpr));
  if (cv.width !== w || cv.height !== hh) { cv.width = w; cv.height = hh; return true; }
  return false;
}
function oCaro(ctx) {
  if (_oCaro) return _oCaro;
  var c = mkCanvas(16, 16), x = c.getContext('2d');
  x.fillStyle = '#fff'; x.fillRect(0, 0, 16, 16);
  x.fillStyle = '#d0d0d0'; x.fillRect(0, 0, 8, 8); x.fillRect(8, 8, 8, 8);
  return (_oCaro = ctx.createPattern(c, 'repeat'));
}

function veChinh() {
  var ctx = cvChinh.getContext('2d'), dpr = window.devicePixelRatio || 1, p = curPage();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, cvChinh.width, cvChinh.height);
  if (!p) return;
  var z = S.zoom * dpr, ox = Math.round(S.panX * dpr), oy = Math.round(S.panY * dpr);
  // bóng + nền ca-rô (chỗ trong suốt)
  ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fillRect(ox + 3, oy + 3, p.w * z, p.h * z);
  ctx.save();
  ctx.beginPath(); ctx.rect(ox, oy, p.w * z, p.h * z); ctx.clip();
  ctx.fillStyle = oCaro(ctx); ctx.fillRect(ox, oy, p.w * z, p.h * z);
  ctx.setTransform(z, 0, 0, z, ox, oy);
  var min = S.zoom < 3;
  for (var i = 0; i < p.layers.length; i++) {
    if (A.xemRieng && p.layers[i].id !== A.xemRieng) continue;      // đang xem thử phần tách ra
    drawLayer(ctx, p.layers[i], min);
  }
  ctx.restore();
}

/* Bốn góc của lớp trên màn hình: [trên-trái, trên-phải, dưới-phải, dưới-trái] */
function gocLop(L) {
  var m = layerMatrix(L), w = L.canvas.width, hh = L.canvas.height;
  return [[0, 0], [w, 0], [w, hh], [0, hh]].map(function (q) {
    var t = m.transformPoint({ x: q[0], y: q[1] }); return p2s(t.x, t.y);
  });
}
/* Các tay nắm của lớp đang chọn (màn hình) */
function tayNam(L) {
  var g = gocLop(L), ds = [];
  function giua(a, b) { return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }
  ds.push({ kind: 'scale', hx: -1, hy: -1, p: g[0] }, { kind: 'scale', hx: 1, hy: -1, p: g[1] },
    { kind: 'scale', hx: 1, hy: 1, p: g[2] }, { kind: 'scale', hx: -1, hy: 1, p: g[3] },
    { kind: 'scale', hx: 0, hy: -1, p: giua(g[0], g[1]) }, { kind: 'scale', hx: 1, hy: 0, p: giua(g[1], g[2]) },
    { kind: 'scale', hx: 0, hy: 1, p: giua(g[2], g[3]) }, { kind: 'scale', hx: -1, hy: 0, p: giua(g[3], g[0]) });
  var tam = giua(g[0], g[2]), tren = giua(g[0], g[1]);
  var dx = tren.x - tam.x, dy = tren.y - tam.y, d = Math.hypot(dx, dy) || 1;
  ds.push({ kind: 'rotate', p: { x: tren.x + dx / d * 26, y: tren.y + dy / d * 26 }, goc: tren });
  return ds;
}
A.tayNam = tayNam;
A.gocLop = gocLop;

function vePhu() {
  var ctx = cvPhu.getContext('2d'), dpr = window.devicePixelRatio || 1, p = curPage();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, cvPhu.width, cvPhu.height);
  if (!p) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  var i, a, b;

  // Vùng chọn: phủ màu xanh nhạt + viền nét đứt quanh khung bao
  if (S.sel) {
    ctx.save();
    ctx.translate(S.panX, S.panY); ctx.scale(S.zoom, S.zoom);
    ctx.imageSmoothingEnabled = S.zoom < 3;
    ctx.drawImage(S.sel.tint, 0, 0);
    ctx.restore();
    a = p2s(S.sel.bbox.x, S.sel.bbox.y); b = p2s(S.sel.bbox.x + S.sel.bbox.w, S.sel.bbox.y + S.sel.bbox.h);
    netDut(ctx, a.x, a.y, b.x - a.x, b.y - a.y);
  }

  if (S.khungTam) {
    a = p2s(S.khungTam.x, S.khungTam.y); b = p2s(S.khungTam.x + S.khungTam.w, S.khungTam.y + S.khungTam.h);
    netDut(ctx, a.x, a.y, b.x - a.x, b.y - a.y);
  }

  // Khung cắt
  if (S.crop) {
    var k = kichThuocKhung(), r = S.crop;
    a = p2s(r.x, r.y); b = p2s(r.x + r.w, r.y + r.h);
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,.55)';
    ctx.beginPath(); ctx.rect(0, 0, k.w, k.h); ctx.rect(a.x, a.y, b.x - a.x, b.y - a.y); ctx.fill('evenodd');
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 1; ctx.strokeRect(a.x + .5, a.y + .5, b.x - a.x, b.y - a.y);
    ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.beginPath();
    for (i = 1; i < 3; i++) {
      ctx.moveTo(a.x + (b.x - a.x) * i / 3, a.y); ctx.lineTo(a.x + (b.x - a.x) * i / 3, b.y);
      ctx.moveTo(a.x, a.y + (b.y - a.y) * i / 3); ctx.lineTo(b.x, a.y + (b.y - a.y) * i / 3);
    }
    ctx.stroke();
    A.tayNamCat().forEach(function (t) { oVuong(ctx, t.p.x, t.p.y); });
    ctx.restore();
  }

  // Khung biến đổi của lớp đang chọn
  var L = activeLayer();
  if (L && L.visible && S.tool === 'move' && !A.dangXemThu) {
    var g = gocLop(L);
    ctx.save();
    ctx.strokeStyle = L.locked ? 'rgba(160,170,185,.9)' : '#3d8bf0'; ctx.lineWidth = 1.25;
    if (L.locked) ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(g[0].x, g[0].y);
    for (i = 1; i < 4; i++) ctx.lineTo(g[i].x, g[i].y);
    ctx.closePath(); ctx.stroke();
    if (!L.locked) {
      ctx.setLineDash([]);
      var ds = tayNam(L), xoay = ds[ds.length - 1];
      ctx.beginPath(); ctx.moveTo(xoay.goc.x, xoay.goc.y); ctx.lineTo(xoay.p.x, xoay.p.y); ctx.stroke();
      for (i = 0; i < ds.length - 1; i++) oVuong(ctx, ds[i].p.x, ds[i].p.y);
      ctx.beginPath(); ctx.arc(xoay.p.x, xoay.p.y, 5.5, 0, 7); ctx.fillStyle = '#fff'; ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }

  // Điểm lấy mẫu của công cụ sao chép vùng
  if (S.tool === 'clone' && S.clone.src) {
    a = p2s(S.clone.src.x, S.clone.src.y);
    ctx.save(); ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(a.x - 8, a.y); ctx.lineTo(a.x + 8, a.y); ctx.moveTo(a.x, a.y - 8); ctx.lineTo(a.x, a.y + 8); ctx.stroke();
    ctx.strokeStyle = '#000'; ctx.lineWidth = .5; ctx.strokeRect(a.x - 8.5, a.y - 8.5, 17, 17);
    ctx.restore();
  }

  // Vòng tròn cỡ bút
  if (S.mouse && (S.tool === 'brush' || S.tool === 'eraser' || S.tool === 'clone') && !S.spaceDown) {
    var rad = Math.max(1.5, S.brush.size * S.zoom / 2);
    ctx.save();
    ctx.beginPath(); ctx.arc(S.mouse.x, S.mouse.y, rad, 0, 7);
    ctx.strokeStyle = 'rgba(0,0,0,.9)'; ctx.lineWidth = 2; ctx.stroke();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 1; ctx.stroke();
    ctx.restore();
  }
}
function oVuong(ctx, x, y) {
  ctx.fillStyle = '#fff'; ctx.strokeStyle = '#3d8bf0'; ctx.lineWidth = 1.25;
  ctx.fillRect(x - 4.5, y - 4.5, 9, 9); ctx.strokeRect(x - 4.5, y - 4.5, 9, 9);
}
function netDut(ctx, x, y, w, hh) {
  ctx.save(); ctx.lineWidth = 1;
  ctx.strokeStyle = '#000'; ctx.setLineDash([]); ctx.strokeRect(x + .5, y + .5, w, hh);
  ctx.strokeStyle = '#fff'; ctx.setLineDash([5, 5]); ctx.strokeRect(x + .5, y + .5, w, hh);
  ctx.restore();
}

function vongVe() {
  if (datCo(cvChinh)) _canVe = true;
  if (datCo(cvPhu)) _canVePhu = true;
  if (_canVe) { _canVe = false; veChinh(); }
  if (_canVePhu) { _canVePhu = false; vePhu(); }
  requestAnimationFrame(vongVe);
}
A.khoiDongVe = function () {
  cvChinh = $('#khung-ve'); cvPhu = $('#khung-phu');
  requestAnimationFrame(vongVe);
};
/* Dùng cho kiểm thử tự động: vẽ ngay, không chờ khung hình */
A.veNgay = function () { datCo(cvChinh); datCo(cvPhu); veChinh(); vePhu(); _canVe = _canVePhu = false; };
