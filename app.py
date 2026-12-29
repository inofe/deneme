"""Deneme sitesi: not yaz, kaydet, sil. Notlar /veri içindeki SQLite dosyasında durur."""
import html
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

VERI = os.environ.get("VERI_KLASORU", "/veri")
EN_UZUN = 500  # bir notun en fazla karakter sayısı

SAYFA = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Deneme notları</title><style>
body{{font:17px/1.5 system-ui,sans-serif;max-width:36rem;margin:2rem auto;padding:0 1rem;background:#f6f5f1;color:#22302b}}
form.yeni{{display:flex;gap:.5rem}}input{{flex:1;min-width:0;font:inherit;padding:.6rem;border:1px solid #9aa8a1;border-radius:6px}}
button{{font:inherit;padding:.6rem 1rem;border:0;border-radius:6px;background:#1f5c47;color:#fff;cursor:pointer}}
ul{{list-style:none;padding:0}}li{{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:.6rem 0;border-bottom:1px solid #d5d9d2}}
li span{{overflow-wrap:anywhere}}li button{{background:none;color:#96321f;padding:.3rem .5rem}}
</style></head><body><h1>Deneme notları</h1>
<form class="yeni" method="post" action="/ekle"><input name="metin" maxlength="{uzunluk}" aria-label="Not" placeholder="Bir not yaz" required autofocus><button>Kaydet</button></form>
<ul>{notlar}</ul><p>{sayi} not kayıtlı.</p></body></html>"""


def baglan():
    db = sqlite3.connect(os.path.join(VERI, "notlar.db"), timeout=5)
    db.execute("CREATE TABLE IF NOT EXISTS notlar (id INTEGER PRIMARY KEY, metin TEXT NOT NULL)")
    return db


class Istek(BaseHTTPRequestHandler):
    server_version = "deneme"
    sys_version = ""
    timeout = 15

    def yanitla(self, kod, govde="", tur="text/plain", **basliklar):
        veri = govde.encode()
        self.send_response(kod)
        self.send_header("Content-Type", f"{tur}; charset=utf-8")
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'",
        )
        for ad, deger in basliklar.items():
            self.send_header(ad, deger)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(veri)

    def do_GET(self):
        yol = urlsplit(self.path).path
        if yol not in ("/", "/saglik"):
            return self.yanitla(404, "Bulunamadı")
        db = baglan()
        try:
            notlar = db.execute("SELECT id, metin FROM notlar ORDER BY id DESC").fetchall()
        finally:
            db.close()
        if yol == "/saglik":
            return self.yanitla(200, "tamam")
        satirlar = "".join(
            f'<li><span>{html.escape(metin)}</span><form method="post" action="/sil">'
            f'<button name="id" value="{no}">Sil</button></form></li>'
            for no, metin in notlar
        )
        self.yanitla(200, SAYFA.format(notlar=satirlar, sayi=len(notlar), uzunluk=EN_UZUN), "text/html")

    do_HEAD = do_GET

    def do_POST(self):
        # Başka bir siteden gönderilen formu reddet
        kaynak = self.headers.get("Origin")
        if kaynak and urlsplit(kaynak).netloc != self.headers.get("Host"):
            return self.yanitla(403, "İzin yok")
        uzunluk = self.headers.get("Content-Length", "")
        if not uzunluk.isdecimal() or int(uzunluk) > 10_000:
            return self.yanitla(413, "İstek çok büyük")
        form = parse_qs(self.rfile.read(int(uzunluk)).decode("utf-8", "replace"))
        metin = form.get("metin", [""])[0].strip()
        no = form.get("id", [""])[0]
        if self.path == "/ekle" and 0 < len(metin) <= EN_UZUN:
            komut, deger = "INSERT INTO notlar (metin) VALUES (?)", metin
        elif self.path == "/sil" and no.isdecimal() and len(no) < 16:
            komut, deger = "DELETE FROM notlar WHERE id = ?", int(no)
        else:
            return self.yanitla(400, "Geçersiz istek")
        db = baglan()
        try:
            with db:
                db.execute(komut, (deger,))
        finally:
            db.close()
        self.yanitla(303, Location="/")


if __name__ == "__main__":
    print("Deneme sitesi 8080 portunda", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), Istek).serve_forever()
