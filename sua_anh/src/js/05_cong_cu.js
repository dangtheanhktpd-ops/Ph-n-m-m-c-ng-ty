'use strict';
/* =====================================================================
 * Công cụ: di chuyển/biến đổi, chọn vùng, đũa thần, cắt xén, bút, tẩy,
 * sao chép vùng, chữ, hút màu, kéo trang. Xử lý chuột và bánh xe.
 * ===================================================================== */
var CONG_CU = [
  { id: 'move', ten: 'Di chuyển, co giãn, xoay lớp', phim: 'V', goiY: 'Bấm vào lớp để chọn, kéo để dời. Kéo ô vuông ở góc để co giãn (giữ Shift: co tự do), kéo chấm tròn để xoay (giữ Shift: nhảy 15°). Phím mũi tên dời từng điểm.',
    icon: '<path d="M5 3l14 8-6 1.5L11 19z"/>' },
  { id: 'select', ten: 'Chọn vùng chữ nhật', phim: 'M', goiY: 'Kéo để chọn vùng. Bấm một cái để bỏ chọn. Delete: xóa phần đã chọn.',
    icon: '<rect x="4" y="5" width="16" height="14" stroke-dasharray="3 2.4"/>' },
  { id: 'wand', ten: 'Chọn theo màu (đũa thần)', phim: 'W', goiY: 'Bấm vào vùng màu muốn chọn (ví dụ nền trắng). Giữ Shift để chọn thêm. Delete: xóa phần đã chọn thành trong suốt.',
    icon: '<path d="M4 20L14 10"/><path d="M17 3v5M14.5 5.5h5M19 11v3M17.5 12.5h3M10 4v2M9 5h2"/>' },
  { id: 'crop', ten: 'Cắt xén', phim: 'C', goiY: 'Kéo để đặt khung cắt, chỉnh bằng các ô vuông. Enter hoặc bấm đúp: cắt. Esc: bỏ.',
    icon: '<path d="M7 3v14h14M3 7h14v14"/>' },
  null,
  { id: 'brush', ten: 'Bút vẽ', phim: 'B', goiY: 'Kéo để vẽ bằng màu đang chọn. Phím [ và ]: đổi cỡ bút.',
    icon: '<path d="M4 20l1.2-4.5L16 4.7l3.3 3.3L8.5 18.8z"/><path d="M14 6.7l3.3 3.3"/>' },
  { id: 'eraser', ten: 'Tẩy', phim: 'E', goiY: 'Kéo để tẩy thành trong suốt. Phím [ và ]: đổi cỡ tẩy.',
    icon: '<path d="M9 20h11"/><path d="M5.5 15.5l8.5-9.5 5.5 5-7.5 9H9z"/><path d="M9.5 11l5.5 5"/>' },
  { id: 'clone', ten: 'Sao chép vùng (che vết bẩn)', phim: 'S', goiY: 'Giữ Alt và bấm vào chỗ sạch để lấy mẫu, rồi tô lên chỗ cần che.',
    icon: '<path d="M12 4a2.6 2.6 0 0 1 1.6 4.7V12h3.2l1.7 4H5.5l1.7-4h3.2V8.7A2.6 2.6 0 0 1 12 4z"/><path d="M5 20h14"/>' },
  { id: 'text', ten: 'Chữ', phim: 'T', goiY: 'Bấm vào chỗ muốn thêm chữ rồi gõ nội dung ở bảng bên phải. Bấm vào chữ có sẵn để sửa.',
    icon: '<path d="M5 7V4.5h14V7M12 4.5v15M9 19.5h6"/>' },
  { id: 'picker', ten: 'Hút màu', phim: 'I', goiY: 'Bấm vào ảnh để lấy màu tại đó làm màu vẽ.',
    icon: '<path d="M14 6l4 4"/><path d="M4 20l1.5-5 9.5-9.5a2.1 2.1 0 0 1 3 3L8.5 18z"/>' },
  null,
  { id: 'hand', ten: 'Kéo trang', phim: 'H', goiY: 'Kéo để dời vùng nhìn. Ở công cụ khác: giữ phím cách (Space) rồi kéo. Ctrl + lăn chuột: phóng to, thu nhỏ.',
    icon: '<path d="M8 13V6.5a1.5 1.5 0 0 1 3 0V11V5a1.5 1.5 0 0 1 3 0v6V6.5a1.5 1.5 0 0 1 3 0V15c0 3.5-2.2 5.5-5.5 5.5-3 0-4.6-1.3-6.2-4.5L4 13.2c.9-1 2.2-.9 3 .1z"/>' },
];
A.CONG_CU = CONG_CU;
var T = {};
var keo = null;       // thao tác kéo chuột đang diễn ra

