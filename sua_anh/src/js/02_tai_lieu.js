'use strict';
/* =====================================================================
 * Tài liệu: mở ảnh, mở PDF (pdf.js), trang, thao tác trên lớp và trên trang.
 * ===================================================================== */

var MAX_CANH = 9000;          // cạnh dài nhất của một trang (điểm ảnh)
var MAX_DIEM = 60e6;          // số điểm ảnh tối đa của một ảnh mở vào

/* ---------- pdf.js: worker tạo từ mã nhúng sẵn trong file ---------- */
var _urlWorker = null;
function taoWorkerPdf() {
  if (A.khongWorker) return null;
  try {
    if (!_urlWorker) _urlWorker = URL.createObjectURL(new Blob([$('#ma-worker-pdf').textContent], { type: 'text/javascript' }));
    return new Worker(_urlWorker);
  } catch (_) { return null; }
}
/* Không tạo được worker (trình duyệt chặn): nạp mã xử lý PDF chạy ngay trên luồng chính */
function chayPdfLuongChinh() {
  A.khongWorker = true;
  if (window.pdfjsWorker) return;
  var s = document.createElement('script');
  s.textContent = $('#ma-worker-pdf').textContent;
  document.head.append(s);
}

/* ---------- Đọc file ảnh thành canvas ---------- */
A.decodeImage = async function (blob) {
  var nguon = null, w, hh;
  try {
    nguon = await createImageBitmap(blob, { imageOrientation: 'from-image' });
  } catch (_) {
    nguon = await new Promise(function (ok, loi) {
      var img = new Image(), url = URL.createObjectURL(blob);
      img.onload = function () { URL.revokeObjectURL(url); ok(img); };
      img.onerror = function () { URL.revokeObjectURL(url); loi(new Error('Không đọc được file ảnh này. Phần mềm mở được JPG, PNG, BMP, GIF, WebP và PDF.')); };
      img.src = url;
    });
  }
  w = nguon.width || nguon.naturalWidth; hh = nguon.height || nguon.naturalHeight;
  if (!w || !hh) throw new Error('Ảnh không có kích thước hợp lệ.');
  var k = Math.min(1, MAX_CANH / Math.max(w, hh), Math.sqrt(MAX_DIEM / (w * hh)));
  var c = mkCanvas(w * k, hh * k), ctx = c.getContext('2d');
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(nguon, 0, 0, c.width, c.height);
  if (nguon.close) nguon.close();
  c._k = k;
  if (k < 1) A.toast('Ảnh rất lớn nên đã thu về ' + c.width + ' × ' + c.height + ' điểm ảnh để máy chạy được.');
  return c;
};

function laPdf(dau, ten, kieu) {
  for (var i = 0; i < dau.length - 3; i++) if (dau[i] === 0x25 && dau[i + 1] === 0x50 && dau[i + 2] === 0x44 && dau[i + 3] === 0x46) return true;
  return /\.pdf$/i.test(ten || '') || kieu === 'application/pdf';
}

function dongNguon(ng) {
  Promise.resolve().then(function () { return ng.js.destroy(); }).catch(function () {}).then(function () { if (ng.worker) ng.worker.terminate(); });
}
function datTaiLieu(doc) {
  if (A.huyTam) A.huyTam();
  if (S.doc && S.doc !== doc) (S.doc.sources || []).forEach(dongNguon);
  S.doc = doc; S.pageIndex = 0; S.sel = null; S.crop = null;
  S.clone = { src: null, off: null };
  H.undo.length = 0; H.redo.length = 0;
  var p = curPage();
  S.activeId = p && p.layers.length ? p.layers[p.layers.length - 1].id : null;
  A.dungDaiTrang();
  A.capNhat();
  A.vuaManHinh();
}
A.datTaiLieu = datTaiLieu;

