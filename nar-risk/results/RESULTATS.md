# Résultats de Nar-Risk

Fichier généré par `python run_experiments.py`.

## 1. Données

244 lignes lues, 244 gardées. Réparées : 1. Écartées : 0.

- ligne 171 (Sidi Bel-Abbès, 14/07/2012) : virgule manquante rétablie

| région | journées | feu | pas de feu |
| --- | --- | --- | --- |
| Béjaïa | 122 | 59 | 63 |
| Sidi Bel-Abbès | 122 | 79 | 43 |

### Corrélation de chaque variable avec la classe « feu »

| variable | corrélation avec feu |
| --- | --- |
| FFMC | 0.77 |
| ISI | 0.74 |
| FWI | 0.72 |
| BUI | 0.58 |
| DMC | 0.58 |
| Température (°C) | 0.52 |
| DC | 0.51 |
| Vent (km/h) | -0.07 |
| Pluie (mm) | -0.38 |
| Humidité relative (%) | -0.44 |

## 2. Scénario A contre scénario B (arbre de décision)

Arbre de décision {'max_depth': 4, 'min_samples_leaf': 5, 'random_state': 42}. Validation croisée stratifiée à 5 plis, répétée 10 fois (50 plis). Valeurs en %, moyenne ± écart-type. Classe positive : feu.

| scénario | exactitude | précision | rappel | F1 |
| --- | --- | --- | --- | --- |
| A « complet » (4 mesures + 6 indices FWI) | 96.7 ± 2.1 | 96.8 ± 2.8 | 97.5 ± 3.9 | 97.1 ± 1.9 |
| B « capteur » (4 mesures seulement) | 83.9 ± 4.8 | 84.2 ± 5.5 | 88.8 ± 6.3 | 86.2 ± 4.1 |

A a un meilleur F1 que B dans 50 plis sur 50, B dans 0, égalité dans 0.

Matrice de confusion, scénario A (5 plis, chaque journée prédite une fois) : 135 feux détectés, 3 feux manqués, 4 fausses alertes, 102 jours calmes reconnus.

Matrice de confusion, scénario B (5 plis, chaque journée prédite une fois) : 122 feux détectés, 16 feux manqués, 25 fausses alertes, 81 jours calmes reconnus.

## 3. Test d'une région sur l'autre

Le modèle est entraîné sur toutes les journées d'une région et testé sur l'autre.

| scénario | entraînement | test | exactitude | précision | rappel | F1 |
| --- | --- | --- | --- | --- | --- | --- |
| A | Béjaïa | Sidi Bel-Abbès | 97.5 | 98.7 | 97.5 | 98.1 |
| A | Sidi Bel-Abbès | Béjaïa | 96.7 | 93.7 | 100.0 | 96.7 |
| B | Béjaïa | Sidi Bel-Abbès | 73.0 | 88.3 | 67.1 | 76.3 |
| B | Sidi Bel-Abbès | Béjaïa | 82.0 | 78.5 | 86.4 | 82.3 |

## 4. Bonus : arbre de décision, KNN et Naive Bayes

Même protocole que la partie 2.

| modèle | scénario | exactitude | précision | rappel | F1 |
| --- | --- | --- | --- | --- | --- |
| Arbre de décision | A | 96.7 ± 2.1 | 96.8 ± 2.8 | 97.5 ± 3.9 | 97.1 ± 1.9 |
| Arbre de décision | B | 83.9 ± 4.8 | 84.2 ± 5.5 | 88.8 ± 6.3 | 86.2 ± 4.1 |
| KNN (k = 5) | A | 92.2 ± 3.7 | 91.7 ± 4.9 | 95.1 ± 3.9 | 93.3 ± 3.2 |
| KNN (k = 5) | B | 73.5 ± 6.0 | 73.5 ± 5.8 | 84.1 ± 7.9 | 78.2 ± 5.0 |
| Naive Bayes | A | 94.6 ± 3.2 | 95.8 ± 3.5 | 94.8 ± 4.0 | 95.2 ± 2.9 |
| Naive Bayes | B | 80.2 ± 5.0 | 76.1 ± 5.3 | 95.5 ± 3.8 | 84.6 ± 3.6 |

## 5. Les arbres de décision

Entraînés sur les 244 journées. Texte complet : `results/arbre_A.txt` et `results/arbre_B.txt`.

### Scénario A « complet » (4 mesures + 6 indices FWI)

```
|--- FFMC <= 80.15
|   |--- → pas de feu
|--- FFMC >  80.15
|   |--- ISI <= 2.75
|   |   |--- → pas de feu
|   |--- ISI >  2.75
|   |   |--- ISI <= 3.05
|   |   |   |--- → FEU
|   |   |--- ISI >  3.05
|   |   |   |--- → FEU
```

| variable | importance |
| --- | --- |
| FFMC | 0.972 |
| ISI | 0.028 |

### Scénario B « capteur » (4 mesures seulement)