function diem(e) {
  var r = cvPhu.getBoundingClientRect(), sx = e.clientX - r.left, sy = e.clientY - r.top, g = s2p(sx, sy);
  return { sx: sx, sy: sy, x: g.x, y: g.y };
}
A.chonCongCu = function (id) {
  if (S.tool === id) return;
  if (A.huyTam) A.huyTam();
  if (S.tool === 'crop') S.crop = null;
  S.tool = id;
  A.capNhatCongCu();
  A.render();
};

/* ---------- Di chuyển / biến đổi ---------- */
function trongLop(L, x, y) {
  var q = toLocal(L, x, y);
  return q.x >= 0 && q.y >= 0 && q.x <= L.canvas.width && q.y <= L.canvas.height;
}
function trungLop(p, x, y) {
  for (var i = p.layers.length - 1; i >= 0; i--) {
    var L = p.layers[i];
    if (!L.visible || !trongLop(L, x, y)) continue;
    if (i === 0 || L.isBase || L.kind === 'text') return L;
    var w = L.canvas.width, hh = L.canvas.height;
    if (Math.abs(w * L.sx * hh * L.sy) < 0.3 * p.w * p.h) return L;        // vật nhỏ: bấm trong khung là trúng
    var q = toLocal(L, x, y), r = Math.max(1, Math.round(5 / (S.zoom * Math.abs(L.sx))));
    var kh = clampRect({ x: q.x - r, y: q.y - r, w: 2 * r + 1, h: 2 * r + 1 }, w, hh);
    if (kh.w < 1 || kh.h < 1) continue;
    var d = L.canvas.getContext('2d').getImageData(kh.x, kh.y, kh.w, kh.h).data;
    for (var j = 3; j < d.length; j += 4) if (d[j] > 10) return L;
  }
  return null;
}
function trungTayNam(L, sx, sy) {
  var ds = tayNam(L), i;
  for (i = ds.length - 1; i >= 0; i--) if (Math.hypot(ds[i].p.x - sx, ds[i].p.y - sy) <= 9) return ds[i];
  return null;
}
/* Lớp chữ sau khi co giãn: vẽ lại chữ ở cỡ mới cho nét, thay vì kéo giãn ảnh */
function datLaiCoChu(L) {
  var f = Math.abs(L.sy);
  if (Math.abs(f - 1) < 1e-3 && Math.abs(Math.abs(L.sx) - 1) < 1e-3) return;
  var t = L.text, neoX = t.align === 'center' ? 0.5 : t.align === 'right' ? 1 : 0;
  var neo = toPage(L, L.canvas.width * neoX, 0);
  t.size = Math.max(1, Math.round(t.size * f * 10) / 10);
  L.sx /= f; L.sy /= f;
  L.canvas = veChu(t);
  var moi = toPage(L, L.canvas.width * neoX, 0);
  L.cx += neo.x - moi.x; L.cy += neo.y - moi.y;
}
T.move = {
  down: function (g, e) {
    var p = curPage(), L = activeLayer();
    if (L && !L.locked && L.visible) {
      var t = trungTayNam(L, g.sx, g.sy);
      if (t) return {
        kind: t.kind, hx: t.hx, hy: t.hy, id: L.id, snap: snapPage(p), doi: false,
        st: { cx: L.cx, cy: L.cy, sx: L.sx, sy: L.sy, rot: L.rot }, a0: Math.atan2(g.y - L.cy, g.x - L.cx),
      };
    }
    var trung = trungLop(p, g.x, g.y);
    if (L && !L.locked && L.visible && trongLop(L, g.x, g.y) &&
        (!trung || p.layers.indexOf(trung) < p.layers.indexOf(L))) trung = L;
    if (!trung) return null;
    if (trung.id !== S.activeId) { S.activeId = trung.id; A.capNhat(); }
    if (trung.locked) return null;
    return { kind: 'drag', id: trung.id, x0: g.x, y0: g.y, cx0: trung.cx, cy0: trung.cy, snap: snapPage(p), doi: false };
  },
  move: function (g, e, d) {
    var L = layerById(curPage(), d.id); if (!L) return;
    if (d.kind === 'drag') {
      var dx = g.x - d.x0, dy = g.y - d.y0;
      if (e.shiftKey) { if (Math.abs(dx) > Math.abs(dy)) dy = 0; else dx = 0; }
      L.cx = d.cx0 + dx; L.cy = d.cy0 + dy;
      if (dx || dy) d.doi = true;
    } else if (d.kind === 'rotate') {
      var a = d.st.rot + Math.atan2(g.y - d.st.cy, g.x - d.st.cx) - d.a0;
      if (e.shiftKey) a = Math.round(a / (Math.PI / 12)) * (Math.PI / 12);
      L.rot = a; d.doi = true;
    } else {
      var st = d.st, w = L.canvas.width, hh = L.canvas.height, c = Math.cos(st.rot), s = Math.sin(st.rot);
      var ax = st.cx + c * (-d.hx * w * st.sx / 2) - s * (-d.hy * hh * st.sy / 2);
      var ay = st.cy + s * (-d.hx * w * st.sx / 2) + c * (-d.hy * hh * st.sy / 2);
      var vx = g.x - ax, vy = g.y - ay, rx = c * vx + s * vy, ry = -s * vx + c * vy;
      var sx = st.sx, sy = st.sy;
      if (d.hx && d.hy && !e.shiftKey) {
        var ux = d.hx * w * st.sx, uy = d.hy * hh * st.sy;
        var f = Math.max(0.01, (rx * ux + ry * uy) / (ux * ux + uy * uy));
        sx = st.sx * f; sy = st.sy * f;
      } else {
        if (d.hx) { sx = rx * d.hx / w; if (Math.abs(sx) < 0.004) sx = 0.004 * (sx < 0 ? -1 : 1); }
        if (d.hy) { sy = ry * d.hy / hh; if (Math.abs(sy) < 0.004) sy = 0.004 * (sy < 0 ? -1 : 1); }
      }
      L.sx = sx; L.sy = sy;
      L.cx = ax + c * (d.hx * w * sx / 2) - s * (d.hy * hh * sy / 2);
      L.cy = ay + s * (d.hx * w * sx / 2) + c * (d.hy * hh * sy / 2);
      d.doi = true;
    }
    A.render();
    A.capNhatSoLop();
  },
  up: function (g, e, d) {
    if (!d.doi) return;
    var L = layerById(curPage(), d.id);
    if (L && L.kind === 'text' && d.kind === 'scale') datLaiCoChu(L);
    pushSnap(d.kind === 'drag' ? 'Di chuyển lớp' : d.kind === 'rotate' ? 'Xoay lớp' : 'Co giãn lớp', d.snap);
    A.capNhat();
  },
  cursor: function (g) {
    var L = activeLayer();
    if (L && !L.locked && L.visible) {
      var t = trungTayNam(L, g.sx, g.sy);
      if (t) return t.kind === 'rotate' ? 'grab' : 'nwse-resize';
      if (trongLop(L, g.x, g.y)) return 'move';
    }
    return 'default';
  },
};
/* Đặt số liệu lớp bằng tay (từ bảng tùy chọn): gọi fn để sửa rồi ghi lịch sử */
A.suaLop = function (ten, fn) {
  var L = activeLayer(); if (!L) return;
  record(ten, function () { fn(L); if (L.kind === 'text') datLaiCoChu(L); });
  A.capNhat();
};
A.dichLop = function (dx, dy) {
  var L = activeLayer(); if (!L || L.locked) return;
  record('Di chuyển lớp', function () { L.cx += dx; L.cy += dy; });
  A.render(); A.capNhatSoLop();
};

