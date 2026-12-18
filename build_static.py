"""Construye versión estática (GitHub Pages) de CápsulaData.
Sitio nuevo: página única comparativa por período presidencial.

Estructura final:
  index.html            -> comparativa (raíz)
  logo.png
  vendor/chart.umd.min.js
"""
import json, shutil, os

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")


def rel(src):
    """Rutas relativas seguras para GitHub Pages (raíz)."""
    return (src
            .replace('src="logo.png"', 'src="./logo.png"')
            .replace('src="vendor/', 'src="./vendor/'))


def main():
    os.makedirs(os.path.join(DIST, "vendor"), exist_ok=True)

    # 1) página comparativa -> index.html
    html = open(os.path.join(ROOT, "web", "comparativo", "index.html"), encoding="utf-8").read()
    html = rel(html)
    open(os.path.join(DIST, "index.html"), "w", encoding="utf-8").write(html)

    # 2) logo
    logo = os.path.join(ROOT, "web", "logo.png")
    if os.path.exists(logo):
        shutil.copy(logo, os.path.join(DIST, "logo.png"))

    # 3) chart.js
    chart = os.path.join(ROOT, "web", "vendor", "chart.umd.min.js")
    if os.path.exists(chart):
        shutil.copy(chart, os.path.join(DIST, "vendor", "chart.umd.min.js"))

    print(f"Build estático en {DIST}")
    print("  - index.html (comparativa por período presidencial)")
    print("  - logo.png")
    print("  - vendor/chart.umd.min.js")


if __name__ == "__main__":
    main()
