"""Fake app for self-testing the automation library: login form, HttpOnly session cookie, /api/me, sign-out.

Runs only on localhost with fake accounts; never touches the real system under test.
"""
import base64
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ACCOUNTS = {"P1": "fake-pass-1", "P2": "fake-pass-2"}

PAGE = """<!doctype html><meta charset=utf-8><title>Fake</title><div id=app>Đang tải…</div>
<script>
async function load(){
  await new Promise(r => setTimeout(r, 800));
  const me = await fetch('/api/me');
  const app = document.getElementById('app');
  if (me.status === 200) {
    const d = await me.json();
    app.innerHTML = '<header>Fake | Danh sách việc | ' + d.employeeId + ' · Chuyên viên giả · DEFAULT | <button id=out>Đăng xuất</button></header><main><h1>Danh sách việc</h1></main>';
    document.getElementById('out').onclick = async () => { await fetch('/api/auth/sign-out', {method: 'POST'}); location.reload(); };
  } else {
    app.innerHTML = '<form id=f><label>Tên đăng nhập *<input name=u></label><label>Mật khẩu *<input type=password name=p></label><button type=submit>Đăng nhập</button></form>';
    document.getElementById('f').onsubmit = async (e) => { e.preventDefault();
      const r = await fetch('/api/auth/sign-in', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({employeeId: f.u.value, password: f.p.value})});
      if (r.status === 200) location.reload(); };
  }
}
load();
</script>"""


# Trang thử cho hàm web/api dùng chung (web.py, api.py): form, ô chọn, ô đánh dấu, bảng, thông báo, hộp thoại.
FORM_PAGE = """<!doctype html><meta charset=utf-8><title>Form</title>
<h1>Đơn thử</h1>
<div id=demo style="border:1px solid #999;padding:4px">Mật khẩu mẫu: fake-demo</div>
<form id=f novalidate>
  <label for=em>Email</label><input id=em type=email aria-describedby=em-err><span id=em-err class=error></span>
  <input placeholder="Tìm kiếm" id=q>
  <label>Thành phố <select id=city><option value="">--</option><option value=hn>Hà Nội</option><option value=hue>Huế</option></select></label>
  <label><input type=checkbox id=agree> Đồng ý điều khoản</label>
  <label>Mật khẩu <input type=password id=pw></label>
  <button type=button id=save>Lưu</button>
  <button type=button id=del>Xóa</button>
  <button type=button disabled>Đặt hàng</button>
  <button type=button style="display:none">Lưu</button>
</form>
<div role=status id=msg></div>
<p id=loading>Đang tải…</p>
<table><thead><tr><th>Mã đơn</th><th>Trạng thái</th></tr></thead><tbody><tr><td>DH-1</td><td>Mới</td></tr><tr><td>DH-2</td><td>Đã giao</td></tr></tbody></table>
<script>
setTimeout(() => document.getElementById('loading').remove(), 600);
document.getElementById('save').onclick = async () => {
  const em = document.getElementById('em'), err = document.getElementById('em-err');
  if (!em.value) { err.textContent = 'Nhập email.'; return; }
  err.textContent = '';
  const r = await fetch('/api/echo', {method: 'POST', headers: {'content-type': 'application/json'},
    body: JSON.stringify({email: em.value, city: document.getElementById('city').value, agree: document.getElementById('agree').checked})});
  const d = await r.json();
  document.getElementById('msg').textContent = 'Đã lưu ' + d.email + ' · ' + d.city;
};
document.getElementById('del').onclick = () => { if (confirm('Bạn chắc chắn muốn xóa?')) document.getElementById('msg').textContent = 'Đã xóa'; };
</script>"""


# Trang thử các thành phần web thường gặp: bảng có sắp xếp, phân trang, tìm kiếm, thao tác trên dòng; thẻ; menu; gợi ý khi gõ;
# ô ngày; hộp thoại trong trang; toast chớp nhanh; tải tệp; tab mới; iframe; chú thích khi rê chuột; cuộn tải thêm.
PRODUCTS = [{"id": i + 1, "name": n, "price": p, "createdAt": f"2026-12-{10 + i:02d}T08:00:00Z"} for i, (n, p) in enumerate(
    [("Bút bi", 5000), ("Vở kẻ ngang", 12000), ("Áo thun", 150000), ("Áo khoác", 450000), ("Balo", 320000), ("Thước kẻ", 8000), ("Áo mưa", 60000)])]