/* ---------- Chọn vùng chữ nhật ---------- */
T.select = {
  down: function (g) { return { kind: 'sel', x0: g.x, y0: g.y, doi: false }; },
  move: function (g, e, d) {
    var p = curPage(), x0 = clamp(d.x0, 0, p.w), y0 = clamp(d.y0, 0, p.h), x1 = clamp(g.x, 0, p.w), y1 = clamp(g.y, 0, p.h);
    if (Math.abs(g.x - d.x0) * S.zoom > 3 || Math.abs(g.y - d.y0) * S.zoom > 3) d.doi = true;
    S.khungTam = { x: Math.min(x0, x1), y: Math.min(y0, y1), w: Math.abs(x1 - x0), h: Math.abs(y1 - y0) };
    A.renderPhu();
    $('#tt-toa-do').textContent = Math.round(S.khungTam.w) + ' × ' + Math.round(S.khungTam.h);
  },
  up: function (g, e, d) {
    var r = S.khungTam; S.khungTam = null;
    if (!d.doi || !r) return A.boChon();
    A.chonChuNhat(Math.round(r.x), Math.round(r.y), Math.round(r.w), Math.round(r.h));
  },
  cursor: function () { return 'crosshair'; },
};

/* ---------- Đũa thần ---------- */
T.wand = {
  down: function (g, e) {
    A.chay('Đang chọn theo màu…', function () { A.duaThan(g.x, g.y, e.shiftKey); });
    return null;
  },
  cursor: function () { return 'crosshair'; },
};

