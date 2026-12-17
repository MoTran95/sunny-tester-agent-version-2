"""Fake app for self-testing the automation library: login form, HttpOnly session cookie, /api/me, sign-out.

Runs only on localhost with fake accounts; never touches the real system under test.
"""
import json
import socket
import threading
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

# Form đăng nhập hiện sẵn; trang tự hỏi /api/me, nghe "chưa đăng nhập" thì 300 ms sau dọn ô mật khẩu (như nhiều trang thật).
# ?always: dọn ô mật khẩu mỗi lần có chữ gõ vào (để thử nhánh thư viện dừng, không gửi).
RESET_PAGE = """<!doctype html><meta charset=utf-8><title>Reset</title>
<form id=f><label>Tên đăng nhập *<input name=u></label><label>Mật khẩu *<input type=password name=p id=p></label><button type=submit>Đăng nhập</button></form>
<script>
const f = document.getElementById('f'), p = document.getElementById('p');
if (location.search.includes('always')) p.addEventListener('input', () => { p.value = ''; });
fetch('/api/me').then(r => { if (r.status !== 200) setTimeout(() => { p.value = ''; }, 300); });
f.onsubmit = async (e) => { e.preventDefault(); if (!p.value) return;
  const r = await fetch('/api/auth/sign-in', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({employeeId: f.u.value, password: p.value})});
  if (r.status === 200) location.href = '/'; };
</script>"""

FRAME_PAGE = """<!doctype html><meta charset=utf-8><label>Số thẻ thử <input id=c></label><button id=pay>Thanh toán</button><p id=r></p>
<script>document.getElementById('pay').onclick = () => document.getElementById('r').textContent = 'Đã nhận ' + document.getElementById('c').value.length + ' số';</script>"""


class Handler(BaseHTTPRequestHandler):
    sessions = set()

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
        if self.path == "/api/me":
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
            data = json.loads(body or b"{}")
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
