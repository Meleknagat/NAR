"""Application web Nar-Risk (Streamlit).

Usage :
    streamlit run app.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from narrisk.classification import (
    SEED,
    cross_region,
    cross_validate,
    decision_path,
    feature_importances,
    fit_tree,
    make_tree,
    out_of_fold_confusion,
    predict_one,
    summarize,
    tree_as_text,
)
from narrisk.clustering import agreement_with_fire, choose_k, fit_profiles, profile_table
from narrisk.data import ALL_FEATURES, BASE_FEATURES, LABELS, REGIONS, SCENARIO_NAMES, SCENARIOS, load_dataset
from narrisk.rules import discretize, mine_rules

BLUE, ORANGE = "#257de0", "#f47230"

st.set_page_config(page_title="Nar-Risk", page_icon="🔥", layout="wide")


# ------------------------------------------------------------ calculs mis en cache


@st.cache_data
def get_data() -> pd.DataFrame:
    return load_dataset()


@st.cache_resource
def get_trees():
    df = get_data()
    return {s: fit_tree(df, SCENARIOS[s]) for s in "AB"}


@st.cache_data
def get_out_of_fold_proba() -> pd.DataFrame:
    """Probabilité de feu de chaque journée, prédite par un modèle qui ne l'a pas vue."""
    df = get_data()
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    return pd.DataFrame(
        {
            s: cross_val_predict(make_tree(), df[SCENARIOS[s]], df["fire"], cv=cv, method="predict_proba")[:, 1]
            for s in "AB"
        }
    )


@st.cache_data
def get_scenario_results():
    df = get_data()
    folds = {s: cross_validate(df, SCENARIOS[s]) for s in "AB"}
    confusion = {s: out_of_fold_confusion(df, SCENARIOS[s]) for s in "AB"}
    bej, sba = REGIONS["bejaia"], REGIONS["sidi"]
    regions = pd.DataFrame(
        [
            {"scénario": s, "entraînement": tr, "test": te,
             **{m: round(100 * v, 1) for m, v in cross_region(df, SCENARIOS[s], tr, te).items()}}
            for s in "AB"
            for tr, te in ((bej, sba), (sba, bej))
        ]
    )
    return folds, confusion, regions


@st.cache_data
def get_k_scores(with_fwi: bool) -> pd.DataFrame:
    return choose_k(get_data(), ALL_FEATURES if with_fwi else BASE_FEATURES)


@st.cache_data
def get_rules(with_fwi: bool, min_support: float, min_confidence: float, max_conditions: int):
    items, bins = discretize(get_data(), ALL_FEATURES if with_fwi else BASE_FEATURES)
    return mine_rules(items, min_support, min_confidence, max_conditions), bins


def pct(p: float) -> str:
    return f"{100 * p:.0f} %"


def show_verdict(p: float, title: str = "") -> None:
    prefix = f"**{title}** · " if title else ""
    if p >= 0.5:
        st.error(f"{prefix}🔥 Risque élevé : probabilité de feu {pct(p)}")
    else:
        st.success(f"{prefix}Risque faible : probabilité de feu {pct(p)}")


# ------------------------------------------------------------ page

try:
    df = get_data()
except FileNotFoundError:
    st.error("Les données ne sont pas encore téléchargées. Lancez : `python scripts/download_data.py`")
    st.stop()

trees = get_trees()

st.title("🔥 Nar-Risk")
st.caption(
    "Prédire les jours à risque de feu de forêt à partir de mesures météo simples · Mini-projet Data Mining 3DNI · "
    "Données : UCI, « Algerian Forest Fires Dataset » (244 journées, juin à septembre 2012)"
)

tab_pred, tab_ab, tab_km, tab_rules, tab_data = st.tabs(
    ["Prédiction", "Scénario A contre B", "Profils K-Means", "Règles Apriori", "Données"]
)