LAB_PAGE = """<!doctype html><meta charset=utf-8><title>Lab</title>
<style>#feed div{height:200px}</style>
<h1>Phòng thử</h1>
<nav aria-label="Menu chính"><button id=menu aria-haspopup=menu>Tài khoản</button>
  <div role=menu id=m hidden><div role=menuitem tabindex=0>Hồ sơ</div><div role=menuitem tabindex=0>Cài đặt</div></div></nav>
<div role=status id=st></div>
<label>Tìm sản phẩm <input type=search id=s></label>
<label>Ngày giao <input type=date id=d></label>
<label for=ac>Thành phố gợi ý</label><input id=ac role=combobox aria-controls=lb autocomplete=off><ul role=listbox id=lb hidden></ul>
<table aria-label="Sản phẩm"><thead><tr><th role=columnheader><button id=sortname>Tên</button></th><th>Giá</th><th>Thao tác</th></tr></thead><tbody id=tb></tbody></table>
<nav aria-label="Phân trang"><button id=prev>Trước</button> <span id=pg></span> <button id=next>Tiếp</button></nav>
<ul aria-label="Thẻ"><li>Thẻ A <button>Xem</button></li><li>Thẻ B <button>Xem</button></li></ul>
<div role=tablist aria-label="Chi tiết"><button role=tab id=t1 aria-selected=true>Mô tả</button><button role=tab id=t2 aria-selected=false>Đánh giá</button></div>
<div id=p1>Hàng mẫu để thử.</div><div id=p2 hidden><label>Viết đánh giá <textarea id=rv></textarea></label></div>
<details><summary>Bộ lọc nâng cao</summary><label>Giá tối đa <input type=number id=gmax></label></details>
<button id=open>Mở hộp thoại</button>
<div role=dialog aria-label="Xác nhận đơn" id=dlg hidden><p>Bạn muốn đặt đơn?</p><button id=ok>Đồng ý</button><button id=no>Hủy</button></div>
<button id=toast>Báo nhanh</button><div id=toasts></div>
<a href="/api/export.csv" download>Tải CSV</a> <a href="/form" target=_blank>Mở tab đơn</a>
<p style="position:relative"><button id=tip>Gợi ý</button><span role=tooltip id=tt hidden style="position:absolute;left:80px">Giá đã gồm thuế</span></p>
<p><iframe src="/frame" title="Khung thanh toán" style="height:120px;display:block"></iframe></p>
<div id=feed></div>
<script>
const st = t => document.getElementById('st').textContent = t;
let page = 1, sort = 'id', q = '';
async function load() {
  const r = await fetch(`/api/products?page=${page}&size=3&sort=${sort}&q=${encodeURIComponent(q)}`);
  const d = await r.json();
  const tb = document.getElementById('tb'); tb.innerHTML = '';
  d.items.forEach(p => { const tr = document.createElement('tr');
    tr.innerHTML = `<td>${p.name}</td><td>${p.price.toLocaleString('vi-VN')} ₫</td><td><button>Chọn</button></td>`;
    tr.querySelector('button').onclick = () => st('Đã chọn ' + p.name); tb.appendChild(tr); });
  document.getElementById('pg').textContent = 'Trang ' + page;
  document.getElementById('next').disabled = page * 3 >= d.total;
  document.getElementById('prev').disabled = page === 1;
}
document.getElementById('next').onclick = () => { page++; load(); };
document.getElementById('prev').onclick = () => { page--; load(); };
document.getElementById('sortname').onclick = () => { sort = sort === 'name' ? '-name' : 'name'; page = 1; load(); };
document.getElementById('s').onkeydown = e => { if (e.key === 'Enter') { q = e.target.value; page = 1; load(); } };
document.getElementById('menu').onclick = () => { document.getElementById('m').hidden = !document.getElementById('m').hidden; };
document.querySelectorAll('[role=menuitem]').forEach(i => i.onclick = () => { st('Mở ' + i.textContent); document.getElementById('m').hidden = true; });
const cities = ['Hà Nội', 'Hải Phòng', 'Huế'];
document.getElementById('ac').oninput = e => { const lb = document.getElementById('lb'); lb.innerHTML = '';
  cities.filter(c => c.toLowerCase().startsWith(e.target.value.toLowerCase())).forEach(c => { const li = document.createElement('li');
    li.setAttribute('role', 'option'); li.textContent = c; li.onclick = () => { e.target.value = c; lb.hidden = true; }; lb.appendChild(li); });
  lb.hidden = !lb.children.length; };
const dlg = document.getElementById('dlg');
document.getElementById('open').onclick = () => { dlg.hidden = false; };
document.getElementById('ok').onclick = () => { dlg.hidden = true; st('Đã đặt đơn'); };
document.getElementById('no').onclick = () => { dlg.hidden = true; };
document.addEventListener('keydown', e => { if (e.key === 'Escape') dlg.hidden = true; });
document.getElementById('toast').onclick = () => { const t = document.createElement('div'); t.className = 'toast'; t.textContent = 'Đã gửi yêu cầu';
  document.getElementById('toasts').appendChild(t); setTimeout(() => t.remove(), 300); };
const tip = document.getElementById('tip');
tip.onmouseenter = () => document.getElementById('tt').hidden = false; tip.onmouseleave = () => document.getElementById('tt').hidden = true;
let fed = 0; const feed = document.getElementById('feed');
const more = () => { for (let i = 0; i < 5 && fed < 15; i++) { const d = document.createElement('div'); d.className = 'item'; d.textContent = 'Bài ' + (++fed); feed.appendChild(d); } };
more(); window.onscroll = () => { if (innerHeight + scrollY >= document.documentElement.scrollHeight - 5) setTimeout(more, 200); };
document.getElementById('t2').onclick = () => { document.getElementById('t1').setAttribute('aria-selected', 'false');
  document.getElementById('t2').setAttribute('aria-selected', 'true'); document.getElementById('p1').hidden = true;
  document.getElementById('p2').hidden = false; fetch('/api/products/1'); };
load();
</script>"""

