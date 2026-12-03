"""Gráficas y tests estadísticos de los experimentos (lee lo que guarda el script 10).

Tests, para cada p por separado:
  - Kruskal-Wallis: ¿hay algún método distinto de los demás?
  - Wilcoxon de suma de rangos (= Mann-Whitney U), bilateral, para cada pareja.
    No paramétrico (los gaps no son normales: muchos ceros, la voraz es constante)
    y NO emparejado: cada p es una única instancia y la semilla k de un método no
    tiene relación con la semilla k de otro, así que las 30 ejecuciones de cada
    método son muestras independientes (por eso no se usa el Wilcoxon de rangos
    con signo ni Friedman, que necesitan datos emparejados).
  - Corrección de Holm sobre las comparaciones de cada p.
  - Tamaño del efecto A12 de Vargha-Delaney: probabilidad de que una ejecución de
    A dé MENOR coste que una de B (0,5 = empate; empates cuentan la mitad).

Guarda:
  results/resumen_metodos.csv    gap, evaluaciones y tiempo por método y p
  results/tests_estadisticos.csv una fila por p y pareja de métodos
  figures/cajas_gap.png          gap por método (sin el azar: aplastaría al resto)
  figures/convergencia.png       mediana del mejor gap frente a evaluaciones,
                                 con banda del 25 % al 75 % de las 30 semillas

Uso: python scripts/12_graficas.py
"""

import sys
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # solo guardar ficheros, sin abrir ventanas
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.modelo import cargar_datos, coste_pmediana  # noqa: E402

RESULTADOS = RAIZ / "results"
FIGURAS = RAIZ / "figures"
ALFA = 0.05

# Cada método tiene siempre el mismo color (paleta comprobada para daltonismo).
# El azar va en gris: es la referencia, no un competidor.
COLORES = {
    "azar": "#898781",
    "voraz": "#2a78d6",
    "BL-azar": "#eb6834",
    "BL-voraz": "#1baf7a",
    "RS": "#eda100",
    "AG": "#e87ba4",
}
TINTA, TINTA_2, EJE, REJILLA = "#0b0b0b", "#52514e", "#c3c2b7", "#e1e0d9"

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9,
    "text.color": TINTA, "axes.labelcolor": TINTA_2,
    "axes.edgecolor": EJE, "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": REJILLA, "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "xtick.color": TINTA_2, "ytick.color": TINTA_2,
    "xtick.labelcolor": TINTA_2, "ytick.labelcolor": TINTA_2,
    "savefig.dpi": 200, "figure.facecolor": "white",
})


# ---------------------------------------------------------------- estadística

def a12(costes_a, costes_b):
    """Vargha-Delaney A12 para minimizar: P(coste A < coste B) + 0,5·P(empate)."""
    a = np.asarray(costes_a)[:, None]
    b = np.asarray(costes_b)[None, :]
    return float(((a < b).sum() + 0.5 * (a == b).sum()) / (a.size * b.size))


def holm(p_valores):
    """Corrección de Holm: el menor p-valor se multiplica por m, el siguiente por m-1...
    y se fuerza que los ajustados no bajen al avanzar (y no pasen de 1)."""
    p = np.asarray(p_valores, dtype=float)
    m = len(p)
    ajustados = np.empty(m)
    acumulado = 0.0
    for rango, i in enumerate(np.argsort(p)):
        acumulado = max(acumulado, (m - rango) * p[i])
        ajustados[i] = min(1.0, acumulado)
    return ajustados


def tests(df, metodos):
    """Kruskal-Wallis y Mann-Whitney por parejas (con Holm y A12) para cada p."""
    filas, kruskal = [], []
    for p, grupo in df.groupby("p"):
        costes = {m: grupo.loc[grupo.metodo == m, "coste"].to_numpy() for m in metodos}
        h, p_kw = stats.kruskal(*costes.values())
        kruskal.append(dict(p=p, H=h, p_valor=p_kw))

        filas_p = []
        for a, b in combinations(metodos, 2):
            if np.ptp(np.r_[costes[a], costes[b]]) == 0:  # todo idéntico: no hay diferencia
                u, p_mw = np.nan, 1.0
            else:
                u, p_mw = stats.mannwhitneyu(costes[a], costes[b], alternative="two-sided")
            filas_p.append(dict(p=p, metodo_a=a, metodo_b=b, U=u, p_valor=p_mw,
                                A12=a12(costes[a], costes[b])))
        for fila, p_holm in zip(filas_p, holm([f["p_valor"] for f in filas_p])):
            fila["p_holm"] = p_holm
            if p_holm >= ALFA:
                fila["resultado"] = "sin diferencia significativa"
            else:
                fila["resultado"] = f"mejor {fila['metodo_a'] if fila['A12'] > 0.5 else fila['metodo_b']}"
        filas += filas_p
    return pd.DataFrame(kruskal), pd.DataFrame(filas)


