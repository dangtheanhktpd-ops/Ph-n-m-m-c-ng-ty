/* Kiểm thử tự động mốc 2: thao tác trang PDF, dán lớp lên nhiều trang, dấu giáp lai,
 * lưu / mở lại bản nhiều lớp (.suaanh), mở file PSD.
 *
 * Chạy:  node sua_anh/kiem_thu/chay_thu_moc2.js [thư mục ghi kết quả]
 * Dữ liệu thử đều do bài thử tự tạo (không dùng tài liệu thật).
 */
'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');
let chromium;
try { ({ chromium } = require('playwright')); }
catch (_) { ({ chromium } = require('/opt/node-tools/node_modules/playwright')); }

const GOC = path.resolve(__dirname, '..');
const RA = path.resolve(process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), 'sua-anh-thu2-')));
fs.mkdirSync(RA, { recursive: true });

let dat = 0, hong = 0;
const loiTrang = [];
function kiem(dk, ten, them) {
  if (dk) { dat++; console.log('  ✓ ' + ten); }
  else { hong++; console.log('  ✗ ' + ten + (them !== undefined ? '  →  ' + JSON.stringify(them) : '')); }
}
const gan = (a, b, s) => Math.abs(a - b) <= s;

async function taoDuLieu(page) {
  return page.evaluate(async () => {
    function b64(u8) { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); }
    async function bytes(c, type, q) { const b = await new Promise(r => c.toBlob(r, type, q)); return new Uint8Array(await b.arrayBuffer()); }
    const { PDFDocument, StandardFonts, rgb } = PDFLib;
    async function pdf(soTrang, kho, nhan) {
      const d = await PDFDocument.create(), f = await d.embedFont(StandardFonts.Helvetica);
      for (let i = 1; i <= soTrang; i++) {
        const p = d.addPage(kho);
        p.drawText(nhan + ' ' + i, { x: 60, y: kho[1] - 80, size: 26, font: f, color: rgb(0, 0, 0) });
        p.drawRectangle({ x: 60, y: 60, width: 120, height: 40, color: rgb(0, 0.45, 0.2) });
      }
      return d.save();
    }
    // con dấu tròn đỏ nền trong suốt 240×240
    const c = document.createElement('canvas'); c.width = c.height = 240; const x = c.getContext('2d');
    x.strokeStyle = x.fillStyle = '#d2232a'; x.lineWidth = 7; x.beginPath(); x.arc(120, 120, 112, 0, 7); x.stroke();
    x.lineWidth = 2; x.beginPath(); x.arc(120, 120, 78, 0, 7); x.stroke();
    x.font = 'bold 26px Arial'; x.textAlign = 'center'; x.fillText('MẪU THỬ', 120, 130);
    const a = document.createElement('canvas'); a.width = 800; a.height = 600; const y = a.getContext('2d');
    y.fillStyle = '#2f6fb5'; y.fillRect(0, 0, 800, 600); y.fillStyle = '#f2c94c'; y.fillRect(200, 150, 400, 300);

    // PSD 300×200: nền đỏ; lớp xanh dương 50% có mặt nạ che nửa phải; nhóm 50% chứa lớp xanh lá kiểu "nhân"; lớp vàng bị ẩn
    function mau(w, h, r, g, bl) { const d = new Uint8ClampedArray(w * h * 4); for (let i = 0; i < d.length; i += 4) { d[i] = r; d[i + 1] = g; d[i + 2] = bl; d[i + 3] = 255; } return { width: w, height: h, data: d }; }
    const psd = {
      width: 300, height: 200,
      imageResources: { resolutionInfo: { horizontalResolution: 300, horizontalResolutionUnit: 'PPI', widthUnit: 'Inches', verticalResolution: 300, verticalResolutionUnit: 'PPI', heightUnit: 'Inches' } },
      imageData: mau(300, 200, 9, 9, 9),
      children: [                                     // thứ tự từ dưới lên
        { name: 'Nen do', left: 0, top: 0, right: 300, bottom: 200, imageData: mau(300, 200, 255, 0, 0) },
        { name: 'Xanh duong', opacity: 0.5, left: 50, top: 40, right: 150, bottom: 120, imageData: mau(100, 80, 0, 0, 255),
          mask: { left: 50, top: 40, right: 100, bottom: 120, defaultColor: 0, imageData: mau(50, 80, 255, 255, 255) } },
        { name: 'Nhom', opened: true, opacity: 0.5, children: [
          { name: 'Xanh la', blendMode: 'multiply', left: 100, top: 50, right: 200, bottom: 150, imageData: mau(100, 100, 0, 255, 0) }] },
        { name: 'Vang bi an', hidden: true, left: 0, top: 0, right: 300, bottom: 200, imageData: mau(300, 200, 255, 255, 0) },
      ],
    };
    const psdBytes = new Uint8Array(agPsd.writePsd(psd, { generateThumbnail: false }));
    return {
      pdf3: b64(await pdf(3, [595.28, 841.89], 'Trang')), pdf2: b64(await pdf(2, [419.53, 595.28], 'Phu luc')),
      dau: b64(await bytes(c, 'image/png')), anh: b64(await bytes(a, 'image/jpeg', 0.92)), psd: b64(psdBytes),
    };
  });
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1500, height: 900 }, acceptDownloads: true });
  const page = await ctx.newPage();
  page.on('pageerror', e => loiTrang.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') loiTrang.push('console: ' + m.text()); });
  await page.goto('file://' + path.join(GOC, 'SuaAnh.html'));
  await page.waitForFunction(() => window.SuaAnh && document.querySelector('#hop-cong-cu button'));
  await page.evaluate(() => { SuaAnh.luuKieuTai = true; });
  const A = (fn, arg) => page.evaluate(fn, arg);
  const cho = ms => page.waitForTimeout(ms);
  const choXong = async () => { await page.waitForFunction(() => document.querySelector('#ban-rong').hidden); await cho(120); };
  async function taiVe(lam) { const [d] = await Promise.all([page.waitForEvent('download'), lam()]); const f = path.join(RA, d.suggestedFilename()); await d.saveAs(f); await choXong(); return f; }
  const nutHop = ten => page.locator('#nen-hop-thoai button', { hasText: ten }).last();
  async function chonFileQua(lam, files) { const [fc] = await Promise.all([page.waitForEvent('filechooser'), lam()]); await fc.setFiles(files); }
  async function moFile(f) {
    await chonFileQua(() => page.keyboard.press('Control+o'), f); await cho(250);
    const n = page.locator('#nen-hop-thoai button', { hasText: 'Vẫn mở file mới' }); if (await n.count()) await n.click();
    await choXong();
  }
  async function menu(ten, muc) {
    await page.locator('#menu .muc-menu > button', { hasText: new RegExp('^' + ten + '$') }).click();
    return page.locator('.muc-menu.mo .bang-menu button', { hasText: muc }).first();
  }
  async function lenh(ten, muc) { await (await menu(ten, muc)).click(); await cho(200); }
  const mh = (x, y) => A(([x, y]) => { const S = SuaAnh.S, r = document.querySelector('#khung-phu').getBoundingClientRect(); return [r.left + x * S.zoom + S.panX, r.top + y * S.zoom + S.panY]; }, [x, y]);
  async function keo(x0, y0, x1, y1) { const a = await mh(x0, y0), b = await mh(x1, y1); await page.mouse.move(a[0], a[1]); await page.mouse.down(); await page.mouse.move((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, { steps: 4 }); await page.mouse.move(b[0], b[1], { steps: 4 }); await page.mouse.up(); await cho(120); }
  const tt = () => A(() => { const S = SuaAnh.S, d = S.doc; return { n: d.pages.length, i: S.pageIndex, kind: d.kind, trang: d.pages.map(p => ({ src: p.src, ng: p.nguon ? p.nguon.ten : null, rot: p.rot, w: p.w, h: p.h, bm: p.baseModified, loaded: p.loaded, lop: p.layers.map(l => (l.isBase ? '#' : '') + l.name) })) }; });
  // dán con dấu (file PNG) thành lớp rồi kéo tới (x,y)
  async function chenDau(x, y) {
    await chonFileQua(async () => (await menu('Tệp', 'Chèn ảnh thành lớp mới')).click(), F.dau); await cho(400);
    const L = await A(() => { const S = SuaAnh.S, p = S.doc.pages[S.pageIndex], l = p.layers[p.layers.length - 1]; return { cx: l.cx, cy: l.cy }; });
    await keo(L.cx, L.cy, x, y);
  }
  // mở file PDF đã xuất bằng pdf-lib + pdf.js ngay trong trang: khổ trang, góc xoay, chữ, vị trí điểm đỏ
  const soiPdf = f => A(async (b64) => {
    const u = Uint8Array.from(atob(b64), c => c.charCodeAt(0)), d = await PDFLib.PDFDocument.load(u), js = await SuaAnh.docPdfThu(u), ra = [];
    let soAnh = 0;
    d.context.enumerateIndirectObjects().forEach(([, o]) => { const dict = o && o.dict; if (dict && String(dict.get(PDFLib.PDFName.of('Subtype'))) === '/Image' && !dict.get(PDFLib.PDFName.of('ImageMask'))) soAnh++; });
    for (let i = 0; i < js.numPages; i++) {
      const p = d.getPage(i), m = p.getMediaBox(), pg = await js.getPage(i + 1), vp = pg.getViewport({ scale: 2 });
      const c = document.createElement('canvas'); c.width = Math.round(vp.width); c.height = Math.round(vp.height); const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
      await pg.render({ canvasContext: x, viewport: vp }).promise;
      const dd = x.getImageData(0, 0, c.width, c.height).data; let n = 0, sx = 0, sy = 0, x0 = 1e9, x1 = -1;
      for (let yy = 0, k = 0; yy < c.height; yy++) for (let xx = 0; xx < c.width; xx++, k += 4) if (dd[k] > 150 && dd[k + 1] < 110 && dd[k + 2] < 110) { n++; sx += xx; sy += yy; if (xx < x0) x0 = xx; if (xx > x1) x1 = xx; }
      ra.push({ w: +m.width.toFixed(1), h: +m.height.toFixed(1), rot: p.getRotation().angle, chu: (await pg.getTextContent()).items.map(t => t.str).join(' '), vw: c.width, vh: c.height, nDo: n, doX: n ? sx / n / 2 : null, doY: n ? sy / n / 2 : null, doX0: x0 / 2, doX1: x1 / 2 });
    }
    return { n: js.numPages, soAnh, trang: ra };
  }, fs.readFileSync(f).toString('base64'));

  const dl = await taoDuLieu(page), F = {};
  for (const [k, ten] of [['pdf3', 'ba-trang.pdf'], ['pdf2', 'phu-luc.pdf'], ['dau', 'con-dau.png'], ['anh', 'anh.jpg'], ['psd', 'mau.psd']]) { F[k] = path.join(RA, ten); fs.writeFileSync(F[k], Buffer.from(dl[k], 'base64')); }
  let t, f, s;

  console.log('1. Xoay trang PDF không mất chất lượng');
  await moFile(F.pdf3);
  await chenDau(400, 500);
  await lenh('Trang', 'Xoay trang này sang phải 90°'); await choXong();
  t = await tt(); s = await A(() => { const p = SuaAnh.S.doc.pages[0], l = p.layers[1]; return { cx: l.cx, cy: l.cy, rot: l.rot }; });
  kiem(t.trang[0].rot === 90 && t.trang[0].w > t.trang[0].h && !t.trang[0].bm && t.trang[0].lop.length === 2, 'trang 1 xoay ngang, nội dung gốc chưa bị đụng tới', t.trang[0]);
  kiem(gan(s.cx, 2339 - 500, 3) && gan(s.cy, 400, 3) && gan(s.rot, Math.PI / 2, 1e-6), 'con dấu xoay theo trang đúng vị trí', s);
  f = await taiVe(() => page.click('#nut-luu'));
  t = await soiPdf(f);
  kiem(t.n === 3 && t.trang[0].rot === 90 && t.trang[0].w === 595.3 && t.trang[0].h === 841.9, 'file xuất: trang 1 ghi góc xoay 90°, khổ giấy gốc giữ nguyên', t.trang[0]);
  kiem(/Trang 1/.test(t.trang[0].chu) && /Trang 3/.test(t.trang[2].chu), 'chữ gốc vẫn là chữ thật sau khi xoay');
  kiem(t.trang[0].nDo > 1500 && gan(t.trang[0].doX, (2339 - 500) / 200 * 72, 1.5) && gan(t.trang[0].doY, 400 / 200 * 72, 1.5), 'trong file xuất, con dấu nằm đúng chỗ trên trang đã xoay', t.trang[0]);
  await page.keyboard.press('Control+z'); await choXong();
  t = await tt(); s = await A(() => { const l = SuaAnh.S.doc.pages[0].layers[1]; return { cx: l.cx, cy: l.cy }; });
  kiem(t.trang[0].rot === 0 && t.trang[0].w < t.trang[0].h && gan(s.cx, 400, 3) && gan(s.cy, 500, 3), 'hoàn tác xoay: trang và con dấu về như cũ', { t: t.trang[0], s });
  await page.keyboard.press('Control+y'); await choXong();

  console.log('2. Xóa, đổi thứ tự, chèn, tách trang');
  await lenh('Trang', 'Xóa trang…');
  await page.locator('#nen-hop-thoai input[type=text]').fill('2'); await nutHop('Xóa').click(); await choXong();
  t = await tt();
  kiem(t.n === 2 && t.trang.map(p => p.src).join() === '0,2', 'xóa trang 2: còn trang 1 và 3', t.trang.map(p => p.src));
  await page.keyboard.press('Control+z'); await choXong(); t = await tt();
  kiem(t.n === 3 && t.trang.map(p => p.src).join() === '0,1,2', 'hoàn tác: đủ lại 3 trang đúng thứ tự', t.trang.map(p => p.src));
  await page.keyboard.press('Control+y'); await choXong();
  await page.click('#dai-trang .o-trang >> nth=0'); await choXong();
  await lenh('Trang', 'Đưa trang này ra sau'); await choXong(); t = await tt();
  kiem(t.trang.map(p => p.src).join() === '2,0' && t.i === 1, 'đưa trang 1 ra sau trang 3', { src: t.trang.map(p => p.src), i: t.i });
  await chonFileQua(async () => (await menu('Trang', 'Chèn trang từ file PDF / ảnh khác')).click(), [F.pdf2, F.anh]); await choXong(); await cho(300);
  t = await tt();
  kiem(t.n === 5 && t.trang.map(p => p.ng || 'anh').join() === 'ba-trang.pdf,ba-trang.pdf,phu-luc.pdf,phu-luc.pdf,anh' && t.kind === 'pdf', 'chèn 2 trang PDF + 1 trang ảnh vào sau trang đang xem', t.trang.map(p => p.ng));
  f = await taiVe(() => page.click('#nut-luu'));
  s = await soiPdf(f);
  kiem(s.n === 5 && /Trang 3/.test(s.trang[0].chu) && /Trang 1/.test(s.trang[1].chu) && /Phu luc 1/.test(s.trang[2].chu) && /Phu luc 2/.test(s.trang[3].chu), 'file xuất đủ 5 trang đúng thứ tự, chữ của cả hai file gốc vẫn là chữ thật', s.trang.map(p => p.chu));
  kiem(s.trang[1].rot === 90 && s.trang[2].w === 419.5 && s.trang[2].h === 595.3 && s.trang[1].nDo > 1500, 'trang xoay, khổ A5 của file chèn và con dấu đều giữ đúng', s.trang.map(p => [p.w, p.h, p.rot]));
  kiem(gan(s.trang[4].w / s.trang[4].h, 800 / 600, 0.01), 'trang ảnh chèn vào giữ đúng tỉ lệ ảnh', [s.trang[4].w, s.trang[4].h]);
  await lenh('Trang', 'Tách trang ra file PDF riêng');
  await page.locator('#nen-hop-thoai input[type=text]').fill('3-4');
  f = await taiVe(() => nutHop('Tách và lưu').click());
  s = await soiPdf(f);
  kiem(s.n === 2 && /Phu luc 1/.test(s.trang[0].chu) && /Phu luc 2/.test(s.trang[1].chu) && /_trang-3-4_da-sua\.pdf$/.test(f), 'tách trang 3-4 ra file riêng', path.basename(f));
  t = await tt(); kiem(t.n === 5, 'tài liệu đang mở vẫn đủ 5 trang sau khi tách');

  console.log('3. Dán một lớp lên nhiều trang');
  await moFile(F.pdf3);
  await chenDau(1300, 2000);
  await lenh('Trang', 'Dán lớp đang chọn lên nhiều trang'); await nutHop('Dán').click(); await cho(300);
  t = await tt();
  kiem(t.trang.every(p => p.lop.filter(n => n[0] !== '#').length === 1) && !t.trang[1].loaded && !t.trang[2].loaded, 'cả 3 trang đều có con dấu, trang chưa mở không phải dựng ảnh', t.trang.map(p => p.lop));
  f = await taiVe(() => page.click('#nut-luu'));
  s = await soiPdf(f);
  kiem(s.trang.every(p => p.nDo > 1500 && gan(p.doX, 1300 / 200 * 72, 1.5) && gan(p.doY, 2000 / 200 * 72, 1.5)), 'file xuất: con dấu ở đúng một chỗ trên cả 3 trang', s.trang.map(p => [p.doX, p.doY]));
  kiem(s.soAnh <= 2, 'hình con dấu chỉ nhúng một lần trong file (không phình theo số trang)', s.soAnh);
  await page.click('#dai-trang .o-trang >> nth=1'); await choXong(); t = await tt();
  kiem(t.trang[1].loaded && t.trang[1].lop.length === 2 && t.trang[1].lop[0][0] === '#', 'mở trang 2: con dấu đã dán vẫn nằm trên trang gốc', t.trang[1].lop);
  await page.click('#dai-trang .o-trang >> nth=0'); await choXong();
  await page.keyboard.press('Control+z'); await choXong(); t = await tt();
  kiem(t.trang[0].lop.length === 2 && t.trang[1].lop.filter(n => n[0] !== '#').length === 0 && t.trang[2].lop.filter(n => n[0] !== '#').length === 0, 'một lần hoàn tác gỡ con dấu khỏi các trang đã dán', t.trang.map(p => p.lop));

  console.log('4. Dấu giáp lai');
  await A(() => { const p = SuaAnh.S.doc.pages[0]; SuaAnh.setActive(p.layers[p.layers.length - 1].id); });
  const dauGoc = await A(() => { const l = SuaAnh.S.doc.pages[0].layers[1]; return { w: l.canvas.width * l.sx, h: l.canvas.height * l.sy }; });
  await lenh('Trang', 'Đóng dấu giáp lai bằng lớp đang chọn'); await nutHop('Đóng dấu').click(); await cho(300);
  t = await A(() => SuaAnh.S.doc.pages.map(p => { const ls = p.layers.filter(l => !l.isBase); return { n: ls.length, ten: ls.map(l => l.name), w: ls[0] ? ls[0].canvas.width * ls[0].sx : 0, phai: ls[0] ? ls[0].cx + ls[0].canvas.width * ls[0].sx / 2 : 0, cy: ls[0] ? ls[0].cy : 0, pw: p.w, ph: p.h }; }));
  kiem(t.every(p => p.n === 1 && /^Giáp lai/.test(p.ten[0])), 'mỗi trang có đúng một dải dấu, hình dấu nguyên đã bỏ khỏi trang 1', t.map(p => p.ten));
  kiem(t.every(p => gan(p.phai, p.pw, 0.5) && gan(p.cy, p.ph / 2, 1)), 'các dải áp sát mép phải, ở giữa chiều cao trang', t.map(p => [p.phai, p.cy]));
  kiem(gan(t.reduce((a, p) => a + p.w, 0), dauGoc.w, 12) && t.every(p => gan(p.w, dauGoc.w / 3, 6)), 'ba dải chia đều và ghép lại vừa bằng bề rộng con dấu', { dai: t.map(p => p.w), dau: dauGoc.w });
  s = await A(async () => {   // ghép 3 dải lại rồi so với hình con dấu gốc
    const ls = SuaAnh.S.doc.pages.map(p => p.layers.filter(l => !l.isBase)[0].canvas), W = ls.reduce((a, c) => a + c.width, 0), H = ls[0].height;
    const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'); let o = 0; ls.forEach(l => { x.drawImage(l, o, 0); o += l.width; });
    const d = x.getImageData(0, 0, W, H).data; let n = 0, sx = 0, sy = 0; for (let yy = 0, k = 0; yy < H; yy++) for (let xx = 0; xx < W; xx++, k += 4) if (d[k + 3] > 128) { n++; sx += xx; sy += yy; }
    return { W, H, n, cx: sx / n, cy: sy / n };
  });
  kiem(gan(s.cx, s.W / 2, 2) && gan(s.cy, s.H / 2, 2) && s.n > 3000, 'ghép các dải lại ra đúng hình con dấu tròn', s);
  f = await taiVe(() => page.click('#nut-luu'));
  s = await soiPdf(f);
  kiem(s.trang.every(p => p.nDo > 400 && p.doX1 >= 594 && p.doX0 > 595.28 - dauGoc.w / 200 * 72 / 3 - 3), 'file xuất: trên mỗi trang, mực đỏ chỉ nằm trong dải sát mép phải', s.trang.map(p => [p.doX0, p.doX1]));
  await page.screenshot({ path: path.join(RA, 'man-hinh-4-giap-lai.png') });

  console.log('5. Lưu và mở lại bản đang sửa (giữ các lớp)');
  // thêm chữ ở trang 2, vẽ lên trang gốc ở trang 3, xoay trang 1
  await page.click('#dai-trang .o-trang >> nth=1'); await choXong();
  await page.keyboard.press('t'); { const a = await mh(300, 600); await page.mouse.click(a[0], a[1]); } await cho(250);
  await page.keyboard.type('Chữ thử lưu lại'); await cho(150); await page.keyboard.press('Escape');
  await page.click('#dai-trang .o-trang >> nth=2'); await choXong();
  await A(() => SuaAnh.setActive(SuaAnh.S.doc.pages[2].layers[0].id));
  await page.keyboard.press('b'); await keo(200, 1500, 900, 1500); await page.keyboard.press('v');
  await page.click('#dai-trang .o-trang >> nth=0'); await choXong();
  await lenh('Trang', 'Xoay trang này sang phải 90°'); await choXong();
  const chup = () => A(async () => {
    const S = SuaAnh.S, d = S.doc, ra = [];
    for (let i = 0; i < d.pages.length; i++) {
      const p = d.pages[i], coSan = p.loaded; if (!coSan) await SuaAnh.taiTrang(d, i);
      const c = SuaAnh.flatten(p, '#ffffff', 160 / p.w);
      ra.push({ w: p.w, h: p.h, rot: p.rot, bm: p.baseModified, lop: p.layers.map(l => (l.isBase ? '#' : '') + l.name + ':' + l.kind + ':' + l.blend + ':' + l.opacity), d: Array.from(c.getContext('2d').getImageData(0, 0, c.width, c.height).data) });
      if (!coSan) { p.layers = p.layers.filter(l => !l.isBase); p.loaded = false; }
    }
    return ra;
  });
  const truoc = await chup();
  f = await taiVe(() => page.keyboard.press('Control+Shift+S'));
  s = fs.readFileSync(f);
  kiem(/ba-trang\.suaanh$/.test(f) && s.slice(0, 6).toString() === 'SUAANH', 'lưu ra file .suaanh', path.basename(f) + ' ' + s.length);
  await moFile(F.anh);                                  // mở file khác rồi mở lại bản đã lưu
  await moFile(f);
  const sau = await chup();
  kiem(sau.length === 3 && sau.every((p, i) => p.w === truoc[i].w && p.h === truoc[i].h && p.rot === truoc[i].rot && p.bm === truoc[i].bm), 'mở lại: đủ trang, đúng cỡ, góc xoay, trạng thái', sau.map(p => [p.w, p.h, p.rot, p.bm]));
  kiem(JSON.stringify(sau.map(p => p.lop)) === JSON.stringify(truoc.map(p => p.lop)), 'mở lại: đủ các lớp với tên, loại, hòa trộn, độ rõ như cũ', sau.map(p => p.lop));
  t = sau.map((p, i) => { let m = 0; for (let k = 0; k < p.d.length; k++) m += Math.abs(p.d[k] - truoc[i].d[k]); return +(m / p.d.length).toFixed(3); });
  kiem(t.every(v => v < 0.6), 'mở lại: hình từng trang giống hệt lúc lưu', t);
  await page.click('#dai-trang .o-trang >> nth=1'); await choXong();
  t = await A(() => { const p = SuaAnh.S.doc.pages[1], l = p.layers.find(x => x.kind === 'text'); if (l) SuaAnh.setActive(l.id); return l ? l.text.content : null; });
  kiem(t === 'Chữ thử lưu lại', 'lớp chữ mở lại vẫn là chữ, sửa nội dung được', t);
  f = await taiVe(() => page.click('#nut-luu'));
  s = await soiPdf(f);
  kiem(s.n === 3 && s.trang[0].rot === 90 && /Trang 1/.test(s.trang[0].chu) && /Trang 2/.test(s.trang[1].chu) && s.trang[2].chu === '', 'xuất PDF từ bản mở lại: trang còn nguyên giữ chữ thật, trang đã vẽ thành ảnh', s.trang.map(p => [p.rot, p.chu]));

  console.log('6. Mở file PSD');
  await moFile(F.psd);
  t = await A(() => { const S = SuaAnh.S, p = S.doc.pages[0]; return { w: p.w, h: p.h, dpi: p.scale * 72, kind: S.doc.kind, lop: p.layers.map(l => ({ ten: l.name, vis: l.visible, op: l.opacity, bl: l.blend, x: l.cx - l.canvas.width / 2, y: l.cy - l.canvas.height / 2, w: l.canvas.width, h: l.canvas.height, kh: l.locked })) }; });
  kiem(t.w === 300 && t.h === 200 && gan(t.dpi, 300, 0.01), 'đúng kích thước 300×200 và 300 dpi', t);
  kiem(t.lop.map(l => l.ten).join() === 'Nen do,Xanh duong,Xanh la,Vang bi an', 'đủ 4 lớp, đúng thứ tự từ dưới lên', t.lop.map(l => l.ten));
  kiem(t.lop[3].vis === false && t.lop[0].vis && t.lop[0].kh, 'lớp bị ẩn vẫn ẩn; lớp nền được khóa vị trí', t.lop.map(l => [l.vis, l.kh]));
  kiem(gan(t.lop[1].op, 0.5, 0.01) && gan(t.lop[2].op, 0.5, 0.01) && t.lop[2].bl === 'multiply', 'độ rõ của lớp và của nhóm, kiểu hòa trộn "nhân" được giữ', t.lop.map(l => [l.op, l.bl]));
  kiem(t.lop[1].x === 50 && t.lop[1].y === 40 && t.lop[2].x === 100 && t.lop[2].y === 50, 'vị trí các lớp đúng', t.lop.map(l => [l.x, l.y]));
  s = await A(() => { const c = SuaAnh.flatten(SuaAnh.S.doc.pages[0], null).getContext('2d'); return [[20, 20], [60, 60], [120, 45], [120, 100], [250, 20]].map(q => Array.from(c.getImageData(q[0], q[1], 1, 1).data)); });
  const ganMau = (a, b) => a.every((v, i) => Math.abs(v - b[i]) <= 3);
  kiem(ganMau(s[0], [255, 0, 0, 255]) && ganMau(s[4], [255, 0, 0, 255]), 'nền đỏ đúng màu', s);
  kiem(ganMau(s[1], [128, 0, 128, 255]), 'lớp xanh dương 50% phủ lên nền ra tím', s[1]);
  kiem(ganMau(s[2], [255, 0, 0, 255]) && ganMau(s[3], [128, 0, 0, 255]), 'mặt nạ lớp che đúng nửa phải; lớp "nhân" trong nhóm 50% ra đỏ sẫm', [s[2], s[3]]);
  await page.screenshot({ path: path.join(RA, 'man-hinh-5-psd.png') });

  console.log('7. Lỗi trong trang');
  kiem(loiTrang.length === 0, 'không có lỗi JavaScript nào trong suốt quá trình thử', loiTrang.slice(0, 5));
  await browser.close();
  console.log('\nKết quả: ' + dat + ' đạt, ' + hong + ' hỏng. File thử ở: ' + RA);
  process.exit(hong ? 1 : 0);
})().catch(e => { console.error('Kiểm thử dừng giữa chừng:', e); process.exit(2); });