# Form đăng nhập hiện sẵn; trang tự hỏi /api/me (trả lời chậm), đọc thân trả lời, nghe "chưa đăng nhập" thì dọn ô mật khẩu
# (giống trang staging). Script đợi trang khởi động xong mới gõ nên không bị xóa.
# Thư viện chỉ gõ, bấm một lần và ghi lại điều thấy được; các biến thể là những điều trang có thể làm:
# ?always: dọn ô mật khẩu mỗi lần có chữ gõ vào (trang không gửi gì).
# ?plain: không tự dọn form lúc khởi động.
# ?hover1: lần đầu chuột rê lên nút, trang xóa ô mật khẩu (xóa sau khi gõ, trước khi bấm).
# ?once: lần bấm đầu trang xóa ô mật khẩu và không gửi (xóa sau cú bấm).
# ?double: mỗi lần bấm trang gửi HAI yêu cầu đăng nhập.
# ?swap: trang thêm chữ vào mật khẩu trước khi gửi: máy chủ trả 401.
# ?hash: trang mã hóa mật khẩu (base64) trước khi gửi: máy chủ giả giải mã, trả 200.
# ?trim: trang cắt khoảng trắng đầu cuối mật khẩu trước khi gửi.
# ?blank: bấm xong trang xóa ô rồi gửi bản mã hóa của ô trống.
# ?early: bấm nút thường (không submit form) gửi bằng hàm fetch giữ từ lúc tải.
# ?silent: bấm xong trang không gửi gì.
# Trang phản hồi chậm sau thao tác: kiểm quá sớm sẽ ra Đạt sai. "Lưu" đợi máy chủ trả lời chậm rồi mới báo lỗi;
# ô "Tìm" đợi ngừng gõ 400 ms (hẹn giờ) rồi mới hỏi máy chủ và lọc danh sách. ?poll: trang tự hỏi máy chủ đều đặn (không được làm script đợi mãi).
SLOW_PAGE = """<!doctype html><meta charset=utf-8><title>Chậm</title>
<h1>Trang chậm</h1><button id=save>Lưu</button><div id=msg></div>
<div id=secret-box style="position:fixed;left:400px;top:10px;width:120px;height:40px;background:#00c000">mẫu bí mật</div>
<label>Tìm <input id=q></label><ul id=list></ul>
<button id=send>Gửi</button><p id=loading>Đang tải…</p>
<script>
// Lúc mở trang: chữ "Đang tải…" chỉ hiện tới khi máy chủ trả lời (chữ chớp nhanh, cũng hiện lại khi tải lại trang)
fetch('/api/me?slow').then(r => r.json()).then(() => document.getElementById('loading').remove());
// Nút Gửi: bị vô hiệu và đổi chữ "Đang gửi…" trong lúc chờ máy chủ, rồi hiện toast "Đã gửi" chỉ 0,3 giây
document.getElementById('send').onclick = async (e) => {
  const b = e.target; b.disabled = true; b.textContent = 'Đang gửi…';
  const r = await fetch('/api/me?slow'); await r.json();
  b.disabled = false; b.textContent = 'Gửi';
  const t = document.createElement('p'); t.setAttribute('role', 'status'); t.textContent = 'Đã gửi'; document.body.append(t);
  setTimeout(() => t.remove(), 300);
};
const all = ['Bút bi', 'Vở', 'Thước'];
const show = q => { document.getElementById('list').innerHTML = all.filter(x => x.includes(q)).map(x => '<li>' + x + '</li>').join(''); };
show('');
document.getElementById('save').onclick = async () => {
  const r = await fetch('/api/me?slow'); await r.json();
  document.getElementById('msg').innerHTML = '<p role=alert>Lỗi lưu</p>';
};
let t;
document.getElementById('q').addEventListener('input', e => {
  clearTimeout(t);
  t = setTimeout(async () => { const r = await fetch('/api/me?slow'); await r.text(); show(e.target.value); }, 400);
});
if (location.search.includes('poll')) setInterval(() => fetch('/api/me'), 150);
</script>"""