# ------------------------------------------------------------------- gráficas

def optimos_exactos(ps):
    """Igual que en el script 10: óptimo recalculado desde columnas_abiertas."""
    w, t, _, _ = cargar_datos()
    tabla = pd.read_csv(RAIZ / "data" / "processed" / "optimo_pmediana.csv").set_index("p")
    return {p: coste_pmediana(w, t, [int(j) for j in tabla.loc[p, "columnas_abiertas"].split()])
            for p in ps}


def grafica_cajas(df, metodos, ps):
    """Un panel por p; una caja por método con sus 30 ejecuciones encima."""
    sin_azar = [m for m in metodos if m != "azar"]
    fig, ejes = plt.subplots(1, len(ps), figsize=(10, 3.8), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.82, bottom=0.2, wspace=0.08)
    jitter = np.random.default_rng(0)  # solo para separar puntos; fijo = misma figura
    for ax, p in zip(ejes, ps):
        datos = [df[(df.p == p) & (df.metodo == m)].gap_pct.to_numpy() for m in sin_azar]
        cajas = ax.boxplot(datos, widths=0.55, patch_artist=True, showfliers=False,
                           medianprops=dict(color=TINTA, linewidth=1.5))
        for k, m in enumerate(sin_azar):
            color = COLORES.get(m, "#6250d6")
            cajas["boxes"][k].set(facecolor=color + "33", edgecolor=color, linewidth=1)
            for parte in ("whiskers", "caps"):
                for linea in cajas[parte][2 * k:2 * k + 2]:
                    linea.set(color=color, linewidth=1)
            x = k + 1 + jitter.uniform(-0.17, 0.17, len(datos[k]))
            ax.scatter(x, datos[k], s=14, color=color, edgecolors="white",
                       linewidths=0.5, alpha=0.85, zorder=3)
        ax.set_xticks(range(1, len(sin_azar) + 1), sin_azar, rotation=25)
        ax.set_title(f"p = {p}", color=TINTA, fontsize=10)
        ax.axhline(0, color=EJE, linewidth=0.8, zorder=1)
    ejes[0].set_ylabel("Gap respecto al óptimo (%)")
    fig.suptitle("Gap de cada método en 30 ejecuciones (máx. 20.000 evaluaciones)",
                 x=0.07, ha="left", fontsize=11)
    fig.text(0.07, 0.885, "Cada punto es una ejecución; la línea negra es la mediana. "
             "El azar (gap del 10-27 %) no se muestra para no aplastar la escala.",
             color=TINTA_2, fontsize=8.5)
    fig.savefig(FIGURAS / "cajas_gap.png")
    plt.close(fig)


def separar_etiquetas(ax, ys, min_px=11):
    """Mueve las etiquetas (en datos) para que queden al menos min_px píxeles separadas."""
    trans = ax.transData
    px = np.array([trans.transform((1000, y))[1] for y in ys])
    orden = np.argsort(px)
    pos = px[orden].copy()
    for k in range(1, len(pos)):
        pos[k] = max(pos[k], pos[k - 1] + min_px)
    nuevas = np.empty_like(px)
    nuevas[orden] = pos
    return [trans.inverted().transform((1000, v))[1] for v in nuevas]


