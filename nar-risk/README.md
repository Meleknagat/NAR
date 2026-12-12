# 🔥 Nar-Risk : prédire les jours à risque de feu de forêt

Mini-projet Data Mining · 3DNI · 2026
Équipe : [Nom 1] · [Nom 2] · [Nom 3]

« Nar » veut dire « feu » en arabe. Nar-Risk apprend, à partir de journées passées, à reconnaître une journée à risque de feu de forêt. Il répond à une question précise :

> **Avec seulement 4 mesures qu'un petit capteur sait faire (température, humidité, vent, pluie), peut-on prédire un jour à risque aussi bien qu'avec les indices météo complets ?**

Le projet compare deux scénarios avec le même algorithme et les mêmes réglages :

| | Scénario A « complet » | Scénario B « capteur » |
| --- | --- | --- |
| Variables d'entrée | 4 mesures + 6 indices du système canadien FWI | 4 mesures brutes |
| Qui peut les fournir ? | un service météo | un simple boîtier IoT |
| Algorithme | arbre de décision | le même, mêmes réglages |

## Algorithmes de Data Mining utilisés

| Algorithme | Type | Rôle dans le projet | Code |
| --- | --- | --- | --- |
| Arbre de décision | classification | **prédire** feu / pas de feu, et expliquer la décision par des règles lisibles | `narrisk/classification.py` |
| K-Means | clustering | **découvrir** des profils de journées météo sans regarder l'étiquette, puis vérifier quels profils brûlent | `narrisk/clustering.py` |
| Apriori | règles d'association | **confirmer** les combinaisons de mesures qui vont avec le feu (support, confiance, lift) | `narrisk/rules.py` |
| KNN, Naive Bayes | classification (bonus) | comparer l'arbre à d'autres classifieurs avec le même protocole | `narrisk/classification.py` |

## Données

Jeu de données public **« Algerian Forest Fires Dataset »**, dépôt UCI Machine Learning Repository :
<https://archive.ics.uci.edu/dataset/547/algerian+forest+fires+dataset>

- 244 journées, de juin à septembre 2012, dans 2 régions d'Algérie (Béjaïa et Sidi Bel-Abbès, 122 journées chacune)
- 138 journées avec feu, 106 sans feu
- 10 variables : température (°C), humidité relative (%), vent (km/h), pluie (mm) et les 6 indices FWI (FFMC, DMC, DC, ISI, BUI, FWI)

Le fichier d'origine empile les deux régions avec des lignes de titre, des espaces parasites dans les noms de colonnes et les classes, et une ligne qui a perdu une virgule (« 14.6 9 »). `narrisk/data.py` lit le fichier ligne par ligne, ajoute la région et répare cette ligne : les 244 journées sont gardées.

## Installation

Prérequis : Python 3.10 ou plus récent.

```bash
git clone <lien-du-dépôt>
cd nar-risk
python -m venv .venv
```