RESET_PAGE = """<!doctype html><meta charset=utf-8><title>Reset</title>
<form id=f><label>Tên đăng nhập *<input name=u></label><label>Mật khẩu *<input type=password name=p id=p></label><button type=submit>Đăng nhập</button></form>
<script>
const f = document.getElementById('f'), p = document.getElementById('p');
if (location.search.includes('always')) p.addEventListener('input', () => { p.value = ''; });
if (!location.search.includes('plain')) (async () => { const r = await fetch('/api/me?slow'); await r.json(); if (r.status !== 200) p.value = ''; })();
let hovered = false;
if (location.search.includes('hover1')) f.querySelector('button').addEventListener('mouseover', () => { if (!hovered) { hovered = true; p.value = ''; } });
let clicks = 0;
const q = location.search;
const fetchEarly = window.fetch.bind(window);
const send = (pw, how) => (how === 'early' ? fetchEarly : fetch)('/api/auth/sign-in', {method: 'POST', headers: {'content-type': 'application/json'},
  body: JSON.stringify(how ? {employeeId: f.u.value, passwordB64: btoa(pw)} : {employeeId: f.u.value, password: pw})});
if (q.includes('early')) { const b = f.querySelector('button'); b.type = 'button';
  b.onclick = async () => { const r = await send(p.value, 'early'); if (r.status === 200) location.href = '/'; }; }
f.onsubmit = async (e) => { e.preventDefault(); clicks++;
  if (q.includes('hash') || q.includes('blank')) {
    if (q.includes('blank')) p.value = '';
    const r = await send(p.value, 'b64').catch(() => ({status: 0})); if (r.status === 200) location.href = '/'; return; }
  if (q.includes('silent')) return;
  if (q.includes('once') && clicks === 1) { p.value = ''; return; }
  if (!p.value) return;
  const pw = q.includes('swap') ? p.value + 'x' : q.includes('trim') ? p.value.trim() : p.value;
  if (q.includes('double')) send(pw).catch(() => {});
  const r = await send(pw).catch(() => ({status: 0}));
  if (r.status === 200) location.href = '/'; };
</script>"""

FRAME_PAGE = """<!doctype html><meta charset=utf-8><label>Số thẻ thử <input id=c></label><button id=pay>Thanh toán</button><p id=r></p>
<script>document.getElementById('pay').onclick = () => document.getElementById('r').textContent = 'Đã nhận ' + document.getElementById('c').value.length + ' số';</script>"""


