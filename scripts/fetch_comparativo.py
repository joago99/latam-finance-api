#!/usr/bin/env python3
"""Fetch series adicionales para comparativo por periodo presidencial.
Series: exportaciones FOB (mineras/agro/industriales), IED, salarios reales.
"""
import json, os
from datetime import datetime
import requests

BCCH_USER = os.getenv("BCCH_USER", "joaquin.almendra@gmail.com")
BCCH_PASS = os.getenv("BCCH_PASS", "")
BASE = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"

SERIES = [
    ("Exportaciones_Mineras", "F068.B1.FLU.A.0.C.N.Z.Z.Z.Z.6.0.M", "MONTHLY", "millones USD"),
    ("Exportaciones_Agro", "F068.B1.FLU.B.0.C.N.Z.Z.Z.Z.6.0.M", "MONTHLY", "millones USD"),
    ("Exportaciones_Industriales", "F068.B1.FLU.C.0.C.N.Z.Z.Z.Z.6.0.M", "MONTHLY", "millones USD"),
    ("IED_pasivos_12m", "F068.G1.FAA.Z.0.S.P.Z.T.Z.Z.6.0.T", "QUARTERLY", "millones USD"),
    ("Salarios_Reales", "G049.RMM.IND.INE23.82.M", "MONTHLY", "indice base 2023=100"),
]


def fetch(code, first="2003-01-01"):
    params = {"user": BCCH_USER, "pass": BCCH_PASS, "function": "GetSeries",
              "timeseries": code, "firstdate": first}
    r = requests.get(BASE, params=params, timeout=90)
    r.encoding = "iso-8859-1"
    r.raise_for_status()
    d = r.json()
    if d.get("Codigo") != 0:
        raise RuntimeError(f"{code}: {d.get('Descripcion')}")
    return d


def main():
    out_dir = "data/chile/bcentral"
    os.makedirs(out_dir, exist_ok=True)
    resumen = []
    for name, code, freq, unit in SERIES:
        try:
            print(f"  fetch {name} ...", flush=True)
            d = fetch(code)
            obs = d["Series"].get("Obs") or []
            rows = [{"fecha": o["indexDateString"], "valor": o["value"]} for o in obs]
            meta = {
                "code": code,
                "name": d["Series"].get("descripEsp", name),
                "unit": unit,
                "freq": freq,
                "fetched_at": datetime.now().isoformat(),
                "first": rows[0]["fecha"] if rows else None,
                "last": rows[-1]["fecha"] if rows else None,
            }
            path = os.path.join(out_dir, f"{name}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"metadata": meta, "data": rows}, f, ensure_ascii=False)
            print(f"    ok {len(rows)} obs ({meta['first']} -> {meta['last']})")
            resumen.append({"name": name, "records": len(rows)})
        except Exception as e:
            print(f"    ERROR {name}: {e}")
    print("\nRESUMEN:")
    for r in resumen:
        print(f"  {r['name']}: {r['records']} registros")


if __name__ == "__main__":
    main()