/* ---------- Cắt xén ---------- */
A.tayNamCat = function () {
  var r = S.crop, a = p2s(r.x, r.y), b = p2s(r.x + r.w, r.y + r.h), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
  return [
    { hx: -1, hy: -1, p: { x: a.x, y: a.y } }, { hx: 0, hy: -1, p: { x: mx, y: a.y } }, { hx: 1, hy: -1, p: { x: b.x, y: a.y } },
    { hx: 1, hy: 0, p: { x: b.x, y: my } }, { hx: 1, hy: 1, p: { x: b.x, y: b.y } }, { hx: 0, hy: 1, p: { x: mx, y: b.y } },
    { hx: -1, hy: 1, p: { x: a.x, y: b.y } }, { hx: -1, hy: 0, p: { x: a.x, y: my } },
  ];
};
/* Khung từ điểm neo (ax,ay) tới điểm kéo (bx,by), có khóa tỉ lệ, nằm gọn trong trang */
function khungCat(ax, ay, bx, by, khoaTruc) {
  var p = curPage(), tl = S.cropRatio;
  bx = clamp(bx, 0, p.w); by = clamp(by, 0, p.h);
  var w = Math.abs(bx - ax), hh = Math.abs(by - ay), dx = bx >= ax ? 1 : -1, dy = by >= ay ? 1 : -1;
  if (tl > 0) {
    if (khoaTruc === 'y' || (khoaTruc !== 'x' && hh * tl > w)) w = hh * tl; else hh = w / tl;
    var maxW = dx > 0 ? p.w - ax : ax, maxH = dy > 0 ? p.h - ay : ay, k = Math.min(1, maxW / w, maxH / hh);
    w *= k; hh *= k;
  }
  return { x: dx > 0 ? ax : ax - w, y: dy > 0 ? ay : ay - hh, w: w, h: hh };
}
T.crop = {
  down: function (g) {
    var p = curPage(), r = S.crop;
    if (r) {
      var ds = A.tayNamCat(), i;
      for (i = 0; i < ds.length; i++) if (Math.hypot(ds[i].p.x - g.sx, ds[i].p.y - g.sy) <= 9)
        return { kind: 'cropSize', hx: ds[i].hx, hy: ds[i].hy, r0: Object.assign({}, r) };
      if (g.x >= r.x && g.x <= r.x + r.w && g.y >= r.y && g.y <= r.y + r.h)
        return { kind: 'cropMove', x0: g.x, y0: g.y, r0: Object.assign({}, r) };
    }
    return { kind: 'cropNew', x0: clamp(g.x, 0, p.w), y0: clamp(g.y, 0, p.h) };
  },
  move: function (g, e, d) {
    var p = curPage(), r0 = d.r0;
    if (d.kind === 'cropNew') S.crop = khungCat(d.x0, d.y0, g.x, g.y);
    else if (d.kind === 'cropMove') {
      S.crop = { x: clamp(r0.x + g.x - d.x0, 0, p.w - r0.w), y: clamp(r0.y + g.y - d.y0, 0, p.h - r0.h), w: r0.w, h: r0.h };
    } else {
      var ax = d.hx > 0 ? r0.x : d.hx < 0 ? r0.x + r0.w : r0.x, ay = d.hy > 0 ? r0.y : d.hy < 0 ? r0.y + r0.h : r0.y;
      var bx = d.hx ? g.x : r0.x + r0.w, by = d.hy ? g.y : r0.y + r0.h;
      S.crop = khungCat(ax, ay, bx, by, d.hx && !d.hy ? 'x' : d.hy && !d.hx ? 'y' : null);
    }
    A.renderPhu(); A.capNhatSoCat();
  },
  up: function () {
    if (S.crop && (S.crop.w < 3 || S.crop.h < 3)) S.crop = null;
    A.renderPhu(); A.capNhatSoCat();
  },
  dbl: function () { A.apDungCat(); },
  cursor: function (g) {
    var r = S.crop;
    if (r) {
      var ds = A.tayNamCat(), i;
      for (i = 0; i < ds.length; i++) if (Math.hypot(ds[i].p.x - g.sx, ds[i].p.y - g.sy) <= 9) return 'nwse-resize';
      if (g.x >= r.x && g.x <= r.x + r.w && g.y >= r.y && g.y <= r.y + r.h) return 'move';
    }
    return 'crosshair';
  },
};
A.apDungCat = function () {
  if (!S.crop) return;
  var r = { x: Math.round(S.crop.x), y: Math.round(S.crop.y), w: Math.round(S.crop.w), h: Math.round(S.crop.h) };
  A.cropPage(r);
  A.capNhatCongCu();
};

