"""Classification feu / pas de feu : arbre de décision, scénarios A et B.

Les deux scénarios utilisent exactement le même algorithme et les mêmes réglages :
seules les variables d'entrée changent. C'est ce qui rend la comparaison honnête.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from .data import LABELS

SEED = 42
# Profondeur limitée à 4 : l'arbre reste lisible (au plus 4 conditions par décision).
TREE_PARAMS = dict(max_depth=4, min_samples_leaf=5, random_state=SEED)
METRICS = ["exactitude", "précision", "rappel", "F1"]


def make_tree() -> DecisionTreeClassifier:
    return DecisionTreeClassifier(**TREE_PARAMS)


# Modèles de comparaison (bonus) : mêmes données, même protocole.
MODELS: dict[str, Callable[[], ClassifierMixin]] = {
    "Arbre de décision": make_tree,
    "KNN (k = 5)": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)),
    "Naive Bayes": GaussianNB,
}


def scores(y_true, y_pred) -> dict[str, float]:
    """Les 4 mesures de qualité, la classe positive étant « feu »."""
    return {
        "exactitude": accuracy_score(y_true, y_pred),
        "précision": precision_score(y_true, y_pred, zero_division=0),
        "rappel": recall_score(y_true, y_pred, zero_division=0),
        "F1": f1_score(y_true, y_pred, zero_division=0),
    }


def _xy(df: pd.DataFrame, features: list[str]):
    return df[features].to_numpy(dtype=float), df["fire"].to_numpy(dtype=int)


def cross_validate(
    df: pd.DataFrame,
    features: list[str],
    factory: Callable[[], ClassifierMixin] = make_tree,
    n_splits: int = 5,
    n_repeats: int = 10,
) -> pd.DataFrame:
    """Validation croisée stratifiée à 5 plis, répétée 10 fois (50 plis au total).

    Avec 244 lignes, un seul découpage donnerait un score qui dépend beaucoup du hasard ;
    la répétition stabilise la moyenne. Renvoie un score par pli.
    """
    X, y = _xy(df, features)
    cv = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=SEED)
    rows = []
    for fold, (train, test) in enumerate(cv.split(X, y)):
        model = factory().fit(X[train], y[train])
        rows.append({"pli": fold, **scores(y[test], model.predict(X[test]))})
    return pd.DataFrame(rows)


def summarize(folds: pd.DataFrame) -> dict[str, str]:
    """« moyenne ± écart-type » pour chaque mesure, en pourcentage."""
    return {m: f"{100 * folds[m].mean():.1f} ± {100 * folds[m].std():.1f}" for m in METRICS}


def out_of_fold_confusion(
    df: pd.DataFrame, features: list[str], factory: Callable[[], ClassifierMixin] = make_tree
) -> np.ndarray:
    """Matrice de confusion où chaque journée est prédite par un modèle qui ne l'a pas vue."""
    X, y = _xy(df, features)
    y_pred = np.empty_like(y)
    for train, test in StratifiedKFold(5, shuffle=True, random_state=SEED).split(X, y):
        y_pred[test] = factory().fit(X[train], y[train]).predict(X[test])
    return confusion_matrix(y, y_pred, labels=[0, 1])


def cross_region(
    df: pd.DataFrame,
    features: list[str],
    train_region: str,
    test_region: str,
    factory: Callable[[], ClassifierMixin] = make_tree,
) -> dict[str, float]:
    """Entraîne sur une région, teste sur l'autre : le modèle se généralise-t-il ?"""
    train, test = df[df["region"] == train_region], df[df["region"] == test_region]
    model = factory().fit(*_xy(train, features))
    X_test, y_test = _xy(test, features)
    return scores(y_test, model.predict(X_test))


def fit_tree(df: pd.DataFrame, features: list[str]) -> DecisionTreeClassifier:
    """Arbre entraîné sur toutes les journées (pour l'application et l'affichage des règles)."""
    return make_tree().fit(*_xy(df, features))


def tree_as_text(model: DecisionTreeClassifier, features: list[str]) -> str:
    text = export_text(model, feature_names=[LABELS[f] for f in features], decimals=2)
    return text.replace("class: 1", "→ FEU").replace("class: 0", "→ pas de feu")


def feature_importances(model: DecisionTreeClassifier, features: list[str]) -> pd.Series:
    imp = pd.Series(model.feature_importances_, index=[LABELS[f] for f in features])
    return imp.sort_values(ascending=False)


def decision_path(model: DecisionTreeClassifier, features: list[str], x: dict[str, float]) -> list[str]:
    """Les conditions suivies dans l'arbre pour une journée, en clair.

    Exemple : ["Pluie (mm) = 0 ≤ 0.05", "Température (°C) = 36 > 30.5"]
    """
    tree = model.tree_
    node, steps = 0, []
    while tree.children_left[node] != tree.children_right[node]:  # tant que ce n'est pas une feuille
        name = features[tree.feature[node]]
        threshold, value = tree.threshold[node], x[name]
        # Les seuils sont des milieux entre deux valeurs (ex. 0.05 mm) : 2 décimales, sans zéros inutiles.
        value_txt, threshold_txt = f"{round(value, 2):g}", f"{round(threshold, 2):g}"
        if value <= threshold:
            steps.append(f"{LABELS[name]} = {value_txt} ≤ {threshold_txt}")
            node = tree.children_left[node]
        else:
            steps.append(f"{LABELS[name]} = {value_txt} > {threshold_txt}")
            node = tree.children_right[node]
    return steps


def predict_one(model: DecisionTreeClassifier, features: list[str], x: dict[str, float]) -> float:
    """Probabilité de feu pour une journée décrite par un dictionnaire {variable: valeur}."""
    row = np.array([[x[f] for f in features]], dtype=float)
    return float(model.predict_proba(row)[0, list(model.classes_).index(1)])
