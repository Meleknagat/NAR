"""Lance toutes les expériences de Nar-Risk et écrit les résultats dans results/.

Usage :
    python run_experiments.py

Produit :
    results/RESULTATS.md          le résumé de tous les résultats (tableaux)
    results/*.csv                 les tableaux bruts
    results/arbre_A.txt, arbre_B.txt   les arbres de décision en texte
    results/figures/*.png         les graphiques
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.tree import plot_tree

from narrisk.classification import (
    METRICS,
    MODELS,
    TREE_PARAMS,
    cross_region,
    cross_validate,
    feature_importances,
    fit_tree,
    out_of_fold_confusion,
    summarize,
    tree_as_text,
)
from narrisk.clustering import agreement_with_fire, choose_k, fit_profiles, profile_table
from narrisk.data import (
    ALL_FEATURES,
    BASE_FEATURES,
    LABELS,
    REGIONS,
    SCENARIO_NAMES,
    SCENARIOS,
    load_raw,
    save_clean,
)
from narrisk.rules import discretize, mine_rules

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
FIG = OUT / "figures"

# Palette catégorielle validée (contraste et daltonisme) : bleu puis orange.
BLUE, ORANGE = "#257de0", "#f47230"
# Profils K-Means : d'autres teintes, pour ne pas confondre avec bleu = pas de feu / orange = feu.
PROFILE_COLORS = ["#00b894", "#6a4ce2", "#f2a600", "#ee7fac", "#008a17", "#ec4647"]
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
CLASS_COLORS = {0: BLUE, 1: ORANGE}
CLASS_NAMES = {0: "pas de feu", 1: "feu"}

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": INK2,
        "axes.edgecolor": GRID,
        "axes.titleweight": "bold",
        "axes.titlesize": 13,
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "legend.frameon": False,
    }
)


def md_table(df: pd.DataFrame) -> str:
    """Tableau Markdown sans dépendance supplémentaire."""
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(" --- " for _ in cols) + "|"]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in row.tolist()) + " |")
    return "\n".join(lines)


def save(fig, name: str) -> None:
    fig.savefig(FIG / name)
    plt.close(fig)


# ---------------------------------------------------------------- graphiques


def fig_classes(df: pd.DataFrame) -> None:
    counts = df.groupby(["region", "fire"]).size().unstack(fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    x = np.arange(len(counts))
    width = 0.36
    for i, cls in enumerate([0, 1]):
        bars = ax.bar(x + (i - 0.5) * (width + 0.02), counts[cls], width, color=CLASS_COLORS[cls], label=CLASS_NAMES[cls])
        ax.bar_label(bars, padding=3, color=INK)
    ax.set_xticks(x, counts.index)
    ax.set_ylabel("journées")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    ax.set_title("Journées avec et sans feu, par région")
    save(fig, "classes_par_region.png")


def fig_correlations(corr: pd.Series) -> None:
    corr = corr.sort_values()
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh([LABELS[f] for f in corr.index], corr.values, color=ORANGE, height=0.6)
    for y, v in enumerate(corr.values):
        ax.text(v + (0.02 if v >= 0 else -0.02), y, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", color=INK, fontsize=10)
    ax.axvline(0, color=INK2, linewidth=1)
    ax.set_xlim(-1, 1)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("corrélation avec la classe « feu »")
    ax.set_title("Quelles variables vont avec le feu ?")
    save(fig, "correlations_avec_feu.png")


def fig_base_by_class(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.6))
    for ax, f in zip(axes, BASE_FEATURES):
        data = [df.loc[df["fire"] == c, f] for c in (0, 1)]
        box = ax.boxplot(data, patch_artist=True, widths=0.55, medianprops={"color": INK})
        for patch, c in zip(box["boxes"], (0, 1)):
            patch.set_facecolor(CLASS_COLORS[c])
            patch.set_edgecolor("white")
        ax.set_xticks([1, 2], [CLASS_NAMES[0], CLASS_NAMES[1]])
        ax.set_title(LABELS[f], fontsize=11)
        ax.grid(axis="x", visible=False)
    fig.suptitle("Les 4 mesures du scénario B, selon la classe", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, "mesures_par_classe.png")


def fig_scenarios(folds: dict[str, pd.DataFrame]) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(METRICS))
    width = 0.36
    for i, (s, color) in enumerate(zip("AB", (BLUE, ORANGE))):
        means = [100 * folds[s][m].mean() for m in METRICS]
        stds = [100 * folds[s][m].std() for m in METRICS]
        bars = ax.bar(x + (i - 0.5) * (width + 0.02), means, width, yerr=stds, color=color,
                      error_kw={"ecolor": INK2, "capsize": 3, "linewidth": 1}, label=f"Scénario {SCENARIO_NAMES[s]}")
        ax.bar_label(bars, labels=[f"{m:.1f}" for m in means], padding=6, fontsize=9, color=INK)
    ax.set_xticks(x, METRICS)
    ax.set_ylim(0, 110)
    ax.set_ylabel("% (moyenne sur 50 plis)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)
    ax.set_title("Scénario A « complet » contre scénario B « capteur »")
    save(fig, "scenarios_A_B.png")


def fig_tree(model, features: list[str], name: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(28, 10))
    plot_tree(model, feature_names=[LABELS[f] for f in features], class_names=["pas de feu", "feu"],
              filled=False, rounded=True, impurity=False, proportion=True, fontsize=10, ax=ax)
    ax.set_title(title)
    save(fig, name)


def fig_importances(importances: dict[str, pd.Series]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, (s, color) in zip(axes, zip("AB", (BLUE, ORANGE))):
        imp = importances[s][importances[s] > 0].sort_values()
        ax.barh(imp.index, imp.values, color=color, height=0.6)
        ax.set_xlim(0, 1)
        ax.grid(axis="y", visible=False)
        ax.set_title(f"Scénario {s}", fontsize=11)
        ax.set_xlabel("importance dans l'arbre")
    fig.suptitle("Les variables qui comptent pour l'arbre de décision", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, "importances.png")


def fig_kmeans(ks: pd.DataFrame, df: pd.DataFrame, profiles: np.ndarray, k: int) -> None:
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.plot(ks["k"], ks["silhouette"], color=BLUE, linewidth=2, marker="o", markersize=8)
    ax.set_xticks(ks["k"])
    ax.set_xlabel("nombre de profils k")
    ax.set_ylabel("silhouette")
    ax.set_title("Choix de k : score de silhouette (plus haut = mieux)")
    save(fig, "kmeans_choix_k.png")

    fig, ax = plt.subplots(figsize=(7.5, 5))
    for p in range(1, k + 1):
        for cls, filled in ((1, True), (0, False)):
            sel = (profiles == p) & (df["fire"].to_numpy() == cls)
            color = PROFILE_COLORS[(p - 1) % len(PROFILE_COLORS)]
            ax.scatter(df.loc[sel, "Temperature"], df.loc[sel, "RH"], s=42,
                       facecolors=color if filled else "white", edgecolors=color, linewidths=1.6,
                       label=f"profil {p} · {CLASS_NAMES[cls]}")
    ax.set_xlabel(LABELS["Temperature"])
    ax.set_ylabel(LABELS["RH"])
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1), fontsize=9)
    ax.set_title(f"Profils K-Means (k = {k}) : rond plein = feu, rond vide = pas de feu")
    save(fig, "kmeans_profils.png")


# ---------------------------------------------------------------- programme


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    md: list[str] = ["# Résultats de Nar-Risk", "", "Fichier généré par `python run_experiments.py`.", ""]

    # 1. Données ------------------------------------------------------------
    df, report = load_raw()
    clean_path = save_clean(df)
    print(f"Lignes lues : {report.rows_read} · gardées : {report.rows_kept}")
    for r in report.repaired:
        print("  réparée :", r)
    for r in report.dropped:
        print("  écartée :", r)
    counts = df.groupby("region")["fire"].agg(journées="size", feu="sum")
    counts["pas de feu"] = counts["journées"] - counts["feu"]
    md += ["## 1. Données", "",
           f"{report.rows_read} lignes lues, {report.rows_kept} gardées. "
           f"Réparées : {len(report.repaired)}. Écartées : {len(report.dropped)}.", ""]
    md += [f"- {r}" for r in report.repaired + report.dropped] + [""]
    md += [md_table(counts.reset_index().rename(columns={"region": "région"})), ""]
    print(f"Données propres : {clean_path.relative_to(ROOT)}")

    corr = df[ALL_FEATURES + ["fire"]].corr()["fire"].drop("fire")
    fig_classes(df)
    fig_correlations(corr)
    fig_base_by_class(df)
    corr_table = corr.sort_values(ascending=False).round(2).rename("corrélation avec feu").reset_index()
    corr_table["index"] = corr_table["index"].map(LABELS)
    md += ["### Corrélation de chaque variable avec la classe « feu »", "",
           md_table(corr_table.rename(columns={"index": "variable"})), ""]

    # 2. Scénarios A et B ---------------------------------------------------
    folds = {s: cross_validate(df, SCENARIOS[s]) for s in "AB"}
    table = pd.DataFrame([{"scénario": SCENARIO_NAMES[s], **summarize(folds[s])} for s in "AB"])
    diff = folds["A"]["F1"] - folds["B"]["F1"]
    wins = f"A a un meilleur F1 que B dans {(diff > 0).sum()} plis sur {len(diff)}, B dans {(diff < 0).sum()}, égalité dans {(diff == 0).sum()}."
    print("\nArbre de décision, validation croisée 5 plis × 10 répétitions (%) :")
    print(table.to_string(index=False))
    print(wins)
    md += ["## 2. Scénario A contre scénario B (arbre de décision)", "",
           f"Arbre de décision {TREE_PARAMS}. Validation croisée stratifiée à 5 plis, répétée 10 fois "
           "(50 plis). Valeurs en %, moyenne ± écart-type. Classe positive : feu.", "",
           md_table(table), "", wins, ""]

    for s in "AB":
        tn, fp, fn, tp = out_of_fold_confusion(df, SCENARIOS[s]).ravel()
        md += [f"Matrice de confusion, scénario {s} (5 plis, chaque journée prédite une fois) : "
               f"{tp} feux détectés, {fn} feux manqués, {fp} fausses alertes, {tn} jours calmes reconnus.", ""]
    fig_scenarios(folds)
    pd.concat({s: folds[s] for s in "AB"}, names=["scénario"]).to_csv(OUT / "scenarios_plis.csv")

    # 3. Test d'une région sur l'autre --------------------------------------
    bej, sba = REGIONS["bejaia"], REGIONS["sidi"]
    rows = []
    for s in "AB":
        for tr, te in ((bej, sba), (sba, bej)):
            sc = cross_region(df, SCENARIOS[s], tr, te)
            rows.append({"scénario": s, "entraînement": tr, "test": te, **{m: f"{100 * v:.1f}" for m, v in sc.items()}})
    region_table = pd.DataFrame(rows)
    region_table.to_csv(OUT / "test_inter_regions.csv", index=False)
    print("\nTest inter-régions (%) :")
    print(region_table.to_string(index=False))
    md += ["## 3. Test d'une région sur l'autre", "",
           "Le modèle est entraîné sur toutes les journées d'une région et testé sur l'autre.", "",
           md_table(region_table), ""]

    # 4. Bonus : autres classifieurs ----------------------------------------
    rows = []
    for name, factory in MODELS.items():
        for s in "AB":
            rows.append({"modèle": name, "scénario": s, **summarize(cross_validate(df, SCENARIOS[s], factory))})
    bonus = pd.DataFrame(rows)
    bonus.to_csv(OUT / "comparaison_modeles.csv", index=False)
    print("\nComparaison de modèles (%) :")
    print(bonus.to_string(index=False))
    md += ["## 4. Bonus : arbre de décision, KNN et Naive Bayes", "", "Même protocole que la partie 2.", "",
           md_table(bonus), ""]

    # 5. Arbres entraînés sur toutes les données ----------------------------
    trees = {s: fit_tree(df, SCENARIOS[s]) for s in "AB"}
    importances = {s: feature_importances(trees[s], SCENARIOS[s]) for s in "AB"}
    for s in "AB":
        (OUT / f"arbre_{s}.txt").write_text(tree_as_text(trees[s], SCENARIOS[s]), encoding="utf-8")
        fig_tree(trees[s], SCENARIOS[s], f"arbre_{s}.png", f"Arbre de décision, scénario {SCENARIO_NAMES[s]}")
    fig_importances(importances)
    md += ["## 5. Les arbres de décision", "",
           "Entraînés sur les 244 journées. Texte complet : `results/arbre_A.txt` et `results/arbre_B.txt`.", ""]
    for s in "AB":
        imp = importances[s][importances[s] > 0].round(3).rename("importance").reset_index()
        md += [f"### Scénario {SCENARIO_NAMES[s]}", "", "```", tree_as_text(trees[s], SCENARIOS[s]).rstrip(), "```", "",
               md_table(imp.rename(columns={"index": "variable"})), ""]

    # 6. K-Means ------------------------------------------------------------
    ks = choose_k(df, BASE_FEATURES)
    k = int(ks.loc[ks["silhouette"].idxmax(), "k"])
    profiles = fit_profiles(df, BASE_FEATURES, k)
    prof = profile_table(df, BASE_FEATURES, profiles)
    ari = agreement_with_fire(df, profiles)
    prof.to_csv(OUT / "kmeans_profils.csv", index=False)
    fig_kmeans(ks, df, profiles, k)
    print(f"\nK-Means sur les 4 mesures : k = {k} (meilleure silhouette), Rand ajusté avec le feu = {ari:.2f}")
    print(prof.to_string(index=False))
    ks_md = ks.assign(inertie=ks["inertie"].round(1), silhouette=ks["silhouette"].round(3))
    md += ["## 6. Profils météo trouvés par K-Means", "",
           "K-Means sur les 4 mesures standardisées, sans l'étiquette feu. "
           f"k = {k} est retenu car il a la meilleure silhouette.", "", md_table(ks_md), "",
           md_table(prof), "",
           f"Indice de Rand ajusté entre profils et étiquette feu : {ari:.2f} (0 = hasard, 1 = identiques).", ""]

    # 7. Apriori ------------------------------------------------------------
    items, bins = discretize(df, BASE_FEATURES)
    rules = mine_rules(items, min_support=0.1, min_confidence=0.8)
    rules.to_csv(OUT / "regles_apriori.csv", index=False)
    print(f"\nApriori (support ≥ 0.10, confiance ≥ 0.80) : {len(rules)} règles vers Feu=oui / Feu=non")
    print(rules.head(12).to_string(index=False))
    md += ["## 7. Règles d'association (Apriori)", "",
           "Mesures découpées en terciles (bas / moyen / haut) ; pluie = oui / non.", "",
           md_table(bins), "",
           f"Support minimal 0.10, confiance minimale 0.80, au plus 3 conditions : {len(rules)} règles. "
           "Les 15 premières par lift :", "", md_table(rules.head(15)), ""]

    (OUT / "RESULTATS.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nRésumé écrit dans {(OUT / 'RESULTATS.md').relative_to(ROOT)} ; figures dans {FIG.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
