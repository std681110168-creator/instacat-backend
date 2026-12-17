import json
import sqlite3
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

DB_PATH = "grandpagram_pro.db"

DOCS_HTML = """<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8">
<title>GrandpaGram Pro — ระบบจัดการหลังบ้าน & API Docs</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; background: #fffbeb; color: #1c1917; margin: 0; padding: 24px; }
  .wrap { max-width: 960px; margin: auto; }
  .header { background: linear-gradient(135deg, #78350f, #b45309); color: white; padding: 24px; border-radius: 16px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
  .header h1 { margin: 0 0 6px; font-size: 24px; }
  .badge { display: inline-block; background: #16a34a; color: white; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: bold; }
  .section-title { font-size: 18px; font-weight: 800; color: #451a03; margin: 24px 0 12px; display: flex; align-items: center; justify-content: space-between; }
  .post-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; margin-bottom: 24px; }
  .post-card { background: white; border: 1px solid #fde68a; border-radius: 14px; overflow: hidden; box-shadow: 0 2px 6px rgba(0,0,0,0.04); display: flex; flex-direction: column; }
  .post-card img { width: 100%; height: 170px; object-fit: cover; background: #fef3c7; }
  .post-body { padding: 14px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; }
  .post-meta { font-size: 12px; color: #78716c; margin-bottom: 6px; }
  .post-cap { font-size: 14px; color: #1c1917; margin-bottom: 12px; line-height: 1.4; }
  .card { background: white; border: 1px solid #fde68a; border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  .method { font-weight: bold; padding: 4px 10px; border-radius: 6px; font-size: 12px; color: white; min-width: 58px; text-align: center; }
  .GET { background: #2563eb; } .POST { background: #16a34a; } .PUT { background: #d97706; } .DELETE { background: #dc2626; }
  .path { font-family: monospace; font-size: 14px; font-weight: bold; color: #1c1917; }
  .desc { color: #57534e; font-size: 13px; flex: 1; }
  button { background: #b45309; color: white; border: none; padding: 7px 14px; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 13px; }
  button:hover { background: #92400e; }
  .btn-del { background: #ef4444; width: 100%; padding: 9px; }
  .btn-del:hover { background: #b91c1c; }
  .btn-refresh { background: #0284c7; }
  pre { background: #1c1917; color: #fcd34d; padding: 16px; border-radius: 12px; overflow-x: auto; font-size: 13px; }
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div>
      <h1>👴 GrandpaGram Pro — ระบบจัดการหลังบ้าน & API Docs</h1>
      <div>Base URL: <b>http://127.0.0.1:8000</b> &nbsp; <span class="badge">SQLite Connected</span></div>
    </div>
    <button class="btn-refresh" onclick="loadPosts()">🔄 รีเฟรชรายการโพสต์</button>
  </div>

  <div class="section-title">
    <span>🗂️ จัดการบันทึกความทรงจำทั้งหมดในฐานข้อมูล (ลบโพสต์จากหลังบ้านได้ที่นี่)</span>
    <span id="post-count" style="font-size:13px; color:#78716c;"></span>
  </div>
  <div id="posts-container" class="post-grid">กำลังโหลดรายการโพสต์...</div>

  <div class="section-title"><span>🔌 ทดสอบ API Endpoints</span></div>
  <div class="card"><span class="method GET">GET</span><span class="path">/</span><span class="desc">ตรวจสอบสถานะเซิร์ฟเวอร์และฐานข้อมูล</span><button onclick="testGet('/')">Try it</button></div>
  <div class="card"><span class="method GET">GET</span><span class="path">/api/users</span><span class="desc">ดึงรายชื่อสมาชิกคุณปู่และครอบครัวทั้งหมด</span><button onclick="testGet('/api/users')">Try it</button></div>
  <div class="card"><span class="method GET">GET</span><span class="path">/api/feed</span><span class="desc">ดึงรายการเรื่องราวและภาพถ่ายทั้งหมดในฟีด</span><button onclick="testGet('/api/feed')">Try it</button></div>
  <div class="card"><span class="method DELETE">DELETE</span><span class="path">/api/feed/{id}</span><span class="desc">ลบโพสต์ตามหมายเลข ID</span><button style="background:#dc2626" onclick="promptDelete()">ทดสอบลบด้วย ID</button></div>
  <div class="card"><span class="method GET">GET</span><span class="path">/api/friends</span><span class="desc">ดึงข้อมูลรายชื่อเพื่อนวัยเก๋าและครอบครัว</span><button onclick="testGet('/api/friends')">Try it</button></div>
  <div class="card"><span class="method GET">GET</span><span class="path">/api/chats</span><span class="desc">ดึงประวัติข้อความแชท & AI ผู้ช่วยดูแลคุณปู่</span><button onclick="testGet('/api/chats')">Try it</button></div>

  <h3>ผลลัพธ์การทำงาน (Response JSON):</h3>
  <pre id="out">พร้อมทำงาน...</pre>
</div>

<script>
async function loadPosts() {
  const box = document.getElementById('posts-container');
  const res = await fetch('/api/feed');
  const data = await res.json();
  const items = data.items || [];
  document.getElementById('post-count').textContent = 'ทั้งหมด ' + items.length + ' โพสต์';
  if (items.length === 0) {
    box.innerHTML = '<div style="color:#78716c; padding:12px;">ยังไม่มีโพสต์ในฐานข้อมูล</div>';
    return;
  }
  box.innerHTML = items.map(p => `
    <div class="post-card">
      <img src="${p.imageUrl || ''}" onerror="this.style.display='none'">
      <div class="post-body">
        <div>
          <div class="post-meta"><b>ID: #${p.id}</b> • โดย <b>@${p.username}</b> • ❤️ ${p.likeCount || 0}</div>
          <div class="post-cap">${p.caption || '(ไม่มีข้อความ)'}</div>
        </div>
        <button class="btn-del" onclick="deletePost(${p.id})">🗑️ ลบโพสต์ #${p.id}</button>
      </div>
    </div>
  `).join('');
}

async function deletePost(id) {
  if (!confirm('ยืนยันการลบโพสต์หมายเลข #' + id + ' ออกจากฐานข้อมูลถาวร?')) return;
  const res = await fetch('/api/feed/' + id, { method: 'DELETE' });
  const data = await res.json();
  document.getElementById('out').textContent = JSON.stringify(data, null, 2);
  loadPosts();
}

async function promptDelete() {
  const id = prompt('กรอกหมายเลข ID ของโพสต์ที่ต้องการลบ (เช่น 1):');
  if (id) deletePost(id.trim());
}

async function testGet(url) {
  document.getElementById('out').textContent = 'กำลังโหลด ' + url + ' ...';
  const res = await fetch(url);
  const data = await res.json();
  document.getElementById('out').textContent = JSON.stringify(data, null, 2);
}

loadPosts();
</script>
</body>
</html>"""

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS useraccount (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        username TEXT UNIQUE,
        password TEXT,
        display_name TEXT,
        bio TEXT,
        website TEXT,
        avatar_url TEXT,
        happy_points INTEGER DEFAULT 1500
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS apprecord (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        collection TEXT,
        data_json TEXT
    )""")
    demos = [
        ("grandpa@grandpagram.com", "grandpa_somchai", "password123", "คุณปู่สมชาย ใจดี 👴🌱",
         "วัยเกษียณแสนสุข รดน้ำต้นไม้ จิบชาตอนเช้า และเล่าเรื่องเก่าให้หลานฟัง 🍵🌿", "grandpagram.family/somchai",
         "https://images.unsplash.com/photo-1581579438747-1dc8d17bbce4?w=300&q=80", 1500),
        ("garden@grandpagram.com", "pu_boonmee_garden", "password123", "สวนเกษตรคุณปู่บุญมี 🌳",
         "ปลูกผักสวนครัว ไม้ด่าง และเลี้ยงปลาคาร์ปหลังบ้าน 🐟🏡", "grandpagram.family/boonmee",
         "https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=300&q=80", 1500),
        ("family@grandpagram.com", "baan_khun_pu", "password123", "บันทึกบ้านคุณปู่ 🏡❤️",
         "รวมภาพความอบอุ่นของครอบครัว กิจกรรมวันหยุด และเมนูโปรดของคุณปู่ 🍲✨", "grandpagram.family/baankhunpu",
         "https://images.unsplash.com/photo-1511895426328-dc8714191300?w=300&q=80", 1500),
    ]
    for d in demos:
        c.execute("INSERT OR IGNORE INTO useraccount (email, username, password, display_name, bio, website, avatar_url, happy_points) VALUES (?,?,?,?,?,?,?,?)", d)
    conn.commit()
    conn.close()

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def do_OPTIONS(self):
        self._send(200, {})

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/")
        if path == "/docs":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(DOCS_HTML.encode("utf-8"))
            return
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        if path == "" or path == "/":
            self._send(200, {"status": "GrandpaGram Pro Backend พร้อมใช้งาน 100%!", "database": DB_PATH, "docs": "http://127.0.0.1:8000/docs"})
        elif path == "/api/users":
            rows = c.execute("SELECT id, email, username, display_name, bio, website, avatar_url, happy_points FROM useraccount").fetchall()
            items = [{"id": r[0], "email": r[1], "username": r[2], "displayName": r[3], "bio": r[4], "website": r[5], "avatarUrl": r[6], "happyPoints": r[7]} for r in rows]
            self._send(200, {"items": items})
        elif path.startswith("/api/"):
            col = path.split("/api/")[1]
            rows = c.execute("SELECT id, data_json FROM apprecord WHERE collection=? ORDER BY id DESC", (col,)).fetchall()
            items = []
            for r in rows:
                d = json.loads(r[1])
                d["id"] = r[0]
                items.append(d)
            self._send(200, {"items": items})
        else:
            self._send(404, {"detail": "Not found"})
        conn.close()

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/")
        data = self._body()
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        if path == "/api/auth/register":
            email = data.get("email", "").strip().lower()
            uname = data.get("username", "").strip().lower()
            pw = data.get("password", "")
            dname = data.get("display_name", "").strip() or uname
            if len(pw) < 6:
                conn.close()
                return self._send(400, {"detail": "รหัสผ่านต้องมีอย่างน้อย 6 ตัวอักษร"})
            if c.execute("SELECT 1 FROM useraccount WHERE email=?", (email,)).fetchone():
                conn.close()
                return self._send(400, {"detail": "อีเมลนี้ถูกใช้งานแล้ว"})
            if c.execute("SELECT 1 FROM useraccount WHERE username=?", (uname,)).fetchone():
                conn.close()
                return self._send(400, {"detail": "ชื่อผู้ใช้ (Username) นี้มีคนใช้แล้ว"})
            bio = "บันทึกความทรงจำดีๆ และเรื่องราวอบอุ่นของคุณปู่ 👴❤️"
            web = "grandpagram.family"
            ava = "https://images.unsplash.com/photo-1581579438747-1dc8d17bbce4?w=300&q=80"
            c.execute("INSERT INTO useraccount (email, username, password, display_name, bio, website, avatar_url, happy_points) VALUES (?,?,?,?,?,?,?,1500)",
                      (email, uname, pw, dname, bio, web, ava))
            conn.commit()
            uid = c.lastrowid
            conn.close()
            return self._send(200, {"message": "สมัครสมาชิกสำเร็จ!", "user": {"id": uid, "email": email, "username": uname, "displayName": dname, "bio": bio, "website": web, "avatarUrl": ava, "happyPoints": 1500}})
        elif path == "/api/auth/login":
            email = data.get("email", "").strip().lower()
            pw = data.get("password", "")
            r = c.execute("SELECT id, email, username, password, display_name, bio, website, avatar_url, happy_points FROM useraccount WHERE email=?", (email,)).fetchone()
            conn.close()
            if not r or r[3] != pw:
                return self._send(401, {"detail": "อีเมลหรือรหัสผ่านไม่ถูกต้อง"})
            return self._send(200, {"message": "เข้าสู่ระบบสำเร็จ!", "user": {"id": r[0], "email": r[1], "username": r[2], "displayName": r[4], "bio": r[5], "website": r[6], "avatarUrl": r[7], "happyPoints": r[8]}})
        elif path.startswith("/api/"):
            col = path.split("/api/")[1]
            c.execute("INSERT INTO apprecord (collection, data_json) VALUES (?, ?)", (col, json.dumps(data, ensure_ascii=False)))
            conn.commit()
            data["id"] = c.lastrowid
            conn.close()
            return self._send(200, {"message": "บันทึกสำเร็จ!", "item": data})
        conn.close()
        self._send(404, {"detail": "Not found"})

    def do_PUT(self):
        path = urlparse(self.path).path.rstrip("/")
        data = self._body()
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        if path.startswith("/api/users/"):
            uid = int(path.split("/api/users/")[1])
            r = c.execute("SELECT display_name, bio, website, avatar_url, happy_points FROM useraccount WHERE id=?", (uid,)).fetchone()
            if not r:
                conn.close()
                return self._send(404, {"detail": "ไม่พบผู้ใช้งาน"})
            c.execute("UPDATE useraccount SET display_name=?, bio=?, website=?, avatar_url=?, happy_points=? WHERE id=?",
                      (data.get("displayName", r[0]), data.get("bio", r[1]), data.get("website", r[2]), data.get("avatarUrl", r[3]), data.get("happyPoints", r[4]), uid))
            conn.commit()
            conn.close()
            return self._send(200, {"message": "อัปเดตโปรไฟล์สำเร็จ!"})
        elif path.startswith("/api/"):
            parts = path.split("/api/")[1].split("/")
            col, rid = parts[0], int(parts[1])
            c.execute("UPDATE apprecord SET data_json=? WHERE id=? AND collection=?", (json.dumps(data, ensure_ascii=False), rid, col))
            conn.commit()
            data["id"] = rid
            conn.close()
            return self._send(200, {"message": "อัปเดตสำเร็จ!", "item": data})
        conn.close()
        self._send(404, {"detail": "Not found"})

    def do_DELETE(self):
        path = urlparse(self.path).path.rstrip("/")
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        if path.startswith("/api/"):
            parts = path.split("/api/")[1].split("/")
            if len(parts) == 2 and parts[1].isdigit():
                col, rid = parts[0], int(parts[1])
                c.execute("DELETE FROM apprecord WHERE id=? AND collection=?", (rid, col))
                deleted = c.rowcount
                conn.commit()
                conn.close()
                return self._send(200, {"message": f"ลบข้อมูล ID #{rid} สำเร็จ!" if deleted else f"ไม่พบ ID #{rid}", "deleted": deleted})
        conn.close()
        self._send(404, {"detail": "Not found"})

if __name__ == "__main__":
    init_db()
    print("Application startup complete. Server running on http://127.0.0.1:8000")
    HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