def grafica_convergencia(conv, metodos, ps, optimos):
    """Un panel por p: mediana del mejor gap y banda del 25 % al 75 % de las semillas."""
    fig, ejes = plt.subplots(len(ps), 1, figsize=(8, 9.5), sharex=True)
    fig.subplots_adjust(left=0.1, right=0.86, top=0.86, bottom=0.06, hspace=0.22)
    for ax, p in zip(ejes, ps):
        finales = []
        for m in metodos:
            tabla = (conv[(conv.p == p) & (conv.metodo == m)]
                     .pivot(index="semilla", columns="evals", values="mejor_coste"))
            gaps = 100 * (tabla.to_numpy() - optimos[p]) / optimos[p]
            evals = tabla.columns.to_numpy()
            q25, mediana, q75 = np.percentile(gaps, [25, 50, 75], axis=0)
            color = COLORES.get(m, "#6250d6")
            # La voraz va encima: BL-voraz coincide con ella hasta que termina y la taparía
            capa = 4 if m == "voraz" else 2
            ax.fill_between(evals, q25, q75, color=color, alpha=0.15, linewidth=0, zorder=capa)
            ax.plot(evals, mediana, color=color, linewidth=2, label=m, zorder=capa)
            finales.append((m, mediana[-1]))

        ax.set_xscale("log")
        ax.set_yscale("symlog", linthresh=0.1)  # lineal en [0, 0,1] %, logarítmica encima
        ax.set_ylim(0, 500)
        ax.set_xlim(evals[0], evals[-1])
        ax.set_yticks([0, 0.1, 1, 10, 100], ["0", "0,1", "1", "10", "100"])
        ax.grid(True, axis="x", which="major")
        ax.set_ylabel("Gap (%)")
        ax.set_title(f"p = {p}", loc="left", color=TINTA, fontsize=10)

        # Etiquetas al final de cada línea (el nombre no depende solo del color)
        mezcla = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
        ys = separar_etiquetas(ax, [y for _, y in finales])
        for (m, _), y in zip(finales, ys):
            ax.plot(1.015, y, "s", ms=5, color=COLORES.get(m, "#6250d6"),
                    transform=mezcla, clip_on=False)
            ax.text(1.03, y, m, transform=mezcla, va="center", fontsize=8.5, color=TINTA)

    ejes[-1].set_xlabel("Evaluaciones de la función objetivo (escala logarítmica)")
    fig.suptitle("Convergencia: mejor gap encontrado frente a evaluaciones",
                 x=0.1, ha="left", fontsize=11)
    fig.text(0.1, 0.925, "Línea: mediana de 30 ejecuciones; banda: del 25 % al 75 %. "
             "Eje vertical lineal hasta 0,1 % y logarítmico por encima.\n"
             "BL-voraz coincide con la voraz hasta que esta termina; si un método para "
             "antes, su línea sigue en horizontal.",
             color=TINTA_2, fontsize=8.5, va="center", linespacing=1.5)
    fig.legend(*ejes[0].get_legend_handles_labels(), loc="upper left", ncol=len(metodos),
               frameon=False, fontsize=8.5, bbox_to_anchor=(0.095, 0.905))
    fig.savefig(FIGURAS / "convergencia.png")
    plt.close(fig)


# ----------------------------------------------------------------------- main

def main():
    df = pd.read_csv(RESULTADOS / "experimentos.csv")
    conv = pd.read_csv(RESULTADOS / "convergencia.csv")
    # Métodos en un orden fijo; si aparece uno nuevo (p. ej. el genético) va al final
    metodos = [m for m in COLORES if m in set(df.metodo)]
    metodos += sorted(set(df.metodo) - set(metodos))
    ps = sorted(df.p.unique())

    resumen = (df.groupby(["p", "metodo"], sort=False)
                 .agg(gap_medio=("gap_pct", "mean"), gap_mediana=("gap_pct", "median"),
                      gap_desv=("gap_pct", "std"), gap_min=("gap_pct", "min"),
                      gap_max=("gap_pct", "max"),
                      en_optimo=("gap_pct", lambda g: int((g < 1e-6).sum())),
                      evals_medio=("evals", "mean"), tiempo_medio_s=("tiempo_s", "mean"))
                 .reset_index())
    resumen.to_csv(RESULTADOS / "resumen_metodos.csv", index=False)

    kruskal, parejas = tests(df, metodos)
    parejas.to_csv(RESULTADOS / "tests_estadisticos.csv", index=False)

    pd.set_option("display.width", 200)
    print("Kruskal-Wallis (¿algún método distinto?):")
    print(kruskal.to_string(index=False, float_format=lambda x: f"{x:.3g}"))
    print("\nMann-Whitney por parejas (Holm), A12 = P(A da menor coste que B):")
    print(parejas.drop(columns="U").to_string(index=False, float_format=lambda x: f"{x:.3g}"))

    FIGURAS.mkdir(exist_ok=True)
    grafica_cajas(df, metodos, ps)
    grafica_convergencia(conv, metodos, ps, optimos_exactos(ps))
    print(f"\nGuardado: {RESULTADOS / 'resumen_metodos.csv'}, {RESULTADOS / 'tests_estadisticos.csv'},")
    print(f"          {FIGURAS / 'cajas_gap.png'}, {FIGURAS / 'convergencia.png'}")


if __name__ == "__main__":
    main()