/* ---------- Bút, tẩy, sao chép vùng ---------- */
function veDoan(d, L, a, b) {
  var ctx = ctxSach(L.canvas), r = d.co / 2, le = r + d.nhoe * 3 + 2;
  var x0 = Math.floor(Math.min(a.x, b.x) - le), y0 = Math.floor(Math.min(a.y, b.y) - le);
  var x1 = Math.ceil(Math.max(a.x, b.x) + le), y1 = Math.ceil(Math.max(a.y, b.y) + le);
  function hinh(c) {
    if (d.nhoe > 0) c.filter = 'blur(' + d.nhoe.toFixed(2) + 'px)';
    c.lineWidth = d.co; c.lineCap = 'round'; c.lineJoin = 'round';
    c.beginPath();
    if (a.x === b.x && a.y === b.y) { c.arc(a.x, a.y, r, 0, 7); c.fill(); }
    else { c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); c.stroke(); }
  }
  if (d.kep) {                       // vùng chọn chữ nhật: chỉ vẽ bên trong
    var m = layerMatrix(L);
    ctx.setTransform(m.a, m.b, m.c, m.d, m.e, m.f);
    ctx.beginPath(); ctx.rect(d.kep.x, d.kep.y, d.kep.w, d.kep.h); ctx.clip();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }
  if (d.loai === 'brush') { ctx.strokeStyle = ctx.fillStyle = S.fg; hinh(ctx); }
  else if (d.loai === 'eraser') { ctx.globalCompositeOperation = 'destination-out'; ctx.strokeStyle = ctx.fillStyle = '#000'; hinh(ctx); }
  else {
    var w = x1 - x0, hh = y1 - y0;
    if (!d.tam || d.tam.width < w || d.tam.height < hh) d.tam = mkCanvas(w + 96, hh + 96);
    var tc = d.tam.getContext('2d');
    tc.setTransform(1, 0, 0, 1, 0, 0); tc.globalCompositeOperation = 'source-over'; tc.filter = 'none';
    tc.clearRect(0, 0, d.tam.width, d.tam.height);
    tc.save(); tc.translate(-x0, -y0); tc.strokeStyle = tc.fillStyle = '#000'; hinh(tc); tc.restore();
    tc.globalCompositeOperation = 'source-in';
    tc.drawImage(d.truoc, -x0 - d.lech.x, -y0 - d.lech.y);
    ctx.drawImage(d.tam, 0, 0, w, hh, x0, y0, w, hh);
  }
  ctx.restore();
  if (!d.bb) d.bb = { x0: x0, y0: y0, x1: x1, y1: y1 };
  else { d.bb.x0 = Math.min(d.bb.x0, x0); d.bb.y0 = Math.min(d.bb.y0, y0); d.bb.x1 = Math.max(d.bb.x1, x1); d.bb.y1 = Math.max(d.bb.y1, y1); }
}
function batDauNet(loai) {
  return function (g, e) {
    var L = activeLayer(); if (!L) return null;
    if (loai === 'clone' && e.altKey) { S.clone.src = { x: g.x, y: g.y }; S.clone.off = null; A.renderPhu(); return null; }
    if (!L.visible) { A.toast('Lớp đang chọn đang bị ẩn.'); return null; }
    if (loai === 'clone' && !S.clone.src) { A.toast('Giữ Alt và bấm vào chỗ muốn lấy mẫu trước, rồi mới tô lên chỗ cần che.'); return null; }
    rasterizeIfText(L);
    var inv = layerMatrix(L).inverse(), k = Math.sqrt(Math.abs(inv.a * inv.d - inv.b * inv.c));
    var d = { kind: 'net', loai: loai, id: L.id, inv: inv, truoc: cloneCanvas(L.canvas), co: Math.max(1, S.brush.size * k), bb: null };
    d.nhoe = S.brush.soft > 0 ? d.co * S.brush.soft / 100 * 0.25 : 0;
    if (S.sel && S.sel.rect) d.kep = S.sel.rect;
    var q = inv.transformPoint({ x: g.x, y: g.y });
    if (loai === 'clone') {
      if (!S.clone.off) S.clone.off = { x: S.clone.src.x - g.x, y: S.clone.src.y - g.y };
      var q2 = inv.transformPoint({ x: g.x + S.clone.off.x, y: g.y + S.clone.off.y });
      d.lech = { x: Math.round(q2.x - q.x), y: Math.round(q2.y - q.y) };
    }
    d.cuoi = { x: q.x, y: q.y };
    veDoan(d, L, d.cuoi, d.cuoi);
    A.render();
    return d;
  };
}
function tiepNet(g, e, d) {
  var L = layerById(curPage(), d.id); if (!L) return;
  var q = d.inv.transformPoint({ x: g.x, y: g.y }), b = { x: q.x, y: q.y };
  veDoan(d, L, d.cuoi, b); d.cuoi = b;
  A.render();
}
function ketNet(g, e, d) {
  var L = layerById(curPage(), d.id); if (!L || !d.bb) return;
  var c = L.canvas, r = clampRect({ x: d.bb.x0, y: d.bb.y0, w: d.bb.x1 - d.bb.x0, h: d.bb.y1 - d.bb.y0 }, c.width, c.height);
  if (r.w < 1 || r.h < 1) return;
  if (S.sel && !S.sel.rect) tronTheoVungChon(L, d.truoc, r);
  pushPatch(L, { brush: 'Vẽ', eraser: 'Tẩy', clone: 'Sao chép vùng' }[d.loai], r, copyRegion(d.truoc, r));
  A.capNhat();
}
T.brush = { down: batDauNet('brush'), move: tiepNet, up: ketNet, cursor: function () { return 'none'; } };
T.eraser = { down: batDauNet('eraser'), move: tiepNet, up: ketNet, cursor: function () { return 'none'; } };
T.clone = { down: batDauNet('clone'), move: tiepNet, up: ketNet, cursor: function () { return 'none'; } };