# ------------------------------------------------------------ 1. prédiction
with tab_pred:
    mode = st.radio("Valeurs à tester", ["Je règle les curseurs", "Je rejoue une journée réelle"], horizontal=True)

    if mode == "Je règle les curseurs":
        st.write(
            "Le modèle utilisé ici est l'arbre du **scénario B « capteur »** : il n'a besoin que des 4 mesures "
            "qu'un boîtier de terrain sait relever."
        )
        left, right = st.columns([1, 1], gap="large")
        with left:
            x = {}
            for f in BASE_FEATURES:
                lo, hi = float(np.floor(df[f].min())), float(np.ceil(df[f].max()))
                step, fmt = (0.1, "%.1f") if f == "Rain" else (1.0, "%d")
                x[f] = st.slider(LABELS[f], lo, hi, float(round(df[f].median(), 1)), step=step, format=fmt)
        with right:
            p = predict_one(trees["B"], BASE_FEATURES, x)
            show_verdict(p)
            st.markdown("**Pourquoi ?** Le chemin suivi dans l'arbre :")
            for i, step_text in enumerate(decision_path(trees["B"], BASE_FEATURES, x), start=1):
                st.markdown(f"{i}. {step_text}")
            st.caption("La probabilité est la part de journées avec feu dans la feuille de l'arbre où l'on arrive.")

    else:
        st.write(
            "Choisissez une journée de 2012. Pour être honnête, la prédiction vient d'un modèle entraîné **sans** "
            "cette journée (validation croisée à 5 plis)."
        )
        labels = df["date"].dt.strftime("%d/%m/%Y") + " · " + df["region"]
        idx = st.selectbox("Journée", df.index, format_func=lambda i: labels[i])
        day = df.loc[idx]
        st.dataframe(
            pd.DataFrame([{LABELS[f]: day[f] for f in ALL_FEATURES}]), hide_index=True
        )
        truth = "🔥 feu" if day["fire"] == 1 else "pas de feu"
        st.markdown(f"**Ce qui s'est réellement passé :** {truth}")
        oof = get_out_of_fold_proba()
        c1, c2 = st.columns(2)
        with c1:
            show_verdict(oof.loc[idx, "A"], "Scénario A « complet »")
        with c2:
            show_verdict(oof.loc[idx, "B"], "Scénario B « capteur »")
        with st.expander("Chemin dans l'arbre B (entraîné sur toutes les journées)"):
            for i, step_text in enumerate(decision_path(trees["B"], BASE_FEATURES, day.to_dict()), start=1):
                st.markdown(f"{i}. {step_text}")

# ------------------------------------------------------------ 2. scénarios A et B
with tab_ab:
    folds, confusion, regions = get_scenario_results()
    st.subheader("Validation croisée : 5 plis × 10 répétitions")
    st.write("Même arbre de décision, mêmes réglages : seules les variables d'entrée changent. Valeurs en %.")
    st.dataframe(
        pd.DataFrame([{"scénario": SCENARIO_NAMES[s], **summarize(folds[s])} for s in "AB"]),
        hide_index=True,
    )
    diff = folds["A"]["F1"] - folds["B"]["F1"]
    st.caption(
        f"A a un meilleur F1 que B dans {(diff > 0).sum()} plis sur {len(diff)}, B dans {(diff < 0).sum()}, "
        f"égalité dans {(diff == 0).sum()}."
    )

    st.subheader("Matrices de confusion")
    cols = st.columns(2)
    for col, s in zip(cols, "AB"):
        tn, fp, fn, tp = confusion[s].ravel()
        with col:
            st.markdown(f"**Scénario {SCENARIO_NAMES[s]}**")
            st.dataframe(
                pd.DataFrame(
                    {"prédit : pas de feu": [tn, fn], "prédit : feu": [fp, tp]},
                    index=["réel : pas de feu", "réel : feu"],
                )
            )
            st.caption(f"{fn} feu(x) manqué(s), {fp} fausse(s) alerte(s).")

    st.subheader("Test d'une région sur l'autre (%)")
    st.dataframe(regions, hide_index=True)

    st.subheader("Importance des variables dans l'arbre")
    cols = st.columns(2)
    for col, s, color in zip(cols, "AB", (BLUE, ORANGE)):
        with col:
            st.markdown(f"**Scénario {s}**")
            imp = feature_importances(trees[s], SCENARIOS[s])
            st.bar_chart(imp[imp > 0], horizontal=True, color=color, x_label="importance", y_label="")
            with st.expander("Voir l'arbre complet"):
                st.code(tree_as_text(trees[s], SCENARIOS[s]), language=None)