/* Trang ảnh (không lấy từ PDF). tyLe: {scale: số điểm ảnh trên mỗi point (1/72 inch) hoặc null nếu không rõ cỡ in} */
function trangAnh(canvas, tyLe, tenLop) {
  return mkPage({
    w: canvas.width, h: canvas.height, scale: tyLe ? tyLe.scale : null,
    layers: [mkLayer(canvas, { name: tenLop || 'Ảnh gốc', locked: true })], loaded: true, baseModified: true, touched: true,
  });
}
A.newDoc = function (canvas, ten, tyLe) {
  datTaiLieu({ name: ten || 'anh', kind: 'image', dirty: false, sources: [], nguonCo: tyLe ? tyLe.nguon : null, pages: [trangAnh(canvas, tyLe)] });
};

A.openFile = async function (file) {
  var ten = file.name || 'anh-dan.png';
  var dau = new Uint8Array(await file.slice(0, 262144).arrayBuffer());
  if (laDuAn(dau)) return A.moDuAn(file);
  if (laPsd(dau)) return A.moPsd(file);
  if (laPdf(dau.subarray(0, 1024), ten, file.type)) return A.openPdf(new Uint8Array(await file.arrayBuffer()), ten);
  var c = await A.decodeImage(file);
  A.newDoc(c, ten, tyLeAnh(docDpi(dau) * (c._k || 1), c.width, c.height));
};

/* Tìm dấu hiệu chữ ký số trong PDF (/ByteRange) */
function coChuKySo(b) {
  var m = [0x2F, 0x42, 0x79, 0x74, 0x65, 0x52, 0x61, 0x6E, 0x67, 0x65], n = b.length - m.length, i, j;
  tim: for (i = 0; i < n; i++) {
    if (b[i] !== 0x2F) continue;
    for (j = 1; j < m.length; j++) if (b[i + j] !== m[j]) continue tim;
    return true;
  }
  return false;
}

function napPdf(bytes, w) {
  var o = {
    data: bytes.slice(),          // pdf.js lấy luôn vùng nhớ, nên đưa bản sao
    isEvalSupported: false,       // chặn lỗi bảo mật CVE-2024-4367 của pdf.js 3.x
    enableXfa: false,
    stopAtErrors: false,
  };
  if (w) o.worker = new pdfjsLib.PDFWorker({ port: w });
  var tac = pdfjsLib.getDocument(o), coMatKhau = false;
  tac.onPassword = function (nhap, lyDo) {
    coMatKhau = true;
    $('#ban-rong').hidden = true;
    A.hoiChu(lyDo === 2 ? 'Mật khẩu chưa đúng. Nhập lại mật khẩu mở file:' : 'File PDF này có mật khẩu. Nhập mật khẩu để mở:', '', true)
      .then(function (mk) { $('#ban-rong').hidden = false; if (mk == null) tac.destroy(); else nhap(mk); });
  };
  var hongWorker = new Promise(function (_, loi) {
    if (w) w.onerror = function (e) { if (e && e.preventDefault) e.preventDefault(); loi({ hongWorker: true }); };
  });
  return Promise.race([tac.promise, hongWorker]).catch(function (e) {
    if (e && e.hongWorker) { try { tac.destroy(); } catch (_) {} try { w.terminate(); } catch (_) {} throw e; }
    if (w) { try { w.terminate(); } catch (_) {} }
    if (coMatKhau) throw new Error('Chưa mở được file PDF có mật khẩu.');
    throw new Error('Không mở được file PDF này (file hỏng hoặc không đúng định dạng).');
  });
}
/* Dùng cho kiểm thử: đọc một file PDF bằng đúng cách nạp của phần mềm */
A.docPdfThu = function (bytes) { var w = taoWorkerPdf(); if (!w) chayPdfLuongChinh(); return napPdf(bytes, w); };
/* Đặt kích thước trang theo trang PDF gốc và góc xoay hiện tại */
function datKhung(p, pg) {
  var vp = pg.getViewport({ scale: p.scale, rotation: (pg.rotate + p.rot) % 360 });
  p.w = Math.round(vp.width); p.h = Math.round(vp.height); p.vt = vp.transform.slice();
  return vp;
}
/* Mở một file PDF làm "nguồn": trả về nguồn và danh sách trang (chưa dựng ảnh) */
async function moNguonPdf(bytes, ten) {
  var w = taoWorkerPdf(), js;
  if (!w) chayPdfLuongChinh();
  try { js = await napPdf(bytes, w); }
  catch (e) {
    if (!(e && e.hongWorker)) throw e;
    chayPdfLuongChinh(); w = null;
    js = await napPdf(bytes, null);
  }
  var ng = { ten: ten || 'tai-lieu.pdf', bytes: bytes, js: js, worker: w, kySo: coChuKySo(bytes) };
  var pages = [], i, kDpi = S.pdfDpi / 72;
  for (i = 1; i <= js.numPages; i++) {
    var pg = await js.getPage(i), v1 = pg.getViewport({ scale: 1 });
    var p = mkPage({ nguon: ng, src: i - 1, scale: Math.min(kDpi, MAX_CANH / Math.max(v1.width, v1.height)) });
    datKhung(p, pg);
    pages.push(p);
  }
  return { nguon: ng, pages: pages };
}
A.moNguonPdf = moNguonPdf;
var CANH_BAO_KY_SO = 'File PDF này có chữ ký số. Bất kỳ chỉnh sửa nào (kể cả chèn thêm dấu, đổi thứ tự trang) cũng làm chữ ký số mất hiệu lực khi kiểm tra. Nếu cần giữ chữ ký số, đừng dùng bản đã sửa thay cho bản gốc.';
A.openPdf = async function (bytes, ten) {
  var kq = await moNguonPdf(bytes, ten);
  var doc = { name: kq.nguon.ten, kind: 'pdf', dirty: false, pages: kq.pages, sources: [kq.nguon] };
  await taiTrang(doc, 0);
  datTaiLieu(doc);
  if (kq.nguon.kySo) A.thongBaoHop('File có chữ ký số', CANH_BAO_KY_SO);
};