Activer l'environnement :

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate
```

Installer les dépendances (pandas, numpy, scikit-learn, mlxtend, matplotlib, streamlit) :

```bash
pip install -r requirements.txt
```

## Utilisation

1. Télécharger les données (un fichier CSV d'environ 15 Ko) :

   ```bash
   python scripts/download_data.py
   ```

2. Lancer toutes les expériences ; les tableaux et graphiques sont écrits dans `results/` :

   ```bash
   python run_experiments.py
   ```

3. Lancer l'application web, qui s'ouvre sur <http://localhost:8501> :

   ```bash
   streamlit run app.py
   ```

## Démarche

1. **Préparer** : fusionner les 2 régions, nettoyer, réparer la ligne abîmée.
2. **Explorer** : répartition des classes, corrélations, distributions des mesures selon la classe.
3. **Modéliser** : arbre de décision (scénarios A et B), K-Means, Apriori.
4. **Évaluer** :
   - validation croisée stratifiée à 5 plis, répétée 10 fois (50 plis), avec exactitude, précision, rappel et F1 ;
   - priorité au **rappel** sur la classe feu, car rater un vrai jour à risque coûte plus cher qu'une fausse alerte ;
   - test d'une région sur l'autre : entraîner sur Béjaïa, tester sur Sidi Bel-Abbès, et inversement.
5. **Restituer** : application Streamlit et ce README.

## Résultats

Tous les chiffres ci-dessous sont produits par `python run_experiments.py`. Le détail complet est dans [`results/RESULTATS.md`](results/RESULTATS.md).

### Réponse à la question

**Non, 4 mesures seules ne suffisent pas à égaler les indices complets, mais elles donnent déjà une alerte utile.**

| Scénario (arbre de décision) | Exactitude | Précision | Rappel | F1 |
| --- | --- | --- | --- | --- |
| A « complet » (4 mesures + 6 indices FWI) | 96,7 ± 2,1 | 96,8 ± 2,8 | 97,5 ± 3,9 | 97,1 ± 1,9 |
| B « capteur » (4 mesures seulement) | 83,9 ± 4,8 | 84,2 ± 5,5 | 88,8 ± 6,3 | 86,2 ± 4,1 |

*Valeurs en %, moyenne ± écart-type sur 50 plis (validation croisée stratifiée 5 plis × 10 répétitions).*

- A obtient un meilleur F1 que B dans **50 plis sur 50** : l'écart est net.
- Sur les 244 journées, A manque 3 feux et donne 4 fausses alertes ; B manque 16 feux et donne 25 fausses alertes.
- Le scénario B détecte quand même près de 9 jours à risque sur 10 (rappel 88,8 %).

![Scénario A contre scénario B](results/figures/scenarios_A_B.png)

### Pourquoi un tel écart ?

L'arbre du scénario A tient presque en **une seule règle : FFMC > 80,15 → feu** (importance de FFMC : 0,97). Le FFMC (indice d'humidité des combustibles fins) cumule la météo des jours précédents, alors que les 4 mesures ne décrivent que l'instant présent. C'est aussi la variable la plus corrélée au feu (+0,77, contre +0,52 pour la température et −0,44 pour l'humidité).

![Corrélations avec le feu](results/figures/correlations_avec_feu.png)

L'arbre du scénario B commence par la pluie (« a-t-il plu ? »), puis regarde la température et l'humidité :

![Arbre de décision du scénario B](results/figures/arbre_B.png)

### Test d'une région sur l'autre

| Scénario | Entraînement → test | Exactitude | Rappel | F1 |
| --- | --- | --- | --- | --- |
| A | Béjaïa → Sidi Bel-Abbès | 97,5 | 97,5 | 98,1 |
| A | Sidi Bel-Abbès → Béjaïa | 96,7 | 100,0 | 96,7 |
| B | Béjaïa → Sidi Bel-Abbès | 73,0 | 67,1 | 76,3 |
| B | Sidi Bel-Abbès → Béjaïa | 82,0 | 86,4 | 82,3 |

Le scénario A se transpose très bien d'une région à l'autre. Le scénario B perd plus en changeant de région : avec les seules mesures instantanées, les seuils appris dépendent davantage du climat local.

### Bonus : d'autres classifieurs (F1 en %)

| Modèle | Scénario A | Scénario B |
| --- | --- | --- |
| Arbre de décision | 97,1 ± 1,9 | 86,2 ± 4,1 |
| Naive Bayes | 95,2 ± 2,9 | 84,6 ± 3,6 |
| KNN (k = 5) | 93,3 ± 3,2 | 78,2 ± 5,0 |

L'arbre de décision est le meilleur dans les deux scénarios, et c'est aussi le seul qui explique ses décisions.

### Profils météo (K-Means)

K-Means sur les 4 mesures, sans l'étiquette ; k = 3 a la meilleure silhouette.

| Profil | Description | Journées | Température moy. | Humidité moy. | Taux de feu |
| --- | --- | --- | --- | --- | --- |
| 1 | chaud, sec | 126 | 34,6 °C | 51 % | **77 %** |
| 2 | frais, humide | 109 | 29,8 °C | 73 % | 38 % |
| 3 | frais, humide, venté, pluvieux | 9 | 26,8 °C | 78 % | 0 % |

Sans jamais voir l'étiquette, K-Means isole un profil « chaud et sec » où 3 journées sur 4 ont brûlé. L'accord global avec l'étiquette reste faible (indice de Rand ajusté 0,16) : le profil « frais, humide » contient encore beaucoup de feux, ce qui confirme que la météo du jour ne suffit pas.

![Profils K-Means](results/figures/kmeans_profils.png)

### Règles d'association (Apriori)

Mesures découpées en terciles : température haute = 34 à 42 °C, humidité basse = 21 à 55 %, etc. Avec un support ≥ 0,10 et une confiance ≥ 0,80, Apriori trouve 15 règles. Les plus fortes :

| Si | Alors | Support | Confiance | Lift |
| --- | --- | --- | --- | --- |
| Température haute ET vent moyen | feu | 0,115 | 0,97 | 1,71 |
| Pas de pluie ET température haute | feu | 0,176 | 0,96 | 1,69 |
| Humidité basse ET pas de pluie | feu | 0,197 | 0,94 | 1,66 |
| Humidité haute ET pluie | pas de feu | 0,180 | 1,00 | 2,30 |
| Pluie ET température basse | pas de feu | 0,234 | 0,98 | 2,26 |

Les règles confirment l'arbre de décision : la pluie et la chaleur sèche sont les deux signaux les plus nets.

### Conclusion

- Un capteur qui ne mesure que l'instant présent donne une **première alerte utile** (F1 86 %, rappel 89 %), mais reste nettement en dessous des indices FWI (F1 97 %).
- L'information qui manque est **l'historique** : le FFMC résume la météo des jours précédents.
- Piste concrète : le FFMC se calcule à partir de la température, de l'humidité, du vent et de la pluie de midi, et du FFMC de la veille. Un boîtier qui garde ses mesures quotidiennes en mémoire pourrait donc le calculer lui-même et se rapprocher du scénario A.

### L'application

![Onglet Prédiction](docs/app_prediction.png)

![Onglet Scénario A contre B](docs/app_scenarios.png)

## Structure du dépôt

```text
nar-risk/
├── app.py                  application web Streamlit
├── run_experiments.py      toutes les expériences → results/
├── requirements.txt
├── narrisk/
│   ├── data.py             chargement, nettoyage, listes de variables
│   ├── classification.py   arbre de décision, validation croisée, test inter-régions, chemin de décision
│   ├── clustering.py       K-Means, choix de k, profils
│   └── rules.py            discrétisation et Apriori
├── scripts/
│   └── download_data.py    téléchargement du jeu de données UCI
├── data/                   données (créé par le script, non versionné)
├── docs/                   captures d'écran de l'application
└── results/                tableaux, arbres et figures générés
```

## Limites

- 244 journées sur un seul été (2012) et deux régions : les résultats ne se généralisent pas tels quels à d'autres forêts ou d'autres années.
- L'étiquette « feu » indique qu'un feu a eu lieu ce jour-là, pas qu'il était prévisible : c'est une approximation du risque.
- Les indices FWI sont calculés à partir de l'historique météo des jours précédents, alors que les 4 mesures sont instantanées.

## Perspective

Le modèle du scénario B n'a besoin que de 4 mesures : il pourrait tourner sur un Raspberry Pi relié à des capteurs de terrain, par exemple notre prototype IoT Nar-Guard (capteurs, radio LoRa, Raspberry Pi), qui mesure déjà la température et l'humidité.

## Source des données et travaux existants

Abid, F. (2019). *Algerian Forest Fires* [Dataset]. UCI Machine Learning Repository. <https://doi.org/10.24432/C5KW4N>. Licence CC BY 4.0.

L'autrice du jeu de données a publié en 2020 une étude qui prédit le feu avec un arbre de décision (« Predicting Forest Fire in Algeria Using Data Mining Techniques: Case Study of the Decision Tree Algorithm », AI2SD'2019). Notre apport est différent : la comparaison entre un capteur simple et les indices complets, le test d'une région sur l'autre, les profils K-Means, les règles Apriori et l'application interactive.