# ------------------------------------------------------------ 3. K-Means
with tab_km:
    st.write(
        "K-Means regroupe les journées qui se ressemblent, **sans regarder** si elles ont brûlé. "
        "On regarde ensuite le taux de feu de chaque profil."
    )
    with_fwi = st.checkbox("Ajouter les 6 indices FWI aux 4 mesures", key="km_fwi")
    features = ALL_FEATURES if with_fwi else BASE_FEATURES
    ks = get_k_scores(with_fwi)
    best_k = int(ks.loc[ks["silhouette"].idxmax(), "k"])
    c1, c2 = st.columns([1, 2], gap="large")
    with c1:
        k = st.slider("Nombre de profils k", 2, 6, best_k)
        st.caption(f"Meilleure silhouette pour k = {best_k}.")
        st.line_chart(ks.set_index("k")["silhouette"], color=BLUE, x_label="k", y_label="silhouette")
    profiles = fit_profiles(df, features, k)
    with c2:
        st.dataframe(profile_table(df, features, profiles), hide_index=True)
        st.metric("Accord profils / feu (indice de Rand ajusté)", f"{agreement_with_fire(df, profiles):.2f}")
    points = pd.DataFrame(
        {
            LABELS["Temperature"]: df["Temperature"],
            LABELS["RH"]: df["RH"],
            "profil": [f"profil {p}" for p in profiles],
        }
    )
    st.scatter_chart(points, x=LABELS["Temperature"], y=LABELS["RH"], color="profil")

# ------------------------------------------------------------ 4. Apriori
with tab_rules:
    st.write(
        "Apriori cherche les combinaisons de niveaux (bas / moyen / haut) qui reviennent souvent avec le feu, "
        "ou avec son absence."
    )
    c1, c2, c3, c4 = st.columns(4)
    min_support = c1.slider("Support minimal", 0.05, 0.5, 0.10, 0.01)
    min_confidence = c2.slider("Confiance minimale", 0.5, 1.0, 0.80, 0.01)
    max_conditions = c3.slider("Conditions au plus", 1, 4, 3)
    with_fwi_rules = c4.checkbox("Ajouter les indices FWI", key="rules_fwi")
    rules, bins = get_rules(with_fwi_rules, min_support, min_confidence, max_conditions)
    target = st.radio("Conclusion", ["Feu=oui", "Feu=non", "les deux"], horizontal=True)
    shown = rules if target == "les deux" else rules[rules["alors"] == target]
    st.markdown(f"**{len(shown)} règle(s)**, triées par lift (combien la condition augmente la probabilité).")
    st.dataframe(shown, hide_index=True)
    with st.expander("Seuils utilisés pour bas / moyen / haut"):
        st.dataframe(bins, hide_index=True)

# ------------------------------------------------------------ 5. données
with tab_data:
    region = st.radio("Région", ["Toutes", *REGIONS.values()], horizontal=True)
    view = df if region == "Toutes" else df[df["region"] == region]
    c1, c2, c3 = st.columns(3)
    c1.metric("Journées", len(view))
    c2.metric("Avec feu", int(view["fire"].sum()))
    c3.metric("Sans feu", int((1 - view["fire"]).sum()))
    st.dataframe(
        view.assign(date=view["date"].dt.date, fire=view["fire"].map({1: "feu", 0: "pas de feu"})).rename(
            columns={**LABELS, "region": "région", "fire": "classe"}
        ),
        hide_index=True,
    )
    st.download_button(
        "Télécharger ces données (CSV)", view.to_csv(index=False).encode("utf-8"), "nar-risk-donnees.csv", "text/csv"
    )