/* Dựng ảnh nền của một trang PDF (các lớp đã dán sẵn lên trang được giữ nguyên) */
async function taiTrang(doc, i) {
  var p = doc.pages[i];
  if (p.loaded) return;
  var pg = await p.nguon.js.getPage(p.src + 1);
  var vp = pg.getViewport({ scale: p.scale, rotation: (pg.rotate + p.rot) % 360 });
  var c = mkCanvas(p.w, p.h), ctx = c.getContext('2d');
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height);
  await pg.render({ canvasContext: ctx, viewport: vp }).promise;
  p.layers = [mkLayer(c, { name: 'Trang gốc', locked: true, isBase: true })].concat(p.layers.filter(function (l) { return !l.isBase; }));
  p.loaded = true;
}
A.taiTrang = taiTrang;
/* Trả lại bộ nhớ ảnh nền của trang PDF chưa hề bị sửa điểm ảnh (cần thì dựng lại được) */
function nhaTrang(p) {
  if (!p.nguon || p.baseModified || p.touched) return;
  p.layers = p.layers.filter(function (l) { return !l.isBase; }); p.loaded = false;
}

/* Chuyển tới trang số i (luôn dựng lại giao diện, dùng cả sau khi danh sách trang thay đổi) */
async function datTrangHienTai(i) {
  var doc = S.doc; i = clamp(i, 0, doc.pages.length - 1);
  var p = doc.pages[i];
  if (!p.loaded) { A.ban('Đang mở trang ' + (i + 1) + '…'); try { await taiTrang(doc, i); } finally { A.het(); } }
  S.pageIndex = i; S.sel = null; S.crop = null;
  S.activeId = p.layers.length ? p.layers[p.layers.length - 1].id : null;
}
A.gotoPage = async function (i) {
  var doc = S.doc; if (!doc || i < 0 || i >= doc.pages.length || i === S.pageIndex) return;
  if (A.huyTam) A.huyTam();
  var cu = curPage(), cuW = cu.w, cuH = cu.h;
  try { await datTrangHienTai(i); } catch (e) { A.loi(new Error('Không dựng được trang ' + (i + 1) + '.')); return; }
  nhaTrang(cu);
  var p = curPage();
  if (p.w !== cuW || p.h !== cuH) A.vuaManHinh();
  A.capNhat();
  A.chonODaiTrang();
};