/* ---------- Chữ ---------- */
T.text = {
  down: function (g) {
    var p = curPage(), i, L;
    for (i = p.layers.length - 1; i >= 0; i--) {
      L = p.layers[i];
      if (L.kind === 'text' && L.visible && trongLop(L, g.x, g.y)) { S.activeId = L.id; A.capNhat(); A.vaoOChu(false); return null; }
    }
    if (!p.scale && S.text.size < p.h / 60) S.text.size = Math.round(p.h / 28);
    A.themChu(g.x, g.y);
    A.vaoOChu(true);
    return null;
  },
  cursor: function () { return 'text'; },
};

/* ---------- Hút màu ---------- */
function hutMau(g) {
  var p = curPage(); if (g.x < 0 || g.y < 0 || g.x >= p.w || g.y >= p.h) return;
  var c = mkCanvas(1, 1), x = c.getContext('2d');
  x.fillStyle = '#fff'; x.fillRect(0, 0, 1, 1);
  x.translate(-Math.floor(g.x), -Math.floor(g.y));
  p.layers.forEach(function (L) { drawLayer(x, L, false); });
  var d = x.getImageData(0, 0, 1, 1).data;
  A.datMau(rgbToHex(d[0], d[1], d[2]));
}
T.picker = {
  down: function (g) { hutMau(g); return { kind: 'hut' }; },
  move: function (g) { hutMau(g); },
  up: function () {},
  cursor: function () { return 'crosshair'; },
};
T.hand = { cursor: function () { return 'grab'; } };