class Handler(BaseHTTPRequestHandler):
    sessions = set()
    sign_in_count = 0   # số yêu cầu đăng nhập máy chủ giả đã nhận (bài tự kiểm so)

    def log_message(self, *args):
        pass

    def _send(self, status, body=b"", content_type="application/json", cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _sid(self):
        for part in self.headers.get("Cookie", "").split(";"):
            part = part.strip()
            if part.startswith("sid="):
                return part[4:]
        return None

    def do_GET(self):
        if self.path in ("/api/me", "/api/me?slow"):
            if self.path.endswith("?slow"):
                time.sleep(0.6)   # trả lời chậm: script gõ ngay khi form hiện sẽ bị trang xóa chữ (lỗi cũ trên staging)
            sid = self._sid()
            if sid in Handler.sessions:
                self._send(200, json.dumps({"employeeId": sid.split(".")[0], "role": "FAKE"}).encode())
            else:
                self._send(401, b'{"error":"auth.required"}')
        elif self.path.startswith("/api/products"):
            url = urlparse(self.path)
            parts = url.path.rstrip("/").split("/")
            if len(parts) == 4:   # /api/products/<id>
                item = next((p for p in PRODUCTS if str(p["id"]) == parts[3]), None)
                self._send(200 if item else 404, json.dumps(item or {"error": "not_found"}, ensure_ascii=False).encode("utf-8"))
                return
            qs = {k: v[0] for k, v in parse_qs(url.query).items()}
            rows = [p for p in PRODUCTS if qs.get("q", "").lower() in p["name"].lower()]
            sort = qs.get("sort", "id")
            rows.sort(key=lambda p: p[sort.lstrip("-")], reverse=sort.startswith("-"))
            page, size = int(qs.get("page", 1)), int(qs.get("size", 3))
            body = {"items": rows[(page - 1) * size: page * size], "page": page, "total": len(rows)}
            self._send(200, json.dumps(body, ensure_ascii=False).encode("utf-8"))
        elif self.path == "/api/secure":
            if self.headers.get("Authorization") == "Bearer test-token":
                self._send(200, b'{"ok":true}')
            else:
                self._send(401, b'{"error":"token.required"}')
        elif self.path == "/api/export.csv":
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="san-pham.csv"')
            self.end_headers()
            self.wfile.write("id,name\n1,Bút bi\n".encode("utf-8"))
        elif self.path.startswith("/lab"):
            self._send(200, LAB_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/slow"):
            self._send(200, SLOW_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/reset-form"):
            self._send(200, RESET_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/frame"):
            self._send(200, FRAME_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/api/items"):
            self._send(200, json.dumps({"items": [{"id": 1, "name": "Bút"}, {"id": 2, "name": "Vở"}], "total": 2}, ensure_ascii=False).encode("utf-8"))
        elif self.path.startswith("/form"):
            self._send(200, FORM_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        else:
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")

    def _write(self):
        """PUT/PATCH/DELETE giả trên /api/products/<id>: không lưu gì, chỉ trả lại để thử hàm gọi API."""
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.command == "DELETE":
            self._send(204)
        else:
            self._send(200, body or b"{}")

    do_PUT = do_PATCH = do_DELETE = _write

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/api/auth/sign-in":
            Handler.sign_in_count += 1
            data = json.loads(body or b"{}")
            if "passwordB64" in data:   # trang giả mã hóa mật khẩu trước khi gửi
                data["password"] = base64.b64decode(data["passwordB64"]).decode("utf-8")
            if ACCOUNTS.get(data.get("employeeId")) == data.get("password"):
                sid = f"{data['employeeId']}.{len(Handler.sessions)}"
                Handler.sessions.add(sid)
                self._send(200, b"{}", cookie=f"sid={sid}; HttpOnly; Path=/")
            else:
                self._send(401, b'{"error":"auth.invalidCredentials"}')
        elif self.path == "/api/echo":
            self._send(201, body or b"{}")
        elif self.path == "/api/auth/sign-out":
            Handler.sessions.discard(self._sid())
            self._send(204)
        else:
            self._send(404)


def start():
    """Start the server on a free port in a background thread. Returns (server, base_url)."""
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}"
