#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Amigo/amiga secreta navideña — servidor mínimo, sin dependencias (solo stdlib).

Lógica: cada participante dice UN par (yo -> me tocó). El servidor valida que el
par sea válido dentro de una permutación (nadie se regala a sí mismo, nadie es
regalado dos veces). El panel de admin (clave secreta) NO recibe los pares de
los demás: solo recibe el descarte, es decir, a quién le toca al dueño del panel.
"""
import html
import json
import os
import random
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

NOMBRES = [n.strip() for n in os.environ.get(
    "NOMBRES", "Dora,Eddar,Edelberto,Katherine,Manuela,Jorge,Daniel,Fernanda"
).split(",") if n.strip()]
ADMIN_KEY = os.environ.get("ADMIN_KEY", "duende")
MI_NOMBRE = os.environ.get("MI_NOMBRE", "Daniel")
DB_PATH = os.environ.get("DB_PATH", "amigo.db")  # en Docker se sobreescribe con /data/amigo.db
PORT = int(os.environ.get("PORT", "8080"))

LOCK = threading.Lock()

CHISTES = [
    "Hallaca sin guiso no es hallaca: es una hoja con aspiraciones.",
    "Pan de jamón con pasas: sí. Sin pasas: tema de asamblea familiar.",
    "En Venezuela diciembre empieza en septiembre, cuando suena la primera gaita.",
    "La hallaca se hace en tren: ocho tías, ocho opiniones, un solo guiso.",
    "¿Qué le dijo la hallaca al plato? — «Échame guiso, no estés con vainas».",
    "El bono llegó en diciembre. Lo que uno quería comprar: en enero.",
    "El Niño Jesús no se durmió: aguantó todas las gaitas del vecino.",
    "Olores del 24: hallaca, pan de jamón y el primo diciendo «ya estoy listo».",
    "Cena de Navidad: empieza a las 9 y termina cuando se acaba el hielo.",
    "El regalo más caro de diciembre fue el recibo de la luz.",
    "El que inventó el amigo secreto no contaba con el criterio de mi familia.",
    "Hallaca de la abuela: si no te llevas dos, te mira mal. Tres, mejor.",
    "Aguinaldo, gaita y parranda: el mismo vecino, la misma canción, otra vez.",
    "Falta uno para cerrar el descarte… y ese uno siempre es el que no tiene señal.",
    "Los duendes programamos esto anoche; el 24 baja la versión estable.",
]

CSS = """
*{box-sizing:border-box}
body{margin:0;min-height:100vh;font-family:'Segoe UI',system-ui,-apple-system,sans-serif;
background:radial-gradient(circle at 20% 0%,#14532d 0%,#0b2a1c 45%,#3b0d11 100%);
color:#fdf6e3;display:flex;align-items:center;justify-content:center;padding:24px 14px;position:relative;overflow-x:hidden}
.copos{position:fixed;inset:0;pointer-events:none;z-index:0}
.copo{position:absolute;top:-30px;color:#fff;opacity:.75;animation:caer linear infinite}
@keyframes caer{to{transform:translateY(110vh) rotate(360deg)}}
.tarjeta{position:relative;z-index:1;width:100%;max-width:520px;background:rgba(11,42,28,.86);
border:1px solid rgba(242,193,78,.45);border-radius:22px;padding:26px 22px 22px;
box-shadow:0 18px 50px rgba(0,0,0,.5),inset 0 0 60px rgba(242,193,78,.06)}
h1{margin:0 0 6px;font-size:1.6rem;text-align:center;letter-spacing:.4px}
h1 .emoji{display:block;font-size:2.1rem;margin-bottom:4px}
h2{font-size:1.05rem;margin:0 0 12px;text-align:center;color:#f2c14e;font-weight:600}
p{line-height:1.5;font-size:.97rem}
.etiqueta{display:block;font-weight:700;margin:16px 0 6px;font-size:.95rem;color:#f7efe0}
select{width:100%;padding:13px 12px;border-radius:12px;border:1px solid rgba(242,193,78,.55);
background:#0d3324;color:#fdf6e3;font-size:1rem;font-weight:600;appearance:none;
background-image:linear-gradient(45deg,transparent 50%,#f2c14e 50%),linear-gradient(135deg,#f2c14e 50%,transparent 50%);
background-position:calc(100% - 20px) 55%,calc(100% - 14px) 55%;background-size:6px 6px,6px 6px;background-repeat:no-repeat}
select:focus{outline:2px solid #f2c14e}
button,.boton{display:block;width:100%;margin-top:20px;padding:14px;border:0;border-radius:14px;
background:linear-gradient(180deg,#e0393e,#a4111a);color:#fff;font-size:1.05rem;font-weight:800;
letter-spacing:.4px;cursor:pointer;text-decoration:none;text-align:center;
box-shadow:0 8px 0 #6c0a10,0 10px 22px rgba(0,0,0,.4)}
button:active,.boton:active{transform:translateY(3px);box-shadow:0 5px 0 #6c0a10}
.chiste{margin:18px 0 4px;padding:12px 14px;border-radius:14px;background:rgba(242,193,78,.1);
border:1px dashed rgba(242,193,78,.5);font-size:.92rem}
.chiste b{color:#f2c14e}
.contador{margin:16px 0;text-align:center;font-weight:800;color:#f2c14e}
.suave{color:#cfe3d5;font-size:.86rem;text-align:center;margin-top:14px}
.aviso{padding:12px 14px;border-radius:12px;margin-top:14px;font-size:.92rem}
.aviso.rojo{background:rgba(180,20,30,.35);border:1px solid rgba(255,120,120,.5)}
.aviso.ok{background:rgba(20,120,60,.35);border:1px solid rgba(120,255,180,.4)}
.revelacion{margin-top:18px;border-radius:18px;border:2px solid #f2c14e;background:
linear-gradient(180deg,rgba(242,193,78,.16),rgba(242,193,78,.04));padding:20px;text-align:center}
.revelacion .nombre{font-size:2rem;font-weight:900;color:#fff;margin:8px 0;letter-spacing:.5px}
.revelacion .cinta{color:#f2c14e;letter-spacing:2px;font-size:.78rem;text-transform:uppercase}
table{width:100%;border-collapse:collapse;margin-top:10px;font-size:.92rem}
td{padding:8px 10px;border-bottom:1px solid rgba(242,193,78,.18)}
td:last-child{text-align:right;font-weight:700}
.si{color:#8ff0b0}.no{color:#ffb3b3}
details{margin-top:16px}
summary{cursor:pointer;color:#f2c14e;font-weight:700}
a{color:#f2c14e}
"""

SCRIPT_COPOS = """
(function(){
  const n=26, cont=document.querySelector('.copos');
  const set=['❄','❄','❅','✦','❆'];
  for(let i=0;i<n;i++){
    const s=document.createElement('span'); s.className='copo';
    s.textContent=set[Math.floor(Math.random()*set.length)];
    s.style.left=Math.random()*100+'vw';
    s.style.fontSize=(9+Math.random()*16)+'px';
    s.style.animationDuration=(7+Math.random()*11)+'s';
    s.style.animationDelay=(-Math.random()*14)+'s';
    cont.appendChild(s);
  }
})();
"""

SCRIPT_CHISTE = """
(function(){
  const b=document.getElementById('otro');
  if(!b) return;
  const c=CHISTES; let i=Math.floor(Math.random()*c.length);
  b.addEventListener('click',function(){
    i=(i+1+Math.floor(Math.random()*(c.length-1)))%c.length;
    document.getElementById('texto-chiste').textContent=c[i];
  });
})();
"""


def pagina(titulo, cuerpo, scripts=""):
    chistes_js = "const CHISTES=" + json.dumps(CHISTES, ensure_ascii=False) + ";"
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titulo)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="copos"></div>
<main class="tarjeta">
{cuerpo}
</main>
<script>{SCRIPT_COPOS}</script>
<script>{chistes_js}</script>
<script>{SCRIPT_CHISTE}</script>
{scripts}
</body>
</html>"""


def chiste_html():
    return ("<div class='chiste'><b>🎅 Chiste decembrino:</b> "
            f"<span id='texto-chiste'>{html.escape(random.choice(CHISTES))}</span> "
            "<button type='button' id='otro' style='width:auto;margin:8px auto 0;padding:7px 12px;"
            "font-size:.82rem;box-shadow:0 4px 0 #6c0a10'>otro chiste</button></div>")


def conectar():
    d = os.path.dirname(DB_PATH)
    if d:
        os.makedirs(d, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.execute("CREATE TABLE IF NOT EXISTS asignaciones ("
                "yo TEXT PRIMARY KEY, toca TEXT NOT NULL, cuando TEXT NOT NULL)")
    return con


def leer_pares():
    with LOCK:
        con = conectar()
        try:
            return dict(con.execute("SELECT yo, toca FROM asignaciones").fetchall())
        finally:
            con.close()


def guardar_par(yo, toca):
    """Devuelve None si se guardó, o un mensaje de error."""
    with LOCK:
        con = conectar()
        try:
            pares = dict(con.execute("SELECT yo, toca FROM asignaciones").fetchall())
            if yo in pares:
                return ("Ya registramos que a ti te tocó alguien. Una persona, un par: "
                        "si te equivocaste, avísale al duende mayor (Daniel).")
            if toca in pares.values():
                return (f"Alguien ya dijo que le tocó {toca}. En un intercambio real "
                        "nadie puede ser el regalado de dos personas: revisa tu papelito.")
            con.execute("INSERT INTO asignaciones (yo, toca, cuando) VALUES (?,?,datetime('now'))",
                        (yo, toca))
            con.commit()
            return None
        finally:
            con.close()


def estado():
    pares = leer_pares()
    faltan = [n for n in NOMBRES if n not in pares]
    usados = set(pares.values())
    libres = [n for n in NOMBRES if n not in usados]
    return pares, faltan, libres


def tarjeta_revelacion(nombre):
    return (f"""<div class="revelacion">
      <div class="cinta">Descarte confirmado</div>
      <div style="font-size:1.05rem;margin-top:8px">A <b>{html.escape(MI_NOMBRE)}</b> le toca…</div>
      <div class="nombre">🎁 {html.escape(nombre)}</div>
      <div class="suave">Deducido por eliminación: {html.escape(nombre)} era el único nombre
      que ninguna otra persona había reclamado.</div>
    </div>""")


class Handler(BaseHTTPRequestHandler):
    server_version = "Duende/1.0"

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.address_string(), fmt % args), flush=True)

    # ---------- utilidades ----------
    def responder(self, codigo, cuerpo, tipo="text/html; charset=utf-8", extra=None):
        datos = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)

    def redirigir(self, destino):
        self.send_response(303)
        self.send_header("Location", destino)
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ---------- GET ----------
    def do_GET(self):
        u = urlparse(self.path)
        ruta, q = u.path, parse_qs(u.query)

        if ruta in ("/", "/index.html"):
            return self.formulario()

        if ruta == "/listo":
            return self.listo(q)

        if ruta == "/admin":
            return self.admin(q)

        if ruta == "/reiniciar":
            if q.get("k", [""])[0] != ADMIN_KEY:
                return self.responder(403, pagina("No", "<h1>🚫</h1><p>Clave incorrecta, duende.</p>"))
            with LOCK:
                con = conectar()
                con.execute("DELETE FROM asignaciones")
                con.commit()
                con.close()
            return self.redirigir("/admin?k=" + ADMIN_KEY)

        if ruta == "/salud":
            return self.responder(200, "ok", tipo="text/plain; charset=utf-8")

        return self.responder(404, pagina("404", "<h1>🔍</h1><p>Esa página no existe… "
                                               "se la llevó el Grinch.</p>"
                                               "<a class='boton' href='/'>Volver al intercambio</a>"))

    # ---------- POST ----------
    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/asignar":
            return self.responder(404, "no", tipo="text/plain; charset=utf-8")
        largo = int(self.headers.get("Content-Length") or 0)
        crudo = self.rfile.read(min(largo, 4096)).decode("utf-8", "replace")
        datos = parse_qs(crudo)
        yo = datos.get("yo", [""])[0].strip()
        toca = datos.get("toca", [""])[0].strip()

        if yo not in NOMBRES or toca not in NOMBRES:
            return self.error("Hay que escoger tu nombre de la lista y el nombre de la otra persona. "
                              "Santa no acepta nombres escritos a mano.")
        if yo == toca:
            return self.error("No puedes regalarte a ti mismo, aunque te merezcas mucho. "
                              "Escoge a otra persona.")
        err = guardar_par(yo, toca)
        if err:
            return self.error(err)
        return self.redirigir("/listo?y=" + yo)

    # ---------- vistas ----------
    def error(self, mensaje):
        cuerpo = (f"<h1><span class='emoji'>🚫</span>Alto ahí, duende</h1>"
                  f"<div class='aviso rojo'>{html.escape(mensaje)}</div>"
                  f"{chiste_html()}"
                  f"<a class='boton' href='/'>Intentar otra vez</a>")
        return self.responder(400, pagina("Alto ahí", cuerpo))

    def formulario(self):
        opciones = "".join(f"<option value='{html.escape(n)}'>{html.escape(n)}</option>"
                           for n in NOMBRES)
        pares, faltan, _ = estado()
        cuerpo = f"""
    <h1><span class='emoji'>🎄</span>Amigo secreto navideño</h1>
    <h2>La cena está servida. La memoria, no.</h2>
    <p class="suave" style="text-align:left">Yo fui el único que perdió el papelito.
    Cada uno anota aquí su par (eso sí lo recuerdan) y el sistema hace el descarte
    por mí: sin papeles perdidos, sin rencores, sin trampas.</p>
    <form method="post" action="/asignar">
      <label class="etiqueta" for="yo">1. ¿Quién eres?</label>
      <select id="yo" name="yo" required onchange="filtrar()">
        <option value="">— escógete —</option>{opciones}
      </select>
      <label class="etiqueta" for="toca">2. ¿A quién le toca regalarle? (el papelito que recuerdas)</label>
      <select id="toca" name="toca" required>
        <option value="">— escoge —</option>{opciones}
      </select>
      <button type="submit">🎁 Guardar mi par</button>
    </form>
    {chiste_html()}
    <p class="suave">Van {len(pares)} de {len(NOMBRES)} respuestas. Nadie ve la respuesta de nadie.</p>
    <script>
      function filtrar(){{
        var yo=document.getElementById('yo').value;
        var t=document.getElementById('toca');
        var prev=t.value;
        t.innerHTML='<option value="">— escoge —</option>';
        NOMBRES.forEach(function(n){{
          if(n===yo) return;
          var o=document.createElement('option');o.value=n;o.textContent=n;
          if(n===prev)o.selected=true;t.appendChild(o);
        }});
      }}
    </script>"""
        script = "<script>const NOMBRES=" + json.dumps(list(NOMBRES), ensure_ascii=False) + ";</script>"
        return self.responder(200, pagina("Amigo secreto navideño", cuerpo, script))

    def listo(self, q):
        yo = q.get("y", [""])[0]
        pares, faltan, _ = estado()
        quien = html.escape(yo) if yo in NOMBRES else "anónima"
        cuerpo = f"""
    <h1><span class='emoji'>✅</span>¡Anotado!</h1>
    <h2>Gracias, {quien}, ya estás en la lista de los buenos</h2>
    <div class="aviso ok">Tu par quedó guardado. Nadie más puede verlo —
    de hecho, esta página ni siquiera lo muestra.</div>
    <div class="contador">{len(pares)} de {len(NOMBRES)} han respondido</div>
    <p class="suave">El que falta es el que se queda sin regalo hasta que responda
    (spoiler: el carbón está más barato este año).</p>
    {chiste_html()}
    <a class="boton" href="/">Volver a la página</a>"""
        return self.responder(200, pagina("Anotado", cuerpo))

    def admin(self, q):
        clave = q.get("k", [""])[0]
        if clave != ADMIN_KEY:
            cuerpo = ("<h1><span class='emoji'>🕵️</span>Panel del duende mayor</h1>"
                      "<p>Hace falta la clave secreta. Pídesela al que reparte el carbón.</p>"
                      "<a class='boton' href='/'>Ir al intercambio</a>")
            return self.responder(403, pagina("Panel", cuerpo))

        pares, faltan, libres = estado()
        filas = "".join(
            f"<tr><td>{html.escape(n)}</td>"
            f"<td class='{'si' if n in pares else 'no'}'>{'respondió' if n in pares else 'falta'}</td></tr>"
            for n in NOMBRES)

        revelado = None
        nota = ""
        if MI_NOMBRE in pares:
            revelado = pares[MI_NOMBRE]
            nota = "Sale de tu propio par guardado (tú también respondsiste)."
        elif len(libres) == 1 and len(faltan) == 1 and faltan[0] == MI_NOMBRE:
            revelado = libres[0]
            nota = (f"Por descarte: {len(pares)} pares anotados de {len(NOMBRES)} personas, "
                    "así que solo queda un nombre libre.")
        elif MI_NOMBRE in faltan:
            nota = ("Todavía no se puede deducir: faltan "
                    + ", ".join(faltan) + ". Aún no responden todos los demás.")
        else:
            nota = "Faltan respuestas: " + ", ".join(faltan)

        bloque = (tarjeta_revelacion(revelado) if revelado
                  else f"<div class='aviso rojo'>{html.escape(nota)}</div>")

        cuerpo = f"""
    <h1><span class='emoji'>🕵️</span>Panel del duende mayor</h1>
    <h2>Solo tú ves esta pantalla</h2>
    <p class="suave" style="text-align:left">Este panel no muestra los pares de los demás:
    el servidor no los envía. Solo hace el cálculo y devuelve tu nombre.</p>
    {bloque}
    <details>
      <summary>Ver quién ya respondió ({len(pares)}/{len(NOMBRES)})</summary>
      <table>{filas}</table>
      <p class="suave" style="text-align:left">Nombres libres (que nadie ha reclamado aún):
      {html.escape(', '.join(libres)) if libres else '—'}</p>
    </details>
    {chiste_html()}
    <p class="suave">Enlace para los demás: <b>la raíz del sitio</b>, sin clave.</p>
    <a class="boton" href="/reiniciar?k={html.escape(clave)}"
       onclick="return confirm('¿Borrar todas las respuestas para empezar de cero?')">
       ♻️ Reiniciar ronda</a>"""
        return self.responder(200, pagina("Panel del duende", cuerpo))


if __name__ == "__main__":
    conectar().close()
    print(f"Duende listo en el puerto {PORT} — nombres: {', '.join(NOMBRES)}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