/* ---------- Chuột, bánh xe ---------- */
A.khoiDongChuot = function () {
  cvPhu.addEventListener('pointerdown', function (e) {
    if (!curPage()) return;
    if (document.activeElement && document.activeElement !== document.body && e.button === 0 && S.tool !== 'text') document.activeElement.blur();
    var g = diem(e);
    try { cvPhu.setPointerCapture(e.pointerId); } catch (_) {}
    if (e.button === 1 || (e.button === 0 && (S.spaceDown || S.tool === 'hand'))) {
      keo = { kind: 'pan', x0: e.clientX, y0: e.clientY, px: S.panX, py: S.panY };
      cvPhu.style.cursor = 'grabbing'; e.preventDefault(); return;
    }
    if (e.button !== 0) return;
    var t = T[S.tool];
    try { keo = t && t.down ? (t.down(g, e) || null) : null; } catch (err) { keo = null; A.loi(err); }
  });
  cvPhu.addEventListener('pointermove', function (e) {
    var p = curPage(); if (!p) return;
    var g = diem(e);
    S.mouse = { x: g.sx, y: g.sy };
    if (keo) {
      if (keo.kind === 'pan') { S.panX = keo.px + e.clientX - keo.x0; S.panY = keo.py + e.clientY - keo.y0; A.render(); return; }
      try { T[S.tool].move && T[S.tool].move(g, e, keo); } catch (err) { keo = null; A.loi(err); }
    } else {
      var t = T[S.tool];
      cvPhu.style.cursor = S.spaceDown ? 'grab' : (t && t.cursor ? t.cursor(g) : 'default');
      if (g.x >= 0 && g.y >= 0 && g.x < p.w && g.y < p.h) $('#tt-toa-do').textContent = Math.floor(g.x) + ', ' + Math.floor(g.y);
      else $('#tt-toa-do').textContent = '';
    }
    if (S.tool === 'brush' || S.tool === 'eraser' || S.tool === 'clone') A.renderPhu();
  });
  function tha(e) {
    if (!keo) return;
    var d = keo; keo = null;
    if (d.kind === 'pan') { cvPhu.style.cursor = ''; return; }
    try { T[S.tool].up && T[S.tool].up(diem(e), e, d); } catch (err) { A.loi(err); }
  }
  cvPhu.addEventListener('pointerup', tha);
  cvPhu.addEventListener('pointercancel', tha);
  cvPhu.addEventListener('pointerleave', function () { S.mouse = null; A.renderPhu(); });
  cvPhu.addEventListener('dblclick', function (e) { var t = T[S.tool]; if (curPage() && t && t.dbl) t.dbl(diem(e), e); });
  cvPhu.addEventListener('wheel', A.lanChuot, { passive: false });
  cvPhu.addEventListener('contextmenu', function (e) { e.preventDefault(); });
};
A.lanChuot = function (e) {
  e.preventDefault();
  if (!curPage()) return;
  var r = cvPhu.getBoundingClientRect(), k = e.deltaMode === 1 ? 32 : 1, dx = e.deltaX * k, dy = e.deltaY * k;
  if (e.ctrlKey || e.metaKey) A.zoomTai(Math.exp(-dy * 0.0025), e.clientX - r.left, e.clientY - r.top);
  else {
    if (e.shiftKey && !dx) { dx = dy; dy = 0; }
    S.panX -= dx; S.panY -= dy; A.render();
  }
};
A.dangKeo = function () { return !!keo; };