```
|--- Pluie (mm) <= 0.05
|   |--- Température (°C) <= 30.50
|   |   |--- Humidité relative (%) <= 85.00
|   |   |   |--- Humidité relative (%) <= 61.50
|   |   |   |   |--- → FEU
|   |   |   |--- Humidité relative (%) >  61.50
|   |   |   |   |--- → FEU
|   |   |--- Humidité relative (%) >  85.00
|   |   |   |--- → pas de feu
|   |--- Température (°C) >  30.50
|   |   |--- Humidité relative (%) <= 75.50
|   |   |   |--- Vent (km/h) <= 14.50
|   |   |   |   |--- → FEU
|   |   |   |--- Vent (km/h) >  14.50
|   |   |   |   |--- → FEU
|   |   |--- Humidité relative (%) >  75.50
|   |   |   |--- Vent (km/h) <= 16.00
|   |   |   |   |--- → FEU
|   |   |   |--- Vent (km/h) >  16.00
|   |   |   |   |--- → FEU
|--- Pluie (mm) >  0.05
|   |--- Humidité relative (%) <= 45.50
|   |   |--- Pluie (mm) <= 0.45
|   |   |   |--- → FEU
|   |   |--- Pluie (mm) >  0.45
|   |   |   |--- → FEU
|   |--- Humidité relative (%) >  45.50
|   |   |--- Température (°C) <= 34.50
|   |   |   |--- Pluie (mm) <= 0.15
|   |   |   |   |--- → pas de feu
|   |   |   |--- Pluie (mm) >  0.15
|   |   |   |   |--- → pas de feu
|   |   |--- Température (°C) >  34.50
|   |   |   |--- Humidité relative (%) <= 54.50
|   |   |   |   |--- → FEU
|   |   |   |--- Humidité relative (%) >  54.50
|   |   |   |   |--- → pas de feu
```

| variable | importance |
| --- | --- |
| Pluie (mm) | 0.594 |
| Humidité relative (%) | 0.266 |
| Température (°C) | 0.134 |
| Vent (km/h) | 0.005 |

## 6. Profils météo trouvés par K-Means

K-Means sur les 4 mesures standardisées, sans l'étiquette feu. k = 3 est retenu car il a la meilleure silhouette.

| k | inertie | silhouette |
| --- | --- | --- |
| 2.0 | 681.1 | 0.295 |
| 3.0 | 521.3 | 0.306 |
| 4.0 | 444.5 | 0.242 |
| 5.0 | 388.5 | 0.237 |
| 6.0 | 344.9 | 0.238 |

| profil | description | journées | Température (°C) | Humidité relative (%) | Vent (km/h) | Pluie (mm) | taux de feu (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Chaud, sec | 126 | 34.6 | 51.1 | 14.7 | 0.4 | 77.0 |
| 2 | Frais, humide | 109 | 29.8 | 73.2 | 16.2 | 0.5 | 37.6 |
| 3 | Frais, humide, venté, pluvieux | 9 | 26.8 | 77.8 | 18.6 | 9.0 | 0.0 |

Indice de Rand ajusté entre profils et étiquette feu : 0.16 (0 = hasard, 1 = identiques).

## 7. Règles d'association (Apriori)

Mesures découpées en terciles (bas / moyen / haut) ; pluie = oui / non.

| article | intervalle |
| --- | --- |
| Température=bas | 22 à 31 |
| Température=moyen | 31 à 34 |
| Température=haut | 34 à 42 |
| Humidité=bas | 21 à 55 |
| Humidité=moyen | 55 à 69 |
| Humidité=haut | 69 à 90 |
| Vent=bas | 6 à 14 |
| Vent=moyen | 14 à 17 |
| Vent=haut | 17 à 29 |
| Pluie=non | 0 mm |
| Pluie=oui | > 0 mm |

Support minimal 0.10, confiance minimale 0.80, au plus 3 conditions : 15 règles. Les 15 premières par lift :

| si | alors | conditions | support | confiance | lift |
| --- | --- | --- | --- | --- | --- |
| Température=haut ET Vent=moyen | Feu=oui | 2 | 0.115 | 0.966 | 1.71 |
| Pluie=non ET Température=haut | Feu=oui | 2 | 0.176 | 0.956 | 1.69 |
| Humidité=bas ET Pluie=non | Feu=oui | 2 | 0.197 | 0.941 | 1.66 |
| Humidité=bas ET Pluie=non ET Température=haut | Feu=oui | 3 | 0.111 | 0.931 | 1.65 |
| Pluie=non ET Température=moyen | Feu=oui | 2 | 0.16 | 0.929 | 1.64 |
| Humidité=bas ET Température=haut | Feu=oui | 2 | 0.18 | 0.917 | 1.62 |
| Humidité=moyen ET Pluie=non | Feu=oui | 2 | 0.172 | 0.913 | 1.61 |
| Pluie=non ET Vent=moyen | Feu=oui | 2 | 0.197 | 0.889 | 1.57 |
| Température=haut | Feu=oui | 1 | 0.254 | 0.861 | 1.52 |
| Pluie=non | Feu=oui | 1 | 0.467 | 0.857 | 1.52 |
| Pluie=non ET Vent=bas | Feu=oui | 2 | 0.172 | 0.824 | 1.46 |
| Humidité=haut ET Pluie=oui | Feu=non | 2 | 0.18 | 1.0 | 2.3 |
| Humidité=haut ET Pluie=oui ET Température=bas | Feu=non | 3 | 0.16 | 1.0 | 2.3 |
| Pluie=oui ET Température=bas | Feu=non | 2 | 0.234 | 0.983 | 2.26 |
| Humidité=moyen ET Pluie=oui | Feu=non | 2 | 0.115 | 0.848 | 1.95 |
