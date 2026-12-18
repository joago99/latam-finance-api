#!/usr/bin/env python3
"""Genera la pagina comparativa por periodo presidencial (HTML con datos embebidos).
Nueva interfaz: LINEAS TEMPORALES con filtros + FOTOS OFICIALES + recibidos vs terminados.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
PRES = os.path.join(DATA, "chile", "presidentes.json")
CORR = os.path.join(DATA, "chile", "corrupcion.json")
MACRO = os.path.join(DATA, "chile", "bcentral", "chile_macro_monthly.json")
SAL = os.path.join(DATA, "chile", "bcentral", "Salarios_Reales.json")
EXP = os.path.join(DATA, "chile", "bcentral", "Exportaciones_Mineras.json")
IED = os.path.join(DATA, "chile", "bcentral", "IED_pasivos_12m.json")
PHOTOS = "/photos/presidents"

# ---- cargar datos ----
pres_data = json.load(open(PRES, encoding="utf-8"))
pres = pres_data["presidentes"]
corrupcion = json.load(open(CORR, encoding="utf-8"))
macro = json.load(open(MACRO, encoding="utf-8"))["data"]
macro = {r["fecha"]: r for r in macro}
sal = json.load(open(SAL, encoding="utf-8"))["data"]
sal = {r["fecha"]: r["valor"] for r in sal if r.get("valor") is not None}
exp = json.load(open(EXP, encoding="utf-8"))["data"]
exp = {r["fecha"]: r["valor"] for r in exp if r.get("valor") is not None}
exp_tot = json.load(open(EXP_TOT, encoding="utf-8"))["data"]
exp_tot = {r["fecha"]: r["valor"] for r in exp_tot if r.get("valor") is not None}
ied = json.load(open(IED, encoding="utf-8"))["data"]
ied = {r["fecha"]: r["valor"] for r in ied if r.get("valor") is not None}

def to_series(rows):
    out = {}
    for r in rows:
        v = r.get("valor")
        if v is None: continue
        d = r["fecha"]
        if len(d) == 10 and d[2] == "-":
            d = d[6:10] + "-" + d[3:5]
        try: out[d] = float(v)
        except (TypeError, ValueError): pass
    return out

# ---- periodos presidenciales para comparativa (desde 2003) ----
periodos = [
    ("lagos", "Lagos", 2000, 2006),
    ("bachelet1", "Bachelet I", 2006, 2010),
    ("pinera1", "Piñera I", 2010, 2014),
    ("bachelet2", "Bachelet II", 2014, 2018),
    ("pinera2", "Piñera II", 2018, 2022),
    ("boric", "Boric", 2022, 2026),
]

# ---- indicadores principales ----
IND = [
    ("PIB", "Crecimiento PIB (%)", True),
    ("IPC", "Inflación IPC (%)", False),
    ("DES", "Desempleo (%)", False),
    ("TIPO", "Tipo de cambio (USD/CLP)", False),
    ("SAL", "Salario real (CLP)", True),
    ("EXP", "Exportaciones (US$ M)", False),
    ("IED", "IED (US$ M)", False),
]

def avg(d, y0, y1):
    vals = [v for k,v in d.items() if f"{y0}-01-01" <= k <= f"{y1}-12-31"]
    return sum(vals)/len(vals) if vals else None

# ---- tabla de datos ----
datos = {}
for pid, nombre, y0, y1 in periodos:
    datos[pid] = {
        "nombre": nombre, "inicio": y0, "fin": y1,
        "indicadores": {
            "PIB": avg(macro, y0, y1, "PIB"),
            "IPC": avg(macro, y0, y1, "IPC"),
            "DES": avg(macro, y0, y1, "DES"),
            "TIPO": avg(macro, y0, y1, "TIPO"),
            "EXP": avg(exp, y0, y1),
            "IED": avg(ied, y0, y1),
        }
    }
    # salario real (rango de datos disponible)
    sal_vals = [v for k,v in sal.items() if f"{y0}-01-01" <= k <= f"{y1}-12-31"]
    datos[pid]["indicadores"]["SAL"] = sum(sal_vals)/len(sal_vals) if sal_vals else None

# ---- helper ----
def fmt(v, dec=1):
    return "—" if v is None else f"{v:.{dec}f}"

# ---- nombre corto del presidente ----
short = {"lagos": "Lagos", "bachelet1": "Bachelet I", "pinera1": "Piñera I",
         "bachelet2": "Bachelet II", "pinera2": "Piñera II", "boric": "Boric", "kast": "Kast"}

# ---- construir HTML ----
html = []
h = html.append

h('<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">')
h('<meta name="viewport" content="width=device-width,initial-scale=1.0">')
h('<title>CápsulaData — Comparación objetiva por periodo presidencial</title>')
h('<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Share+Tech+Mono&family=Playfair+Display:ital,wght@0,700;1,600;1,700&display=swap" rel="stylesheet">')
h('<style>')
# CSS minimal para líneas temporales
h('''*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Share Tech Mono',monospace;background:#0d0d0d;color:#f0e6d3;line-height:1.5}
h1,h2,h3{font-family:'Bebas Neue',sans-serif;font-weight:400;text-transform:uppercase;letter-spacing:.05em}
.logo{height:48px;margin:1rem auto;display:block}
.container{max-width:1200px;margin:0 auto;padding:1rem}
header{text-align:center;padding:2rem 1rem;border-bottom:2px solid #ea7317}
header h1{font-size:clamp(2rem,5vw,4rem);color:#f4e9d8;text-shadow:2px 2px 0 #000}
header p{color:#c9a87a;font-size:.9rem;margin-top:.5rem}
.section-title{font-size:1.8rem;color:#ea7317;margin:2rem 0 .5rem;border-bottom:1px solid #ea7317;padding-bottom:.3rem}
/* Filtros */
.filters{display:flex;flex-wrap:wrap;gap:.5rem;margin:1rem 0}
.filter-btn{background:#1a1206;border:2px solid #ea7317;color:#f4e9d8;padding:.4rem .8rem;cursor:pointer;font-family:'Share Tech Mono',monospace;font-size:.75rem;transition:.2s}
.filter-btn:hover,.filter-btn.active{background:#ea7317;color:#0d0d0d}
/* Timeline */
.timeline{position:relative;padding-left:2rem;margin:1rem 0}
.timeline::before{content:'';position:absolute;left:.5rem;top:0;bottom:0;width:2px;background:linear-gradient(to bottom,#ea7317,#eab308,#ea7317)}
.period{position:relative;margin-bottom:2rem;padding:1rem;background:#1a1206;border:2px solid #ea7317;border-radius:0}
.period::before{content:'';position:absolute;left:-1.5rem;top:1.5rem;width:1rem;height:1rem;background:#ea7317;border:2px solid #0d0d0d;border-radius:50%}
.period-header{display:flex;align-items:center;gap:1rem;margin-bottom:.5rem}
.period-year{font-family:'Bebas Neue',sans-serif;font-size:2rem;color:#eab308;min-width:4rem}
.period-name{font-family:'Bebas Neue',sans-serif;font-size:1.5rem;color:#f4e9d8}
.period-img{width:80px;height:100px;object-fit:cover;border:2px solid #ea7317;border-radius:0}
.period-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:.5rem;margin-top:.5rem}
.period-stat{background:#0d0d0d;padding:.4rem;border-left:3px solid #eab308}
.period-stat .lbl{font-size:.6rem;color:#c9a87a;text-transform:uppercase}
.period-stat .val{font-size:1.1rem;color:#f4e9d8;font-weight:700}
/* Recibidos vs Terminados */
.compare{display:flex;gap:1rem;margin:1rem 0}
.compare-box{flex:1;padding:1rem;background:#1a1206;border:2px solid #ea7317}
.compare-box h3{font-size:1.2rem;color:#eab308;margin-bottom:.5rem}
.compare-box p{font-size:.9rem;color:#f4e9d8}
/* Corrupción */
.corr-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:1rem;margin:1rem 0}
.corr-card{background:#1a1206;border-left:4px solid #dc2626;padding:1rem}
.corr-card .corr-name{font-family:'Bebas Neue',sans-serif;font-size:1.1rem;color:#f4e9d8}
.corr-card .corr-fecha{font-size:.75rem;color:#ea7317}
.corr-card .corr-monto{font-size:.85rem;color:#eab308}
.corr-card .corr-delito{font-size:.75rem;color:#c9a87a}
/* Footer */
footer{text-align:center;padding:2rem 1rem;margin-top:2rem;border-top:2px solid #ea7317;font-size:.7rem;color:#c9a87a}
footer a{color:#ea7317}
/* Responsive */
@media(max-width:768px){.period-stats{grid-template-columns:repeat(2,1fr)}.compare{flex-direction:column}}
''')
h('</style></head><body>')

# ---- HEADER ----
h('<header><img class="logo" src="./logo.png" alt="CápsulaData"><h1>Comparación por Periodo Presidencial</h1>')
h('<p>Indicadores objetivos BCCh · 2000–2026 · Datos mensuales y semestrales</p></header>')

# ---- CONTENIDO PRINCIPAL ----
h('<div class="container">')

# 1) Tabla comparativa
h('<h2 class="section-title">Tabla Comparativa</h2>')
h('<table style="width:100%;border-collapse:collapse;margin:1rem 0"><thead><tr style="background:#ea7317;color:#0d0d0d">'
  '<th style="padding:.5rem;text-align:left">Periodo</th>')
for _,label,_,_ in IND:
    h(f'<th style="padding:.5rem;text-align:center">{label}</th>')
h('</tr></thead><tbody>')
for pid, nombre, y0, y1 in periodos:
    d = datos[pid]
    h(f'<tr style="border-bottom:1px solid #333;background:{"#1a1206" if pid=="boric" else "transparent"}">'
      f'<td style="padding:.5rem;font-family:Bebas Neue;font-size:1.2rem;color:#eab308">{nombre}</td>')
    for key,_,_ in IND:
        v = d["indicadores"].get(key)
        h(f'<td style="padding:.5rem;text-align:center;color:{"#ea7317" if pid=="boric" else "#f4e9d8"}">{fmt(v,1)}</td>')
    h('</tr>')
h('</tbody></table>')

# 2) Timeline con fotos
h('<h2 class="section-title">Linea de Tiempo · Presidentes</h2>')
h('<div class="filters" id="filters">')
h('<button class="filter-btn active" onclick="filterPeriod(\'all\')">Todos</button>')
for pid, nombre, y0, y1 in periodos:
    h(f'<button class="filter-btn" onclick="filterPeriod(\'{pid}\')">{nombre}</button>')
h('<button class="filter-btn" onclick="filterPeriod(\'kast\')">Kast (en curso)</button>')
h('</div>')
h('<div class="timeline" id="timeline">')
for pid, nombre, y0, y1 in periodos:
    photo = f"{PHOTOS}/{pid}.png" if os.path.exists(os.path.join(ROOT, f"web{PHOTOS}/{pid}.png")) else f"{PHOTOS}/{pid}.jpg"
    photo = f"{PHOTOS}/{pid}.jpg" if os.path.exists(os.path.join(ROOT, f"web{PHOTOS}/{pid}.jpg")) else f"{PHOTOS}/{pid}.png"
    h(f'<div class="period" id="{pid}"><div class="period-header">'
      f'<span class="period-year">{y0}-{y1}</span>'
      f'<span class="period-name">{nombre}</span>'
      f'<img class="period-img" src="{photo}" alt="{nombre}" onerror="this.style.display=\'none\'">'
      f'</div><div class="period-stats">')
    for key,label,_ in IND:
        v = datos[pid]["indicadores"].get(key)
        h(f'<div class="period-stat"><div class="lbl">{label}</div><div class="val">{fmt(v,1)}</div></div>')
    h('</div></div>')
h('</div>')

# 3) Kast en curso
h('<h2 class="section-title">Kast · Gobierno en Curso (6 meses)</h2>')
h('<div class="compare"><div class="compare-box"><h3>Recibido (marzo 2026)</h3>'
  '<p>IPC: 4.1% · Desempleo: 9.5% · PIB: crecimiento proyectado 0.25-0.75%</p></div>'
  '<div class="compare-box"><h3>Tendencia (agosto 2026)</h3>'
  '<p>Aprobación: 37% · Desempleo: 9.5% · IMACEC: 5 meses en rojo</p></div></div>')

# 4) Corrupción
h('<h2 class="section-title">Principales Casos de Corrupción</h2>')
h('<p style="font-size:.8rem;color:#c9a87a;margin-bottom:1rem">Monitoreo de casos de corrupción identificados por la prensa chilena e internacional, con fecha, monto y color político de los involucrados.</p>')
h('<div class="corr-list">')
for c in corrupcion["casos"]:
    color_map = {"izquierda":"#dc2626","derecha":"#2563eb","centro":"#0891b2","institucional":"#64748b","transversal":"#7c3aed"}
    h(f'<div class="corr-card" style="border-left-color:{color_map.get(c["color"],"#666")}">'
      f'<div class="corr-name">{c["nombre"]}</div>'
      f'<div class="corr-fecha">{c["fecha"]} · {c["periodo"]}</div>'
      f'<div class="corr-monto">{c["monto"]}</div>'
      f'<div class="corr-delito">{c["delito"]}</div>'
      f'<div style="margin-top:.3rem;font-size:.65rem;color:{color_map.get(c["color"],"#666")}">Color político: {c["color"]}</div></div>')
h('</div>')

# 5) Referencias
h('<h2 class="section-title">Referencias</h2>')
h('<ul style="margin:1rem 0;list-style:none">')
for r in corrupcion.get("referencias", []):
    h(f'<li style="margin:.3rem 0"><a href="{r["url"]}" target="_blank" style="color:#ea7317">{r["fuente"]} · {r["titulo"]}</a></li>')
h('</ul>')

# Footer estándar La Línea
h('<footer>La Línea · Powered by CápsulaData · Análisis de grandes datos · Entender · Diagnosticar · Predecir · ¿Quieres este tipo de análisis para tu empresa o proyecto? · Conéctemos en LinkedIn</footer>')
h('</div>')

# ---- JS: Filtros de periodo ----
h('<script>')
h('function filterPeriod(pid){document.querySelectorAll(".period").forEach(e=>e.style.display="block");'
  'if(pid!=="all")document.querySelectorAll(".period").forEach(e=>{'
  f'if(!e.id.startsWith(pid))e.style.display="none"'
  '});document.querySelectorAll(".filter-btn").forEach(b=>b.classList.remove("active"));event.target.classList.add("active")}')
h('</script>')
h('</body></html>')

# ---- escribir ----
os.makedirs(os.path.join(ROOT, "web", "comparativo"), exist_ok=True)
out = os.path.join(ROOT, "web", "comparativo", "index.html")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(html))
print(f"Generado {out}")