/* ---------- Thao tác lớp ---------- */
A.setActive = function (id) { S.activeId = id; A.capNhat(); };

/* Thêm một ảnh thành lớp mới, đặt giữa phần đang nhìn thấy */
A.addLayer = function (canvas, ten, tuyChon) {
  var p = curPage(); if (!p) return null;
  var o = tuyChon || {}, L;
  record(o.label || 'Thêm lớp', function () {
    L = mkLayer(canvas, { name: ten || 'Lớp ' + p.layers.length });
    var k = 1;
    if (o.mm && p.scale) {                       // biết kích thước thật: đặt đúng cỡ trên trang PDF
      k = (o.mm / 25.4 * 72 * p.scale) / canvas.width;
    } else if (o.vuaTrang !== false) {
      k = Math.min(1, (p.w * (o.toiDa || 0.6)) / canvas.width, (p.h * (o.toiDa || 0.6)) / canvas.height);
    }
    L.sx = L.sy = k;
    if (o.mm) L.mm = o.mm;
    var g = A.tamNhin();
    L.cx = o.cx != null ? o.cx : clamp(g.x, 0, p.w);
    L.cy = o.cy != null ? o.cy : clamp(g.y, 0, p.h);
    if (o.blend) L.blend = o.blend;
    p.layers.push(L);
    S.activeId = L.id;
  });
  A.chonCongCu('move');
  A.capNhat();
  return L;
};
A.themLopTrong = function () {
  var p = curPage(); if (!p) return;
  record('Thêm lớp trống', function () {
    var L = mkLayer(mkCanvas(p.w, p.h), { name: 'Lớp vẽ ' + p.layers.length });
    p.layers.push(L); S.activeId = L.id;
  });
  A.capNhat();
};
A.xoaLop = function () {
  var p = curPage(), L = activeLayer(); if (!L) return;
  if (L.isBase) return A.toast('Không xóa được trang gốc của PDF. Có thể bấm biểu tượng con mắt để ẩn.');
  if (p.layers.length <= 1) return A.toast('Phải còn ít nhất một lớp.');
  record('Xóa lớp', function () {
    var i = p.layers.indexOf(L);
    p.layers.splice(i, 1);
    S.activeId = p.layers[Math.max(0, i - 1)].id;
  });
  A.capNhat();
};
A.nhanDoiLop = function () {
  var p = curPage(), L = activeLayer(); if (!L) return;
  record('Nhân đôi lớp', function () {
    var n = cloneLayer(L);
    n.id = 'L' + (_dem++); n.canvas = cloneCanvas(L.canvas); n.name = L.name + ' (bản sao)';
    n.isBase = false; n.locked = false;
    if (!L.isBase) { n.cx += 20; n.cy += 20; }
    p.layers.splice(p.layers.indexOf(L) + 1, 0, n);
    S.activeId = n.id;
  });
  A.capNhat();
};
A.doiThuTuLop = function (huong) {
  var p = curPage(), L = activeLayer(); if (!L || L.isBase) return;
  var i = p.layers.indexOf(L), j = i + huong;
  if (j < 0 || j >= p.layers.length || p.layers[j].isBase) return;
  record('Đổi thứ tự lớp', function () { p.layers.splice(i, 1); p.layers.splice(j, 0, L); });
  A.capNhat();
};
A.gopXuong = function () {
  var p = curPage(), L = activeLayer(); if (!L) return;
  var i = p.layers.indexOf(L);
  if (i <= 0) return A.toast('Không có lớp nào bên dưới để gộp.');
  var D = p.layers[i - 1];
  group('Gộp xuống lớp dưới', function () {
    if (D.kind === 'text') rasterizeIfText(D);
    var rel = layerMatrix(D).inverse().multiply(layerMatrix(L));
    pixelEdit(D, 'Gộp', function (ctx) {
      ctx.globalAlpha = L.opacity;
      ctx.globalCompositeOperation = L.blend === 'multiply' ? 'multiply' : 'source-over';
      ctx.setTransform(rel.a, rel.b, rel.c, rel.d, rel.e, rel.f);
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(L.canvas, 0, 0);
    });
    record('Bỏ lớp đã gộp', function () { p.layers.splice(p.layers.indexOf(L), 1); S.activeId = D.id; });
  });
  A.capNhat();
};
A.epPhang = function () {
  var p = curPage(); if (!p || p.layers.length < 2) return;
  record('Ép phẳng các lớp', function () {
    var c = flatten(p, null), nen = p.layers[0];
    var L = mkLayer(c, { name: nen.name, locked: true, isBase: nen.isBase });
    p.layers = [L]; p.baseModified = true; S.activeId = L.id;
  });
  A.capNhat();
};

