#!/usr/bin/env python3
"""Agrega indicadores por periodo presidencial para el comparativo.
Lee: chile_macro_monthly.json (economicos), Salarios_Reales.json,
     Exportaciones_*.json, IED_pasivos_12m.json, presidentes.json.
Genera: data/comparativo.json
"""
import json, os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "chile")

def load(name):
    with open(os.path.join(DATA, "bcentral", name), encoding="utf-8") as f:
        return json.load(f)

def to_series(rows):
    """{fecha_YYYY-MM: valor} filtrando None y normalizando DD-MM-YYYY -> YYYY-MM."""
    out = {}
    for r in rows:
        v = r.get("valor")
        if v is None:
            continue
        d = r["fecha"]
        if len(d) == 10 and d[2] == "-":  # DD-MM-YYYY
            d = d[6:10] + "-" + d[3:5]
        try:
            out[d] = float(v)
        except (TypeError, ValueError):
            continue
    return out

def yoy_from_index(idx_series):
    """Variacion interanual (%) de un indice (fecha->valor)."""
    dates = sorted(idx_series)
    out = {}
    for d in dates:
        # mes anterior en 12 meses
        y, m = d.split("-")
        prev = f"{int(y)-1}-{m}"
        if prev in idx_series and idx_series[prev] and idx_series[d]:
            out[d] = (idx_series[d] / idx_series[prev] - 1) * 100
    return out

def annual_inflation(var_mensual_series):
    """Inflacion anual (%) reconstruida desde var mensual."""
    dates = sorted(var_mensual_series)
    idx = {}
    acc = 100.0
    for d in dates:
        acc *= (1 + var_mensual_series[d] / 100)
        idx[d] = acc
    out = {}
    for d in dates:
        y, m = d.split("-")
        prev = f"{int(y)-1}-{m}"
        if prev in idx:
            out[d] = (idx[d] / idx[prev] - 1) * 100
    return out

def avg(series, start, end):
    vals = [v for d, v in series.items() if start <= d <= end]
    return sum(vals) / len(vals) if vals else None

def main():
    macro = load("chile_macro_monthly.json")["data"]
    # construir series por indicador
    econ = {}
    for r in macro:
        for k, v in r.items():
            if k == "fecha" or v is None:
                continue
            econ.setdefault(k, {})[r["fecha"]] = v

    # IPC: var mensual -> inflacion anual
    ipc_anual = annual_inflation(econ.get("IPC", {}))
    # IMACEC: indice -> var interanual
    imacec_yoy = yoy_from_index(econ.get("IMACEC", {}))
    # Salarios reales: indice -> var interanual
    salarios = to_series(load("Salarios_Reales.json")["data"])
    salarios_yoy = yoy_from_index(salarios)
    # Exportaciones: total = mineras + agro + industriales
    exp_min = to_series(load("Exportaciones_Mineras.json")["data"])
    exp_agro = to_series(load("Exportaciones_Agro.json")["data"])
    exp_ind = to_series(load("Exportaciones_Industriales.json")["data"])
    all_exp_dates = sorted(set(exp_min) | set(exp_agro) | set(exp_ind))
    exp_total = {d: (exp_min.get(d, 0) + exp_agro.get(d, 0) + exp_ind.get(d, 0))
                 for d in all_exp_dates}
    # IED
    ied = to_series(load("IED_pasivos_12m.json")["data"])

    # periodos presidenciales
    pres = json.load(open(os.path.join(DATA, "presidentes.json"), encoding="utf-8"))["presidentes"]

    result = []
    for p in pres:
        inicio = p["inicio"]
        fin = p.get("fin") or "2099-12"
        ind = {
            "inflacion_anual": avg(ipc_anual, inicio, fin),
            "pib_var_anual": avg(econ.get("PIB", {}), inicio, fin),
            "imacec_var": avg(imacec_yoy, inicio, fin),
            "desempleo": avg(econ.get("DESEMPLEO", {}), inicio, fin),
            "tpm": avg(econ.get("TPM", {}), inicio, fin),
            "usd": avg(econ.get("USD", {}), inicio, fin),
            "cobre": avg(econ.get("COBRE", {}), inicio, fin),
            "salarios_var": avg(salarios_yoy, inicio, fin),
            "exportaciones_total_mensual": avg(exp_total, inicio, fin),
            "exportaciones_mineras": avg(exp_min, inicio, fin),
            "exportaciones_agro": avg(exp_agro, inicio, fin),
            "exportaciones_industriales": avg(exp_ind, inicio, fin),
            "ied_12m": avg(ied, inicio, fin),
        }
        # contar meses de cobertura (exportaciones como proxy del comparativo completo)
        meses_exp = sum(1 for d in exp_total if inicio <= d <= fin)
        ind["meses_con_datos"] = meses_exp
        result.append({
            "id": p["id"],
            "nombre": p["nombre"],
            "partido": p.get("partido", ""),
            "coalicion": p.get("coalicion", ""),
            "inicio": inicio,
            "fin": p.get("fin"),
            "en_curso": p.get("en_curso", False),
            "color": p.get("color_hex", p.get("color", "#888")),
            "indicadores": {k: (round(v, 2) if v is not None else None) for k, v in ind.items()},
            "referencias": p.get("referencias", []),
        })

    out = {
        "metadata": {
            "titulo": "Comparacion objetiva de indicadores por periodo presidencial (Chile)",
            "fuentes": ["Banco Central de Chile (BCCh)", "INE", "prensa chilena (referencias)"],
            "generado": datetime.now().isoformat(),
            "nota": "Promedios del periodo; inflacion, IMACEC y salarios como variacion interanual promedio.",
        },
        "presidentes": result,
    }
    out_path = os.path.join(DATA, "comparativo.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Generado {out_path} con {len(result)} periodos")

    # resumen consola
    print("\nPeriodo          Inflac  PIB%   Desemp  USD    ExpMensual  IED12m")
    for r in result:
        i = r["indicadores"]
        print(f"{r['nombre'][:16]:16s} {str(i['inflacion_anual']):>6s} {str(i['pib_var_anual']):>6s} "
              f"{str(i['desempleo']):>6s} {str(i['usd']):>6s} {str(i['exportaciones_total_mensual']):>10s} "
              f"{str(i['ied_12m']):>8s}")

if __name__ == "__main__":
    main()
