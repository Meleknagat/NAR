"""Règles d'association avec Apriori : quelles combinaisons de mesures vont avec le feu ?

Apriori travaille sur des « articles » vrais ou faux. On découpe donc chaque mesure
en trois niveaux (bas / moyen / haut, par terciles) ; la pluie devient oui / non,
car la plupart des journées n'en ont pas.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules

SHORT = {
    "Temperature": "Température",
    "RH": "Humidité",
    "Ws": "Vent",
    "Rain": "Pluie",
    "FFMC": "FFMC",
    "DMC": "DMC",
    "DC": "DC",
    "ISI": "ISI",
    "BUI": "BUI",
    "FWI": "FWI",
}
LEVELS = ["bas", "moyen", "haut"]
TARGETS = {"Feu=oui", "Feu=non"}


def discretize(df: pd.DataFrame, features: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie (tableau d'articles vrai/faux, tableau des seuils utilisés)."""
    items: dict[str, pd.Series] = {}
    bins = []
    for f in features:
        name = SHORT[f]
        if f == "Rain":
            rained = df[f] > 0
            items[f"{name}=oui"] = rained
            items[f"{name}=non"] = ~rained
            bins.append({"article": f"{name}=non", "intervalle": "0 mm"})
            bins.append({"article": f"{name}=oui", "intervalle": "> 0 mm"})
            continue
        edges = np.unique(np.quantile(df[f], [0, 1 / 3, 2 / 3, 1]))
        levels = LEVELS if len(edges) == 4 else LEVELS[: len(edges) - 1]
        cut = pd.cut(df[f], bins=edges, labels=levels, include_lowest=True)
        for i, level in enumerate(levels):
            items[f"{name}={level}"] = cut == level
            bins.append({"article": f"{name}={level}", "intervalle": f"{edges[i]:g} à {edges[i + 1]:g}"})
    items["Feu=oui"] = df["fire"] == 1
    items["Feu=non"] = df["fire"] == 0
    return pd.DataFrame(items).astype(bool), pd.DataFrame(bins)


def mine_rules(
    items: pd.DataFrame,
    min_support: float = 0.1,
    min_confidence: float = 0.8,
    max_conditions: int = 3,
) -> pd.DataFrame:
    """Règles « si conditions alors Feu=oui / Feu=non », triées par lift puis confiance."""
    frequent = apriori(items, min_support=min_support, use_colnames=True, max_len=max_conditions + 1)
    empty = pd.DataFrame(columns=["si", "alors", "conditions", "support", "confiance", "lift"])
    if frequent.empty:
        return empty
    rules = association_rules(
        frequent, metric="confidence", min_threshold=min_confidence, num_itemsets=len(items)
    )
    if rules.empty:
        return empty
    # On ne garde que les règles qui concluent sur le feu, sans parler du feu dans la condition.
    keep = rules["consequents"].apply(lambda c: len(c) == 1 and set(c) <= TARGETS) & rules[
        "antecedents"
    ].apply(lambda a: not (set(a) & TARGETS))
    rules = rules[keep]
    out = pd.DataFrame(
        {
            "si": rules["antecedents"].apply(lambda a: " ET ".join(sorted(a))),
            "alors": rules["consequents"].apply(lambda c: next(iter(c))),
            "conditions": rules["antecedents"].apply(len),
            "support": rules["support"].round(3),
            "confiance": rules["confidence"].round(3),
            "lift": rules["lift"].round(2),
        }
    )
    return out.sort_values(["alors", "lift", "confiance", "conditions"], ascending=[False, False, False, True]).reset_index(drop=True)