/* ---------- Thao tác trên cả trang ---------- */
function lopNenChuan(p) {            // lớp dưới cùng nếu nó là ảnh/trang gốc
  var L = p.layers[0];
  return L && (L.isBase || L.locked) ? L : null;
}
A.cropPage = function (r0) {
  var p = curPage(); if (!p) return;
  var r = clampRect(r0, p.w, p.h);
  if (r.w < 2 || r.h < 2) return A.toast('Khung cắt quá nhỏ.');
  record('Cắt xén', function () {
    var nen = lopNenChuan(p);
    if (nen && isIdentity(nen, p)) {
      nen.canvas = copyRegion(nen.canvas, r); nen.cx = r.w / 2 + r.x; nen.cy = r.h / 2 + r.y;
    }
    p.layers.forEach(function (L) { L.cx -= r.x; L.cy -= r.y; });
    p.w = r.w; p.h = r.h; p.baseModified = true;
  });
  S.sel = null; S.crop = null;
  A.capNhat(); A.vuaManHinh();
};
/* kieu: 'phai' (90° thuận kim đồng hồ), 'trai', '180', 'ngang' (lật ngang), 'doc' (lật dọc) */
A.xoayLat = function (kieu) {
  var p = curPage(); if (!p) return;
  var doQuay = { phai: 90, trai: 270, '180': 180 }[kieu];
  if (doQuay && p.nguon && !p.baseModified) return A.xoayTrang(doQuay);     // trang PDF còn nguyên: xoay không mất chất lượng
  var ten = { phai: 'Xoay phải 90°', trai: 'Xoay trái 90°', '180': 'Xoay 180°', ngang: 'Lật ngang', doc: 'Lật dọc' }[kieu];
  record(ten, function () {
    var W = p.w, Hh = p.h;
    p.layers.forEach(function (L) {
      var x = L.cx, y = L.cy;
      if (kieu === 'phai') { L.cx = Hh - y; L.cy = x; L.rot += Math.PI / 2; }
      else if (kieu === 'trai') { L.cx = y; L.cy = W - x; L.rot -= Math.PI / 2; }
      else if (kieu === '180') { L.cx = W - x; L.cy = Hh - y; L.rot += Math.PI; }
      else if (kieu === 'ngang') { L.cx = W - x; L.sx = -L.sx; L.rot = -L.rot; }
      else if (kieu === 'doc') { L.cy = Hh - y; L.sy = -L.sy; L.rot = -L.rot; }
    });
    if (kieu === 'phai' || kieu === 'trai') { p.w = Hh; p.h = W; }
    var nen = lopNenChuan(p);
    if (nen) bakeToPage(nen, p);
    p.baseModified = true;
  });
  S.sel = null; S.crop = null;
  A.capNhat(); A.vuaManHinh();
};
A.doiCoAnh = function (wMoi, hMoi) {
  var p = curPage(); if (!p) return;
  wMoi = Math.round(wMoi); hMoi = Math.round(hMoi);
  if (wMoi < 1 || hMoi < 1 || wMoi > MAX_CANH || hMoi > MAX_CANH) return A.toast('Kích thước phải từ 1 đến ' + MAX_CANH + ' điểm ảnh.', true);
  record('Đổi kích thước ảnh', function () {
    var fx = wMoi / p.w, fy = hMoi / p.h;
    p.layers.forEach(function (L) {
      L.cx *= fx; L.cy *= fy;
      var xoay = Math.abs(Math.sin(L.rot)) > 0.5;      // lớp đang nằm ngang (xoay 90°) thì đổi trục
      L.sx *= xoay ? fy : fx; L.sy *= xoay ? fx : fy;
    });
    if (p.scale) p.scale *= fx;
    p.w = wMoi; p.h = hMoi;
    var nen = lopNenChuan(p);
    if (nen) bakeToPage(nen, p);
    p.baseModified = true;
  });
  S.sel = null; S.crop = null;
  A.capNhat(); A.vuaManHinh();
};

