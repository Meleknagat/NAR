"""Clustering K-Means : regrouper les journées en profils météo, sans regarder l'étiquette.

On vérifie ensuite, après coup, quelle proportion de chaque profil a connu un feu.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from .data import LABELS

SEED = 42


def _scaled(df: pd.DataFrame, features: list[str]) -> np.ndarray:
    # Les variables n'ont pas la même échelle (°C, %, km/h, mm) : on les standardise.
    return StandardScaler().fit_transform(df[features].to_numpy(dtype=float))


def choose_k(df: pd.DataFrame, features: list[str], ks=range(2, 7)) -> pd.DataFrame:
    """Inertie (méthode du coude) et score de silhouette pour plusieurs valeurs de k."""
    X = _scaled(df, features)
    rows = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(X)
        rows.append({"k": k, "inertie": km.inertia_, "silhouette": silhouette_score(X, km.labels_)})
    return pd.DataFrame(rows)


def fit_profiles(df: pd.DataFrame, features: list[str], k: int) -> np.ndarray:
    """Numéro de profil de chaque journée, de 1 (le plus exposé au feu) à k."""
    labels = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit_predict(_scaled(df, features))
    # Les numéros de K-Means sont arbitraires : on les trie par taux de feu décroissant.
    fire_rate = pd.Series(df["fire"].to_numpy()).groupby(labels).mean()
    order = {old: new for new, old in enumerate(fire_rate.sort_values(ascending=False).index, start=1)}
    return np.array([order[label] for label in labels])


def _describe(means: pd.Series, overall: pd.DataFrame) -> str:
    """Nom lisible d'un profil, d'après l'écart de ses moyennes à la moyenne générale."""
    z = (means - overall.mean()) / overall.std()
    words = []
    if "Temperature" in z:
        words.append("chaud" if z["Temperature"] > 0.4 else "frais" if z["Temperature"] < -0.4 else "tempéré")
    if "RH" in z:
        words.append("sec" if z["RH"] < -0.4 else "humide" if z["RH"] > 0.4 else "humidité moyenne")
    if "Ws" in z:
        if z["Ws"] > 0.4:
            words.append("venté")
        elif z["Ws"] < -0.4:
            words.append("peu de vent")
    if "Rain" in z and z["Rain"] > 0.4:
        words.append("pluvieux")
    return ", ".join(words).capitalize() if words else "Profil moyen"


def profile_table(df: pd.DataFrame, features: list[str], profiles: np.ndarray) -> pd.DataFrame:
    """Une ligne par profil : nom, nombre de journées, moyennes des mesures, taux de feu."""
    data = df[features].assign(profil=profiles, feu=df["fire"].to_numpy())
    rows = []
    for p, group in data.groupby("profil"):
        means = group[features].mean()
        row = {"profil": p, "description": _describe(means, df[features]), "journées": len(group)}
        row.update({LABELS[f]: round(means[f], 1) for f in features})
        row["taux de feu (%)"] = round(100 * group["feu"].mean(), 1)
        rows.append(row)
    return pd.DataFrame(rows)


def agreement_with_fire(df: pd.DataFrame, profiles: np.ndarray) -> float:
    """Indice de Rand ajusté entre profils et étiquette feu (0 = hasard, 1 = identiques)."""
    return adjusted_rand_score(df["fire"], profiles)