/* ---------- Lớp chữ ---------- */
function fontChu(t, px) {
  return (t.italic ? 'italic ' : '') + (t.bold ? 'bold ' : '') + px + 'px "' + t.font + '", "Times New Roman", serif';
}
/* Cỡ chữ: trang PDF tính bằng point (đúng cỡ khi in), ảnh thường tính bằng điểm ảnh */
function coChuPx(t) { var p = curPage(); return p && p.scale ? t.size * p.scale : t.size; }
function veChu(t) {
  var px = Math.max(2, coChuPx(t)), dong = String(t.content || ' ').split('\n');
  var do_ = mkCanvas(4, 4).getContext('2d');
  do_.font = fontChu(t, px);
  var rong = 1;
  dong.forEach(function (d) { rong = Math.max(rong, do_.measureText(d).width); });
  var cao = px * 1.3, le = Math.ceil(px * 0.25);
  var c = mkCanvas(Math.ceil(rong) + 2 * le, Math.ceil(cao * dong.length) + 2 * le), ctx = c.getContext('2d');
  ctx.font = fontChu(t, px); ctx.fillStyle = t.color; ctx.textBaseline = 'alphabetic';
  ctx.textAlign = t.align === 'center' ? 'center' : t.align === 'right' ? 'right' : 'left';
  var x = t.align === 'center' ? c.width / 2 : t.align === 'right' ? c.width - le : le;
  dong.forEach(function (d, i) { ctx.fillText(d, x, le + px * 0.98 + i * cao); });
  return c;
}
/* Vẽ lại lớp chữ sau khi đổi nội dung/kiểu, giữ nguyên điểm neo (trái, giữa hoặc phải ở mép trên) */
function capNhatLopChu(L) {
  var t = L.text, neoX = t.align === 'center' ? 0.5 : t.align === 'right' ? 1 : 0;
  var neo = toPage(L, L.canvas.width * neoX, 0);
  L.canvas = veChu(t);
  var m = layerMatrix(L), moi = m.transformPoint({ x: L.canvas.width * neoX, y: 0 });
  L.cx += neo.x - moi.x; L.cy += neo.y - moi.y;
}
A.capNhatLopChu = capNhatLopChu;
A.themChu = function (x, y) {
  var p = curPage(); if (!p) return null;
  var L;
  record('Thêm chữ', function () {
    var t = Object.assign({ content: 'Nhập chữ' }, S.text);
    L = mkLayer(veChu(t), { name: 'Chữ', kind: 'text', text: t });
    L.cx = x + L.canvas.width / 2; L.cy = y + L.canvas.height / 2;
    p.layers.push(L); S.activeId = L.id;
  });
  A.capNhat();
  return L;
};
