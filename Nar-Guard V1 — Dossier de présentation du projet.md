# Nar-Guard V1 — Dossier de présentation du projet

Dec 6, 2026 · @reil

## En bref

Nar-Guard est un système IoT de détection précoce des départs de feu en forêt, conçu pour fonctionner là où il n'y a ni GSM ni Wi-Fi. Au 6 décembre 2026, la chaîne complète **capteurs → nœud → radio LoRa → passerelle → Raspberry Pi** fonctionne et a été mesurée ; la partie logicielle (base de données, détection, tableau de bord, alertes Telegram) est la prochaine étape.

**Le pitch en 30 secondes.** Un boîtier posé en forêt mesure en continu la température, l'humidité, la fumée et la lumière. Il envoie ses mesures par radio LoRa, une liaison longue portée qui n'a besoin d'aucun réseau opérateur, vers un centre de surveillance. Là, un Raspberry Pi vérifie chaque trame, l'enregistre, évalue un niveau de risque et prévient les responsables sur leur téléphone, avec la position du boîtier.

| Indicateur | Valeur |
| --- | --- |
| Capteurs validés en test | 3 sur 4 : température et humidité (DHT11), fumée et gaz (MQ-2), lumière |
| Détecteur de flamme | en attente : le module reçu s'est révélé être un capteur magnétique |
| Radio | LoRa 868 MHz, point à point, contrôle d'intégrité CRC actif |
| Qualité radio mesurée à 1–2 m | RSSI −28 à −50 dBm, SNR +5,5 à +10,5 dB |
| Format des données | une trame JSON d'environ 140 octets toutes les 5 s (mode essai) |
| Matériel ajouté au kit fourni | 1 breadboard 400 points, 12 fils mâle-femelle, 2 fils mâle-mâle |

## Contexte et problème

Les départs de feu en forêt sont souvent repérés tard, quand la fumée est déjà visible de loin. Dans beaucoup de massifs, la couverture GSM et Wi-Fi est absente : un capteur isolé ne peut donc pas prévenir directement par Internet.

- **Le besoin :** détecter tôt les signes d'un départ de feu (chaleur, air sec, fumée, flamme) et prévenir sans attendre qu'un humain le voie.
- **La contrainte :** fonctionner sans réseau opérateur dans la forêt, avec un matériel simple et peu coûteux.
- **La réponse de Nar-Guard :** des boîtiers de mesure reliés par radio LoRa à un centre de surveillance qui, lui, dispose d'Internet pour envoyer les alertes.
- **L'ancrage :** un projet académique IoT en équipe de 3, réalisé avec le matériel fourni par l'enseignante (Arduino, shields LoRa/GPS, Raspberry Pi, capteurs).

**Principe d'honnêteté technique :** aucun des capteurs utilisés ne détecte un incendie avec certitude. Nar-Guard combine plusieurs indicateurs pour estimer un **niveau de risque** et signaler une **situation suspecte**. La présentation doit le dire ainsi, jamais comme une détection certaine.

## Objectifs et périmètre de la V1

La V1 est un prototype de démonstration : un nœud de terrain, une passerelle, un Raspberry Pi, et une démonstration de bout en bout devant le jury.

**Démonstration visée, dans l'ordre :**

1. Le nœud mesure en continu ses capteurs.
2. On provoque une variation contrôlée : fumée d'une allumette éteinte, cache sur le capteur de lumière, souffle sur le DHT11.
3. La trame part par radio LoRa et la passerelle la reçoit.
4. Le Raspberry Pi valide la trame et l'enregistre.
5. Le tableau de bord affiche les nouvelles mesures et le changement de niveau de risque.
6. Une alerte Telegram arrive sur un téléphone, avec les valeurs et un lien vers la position.

| Dans la V1 | Hors V1 (versions suivantes) |
| --- | --- |
| 1 nœud, 1 passerelle, liaison LoRa point à point | Plusieurs nœuds, maillage, LoRaWAN |
| Alimentation USB ou batterie externe | Panneau solaire et autonomie de plusieurs semaines |
| Serveur Python sur Raspberry Pi 3 B+, base SQLite | Hébergement cloud |
| Règles à seuils (obligatoire), Isolation Forest (souhaitable) | Modèle supervisé entraîné sur de vrais feux |
| Tableau de bord web sur le réseau local | Application mobile dédiée |
| Alertes Telegram (WhatsApp en option) | SMS, appel automatique |
| Prototype sur table et tests de portée | Boîtier étanche et déploiement réel en forêt |

## Architecture globale

Le système comporte deux sites reliés uniquement par radio : la forêt, sans réseau, et le centre de surveillance, qui seul a besoin d'Internet pour envoyer les alertes. Le schéma ci-dessous arrive juste après.

&#91;embedded content: Architecture de Nar-Guard V1 · 2 sites, 3 cartes, 6 modules logiciels\]

Le nœud et la passerelle ne communiquent que par radio ; dans le Raspberry Pi, la lecture et le contrôle des trames fonctionnent déjà, la base, la détection et les sorties restent à développer.

## Composants matériels

Tout le matériel principal a été fourni par l'enseignante ; l'équipe a seulement ajouté le matériel de câblage.

| Composant | Qté | Rôle dans Nar-Guard | État |
| --- | --- | --- | --- |
| Arduino Uno R3 | 2 | n°1 = nœud de terrain (capteurs) ; n°2 = passerelle (radio vers USB) | Validés |
| Dragino LoRa/GPS Shield v1.3 | 2 | Radio LoRa 868 MHz (puce HopeRF HRF96, équivalente au Semtech SX1276) et GPS Quectel LC86L | Validés, radio testée |
| Antennes fouet 868 MHz | 2 | Une par shield, sur le connecteur SMA voisin du module radio | En place |
| Raspberry Pi 3 B+ | 1 | Centre de traitement : réception, stockage, détection, tableau de bord, alertes | Opérationnel (Raspberry Pi OS, accès RealVNC) |
| DHT11 | 1 | Température (0–50 °C, ±2 °C) et humidité (20–90 %, ±5 %) | Validé (TP1) |
| Module photorésistance (AO, DO, GND, VCC) | 1 | Luminosité : contexte jour / nuit | Validé (TP2) |
| MQ-2 | 1 | Fumée et gaz combustibles (valeur relative) | Validé (TP4) |
| KY-026 | 1 | Détection de flamme par infrarouge | À obtenir : le module reçu était un capteur magnétique |
| Breadboard 400 points, 12 fils mâle-femelle, 2 fils mâle-mâle | — | Câblage sans soudure | Achetés |

**Brochage du nœud.** Il a été choisi pour ne modifier aucun cavalier du shield : le guide d'origine plaçait le DHT11 sur D7, déjà utilisée par la radio, il a donc été déplacé sur D5.

| Broche | Usage | Broche | Usage |
| --- | --- | --- | --- |
| D0 / D1 | Liaison USB (débogage) | D9 | LoRa RESET |
| D2 | LoRa DIO0 (interruption) | D10 | LoRa NSS (sélection SPI) |
| D3 / D4 | GPS (à câbler, 2 fils) | D11–D13 | Bus SPI de la radio |
| D5 | DHT11 | A0 | MQ-2 |
| D6 / D7 | LoRa DIO1 / DIO2 (cavaliers d'origine) | A1 | KY-026 (réservée) |
| D8 | Libre | A2 | Photorésistance |

## Flux de données, de la mesure à l'alerte

Une mesure traverse huit étapes ; les cinq premières fonctionnent déjà, les trois dernières sont à développer.

1. **Mesure (nœud, toutes les 5 s en essai).** L'Arduino lit le DHT11 (numérique) et les entrées analogiques A0 (fumée) et A2 (lumière), converties en un nombre de 0 à 1023. — *fait*
2. **Mise en forme.** Il fabrique une trame JSON avec un identifiant de nœud et un numéro de séquence `seq` qui augmente à chaque envoi. — *fait*
3. **Émission radio.** La trame part en LoRa 868 MHz avec un code de contrôle CRC. — *fait*
4. **Réception (passerelle).** L'Arduino passerelle reçoit la trame, rejette celles dont le CRC est faux, vérifie qu'elle commence par `{` et finit par `}`, et y ajoute la qualité radio mesurée (`rssi`, `snr`). — *fait*
5. **Transfert USB.** Une ligne JSON par trame est envoyée au Raspberry Pi (port `/dev/ttyACM0`, 9600 bauds). Les lignes qui ne commencent pas par `{` sont des messages de débogage et sont ignorées. — *fait*
6. **Validation et stockage (Raspberry Pi).** Lecture en Python, décodage JSON, contrôle de `seq` (pertes, doublons, rejeu), horodatage, enregistrement en base SQLite. — *lecture et contrôle de `seq` faits ; SQLite à faire*
7. **Détection.** Calcul d'un niveau de risque (NORMAL, VIGILANCE, ALERTE, CRITIQUE) par des règles, puis un score d'anomalie. — *à faire*
8. **Restitution.** Tableau de bord web et alerte Telegram avec les valeurs et un lien vers la position. — *à faire*

**Exemple de trame reçue par le Raspberry Pi** (mesurée le 6 décembre 2026) :

```json
{"type":"DATA","node":"NG-01","seq":19,"t":19.8,"h":62,"smoke":132,"flame":null,"light":29,"lat":null,"lon":null,"fix":0,"alarm":0,"rssi":-29,"snr":9.8}
```

| Champ | Signification | Ajouté par |
| --- | --- | --- |
| `type` | `BOOT` au démarrage du nœud, `DATA` ensuite (`ALERT` prévu) | nœud |
| `node`, `seq` | identifiant du nœud, numéro de trame croissant | nœud |
| `t`, `h` | température en °C, humidité en % (`null` si lecture ratée) | nœud |
| `smoke`, `light` | valeurs brutes 0–1023 ; pour `light`, une valeur basse veut dire lumineux | nœud |
| `flame` | `null` tant que le KY-026 n'est pas installé | nœud |
| `lat`, `lon`, `fix` | position GPS et sa validité (`null` / `0` tant que le GPS n'est pas câblé) | nœud |
| `alarm` | dépassement de seuil détecté localement (prévu, toujours `0` pour l'instant) | nœud |
| `rssi`, `snr` | force du signal reçu (dBm) et netteté par rapport au bruit (dB) | passerelle |
| `mac` | signature HMAC (prévue, pas encore envoyée) | nœud |

## Couche logicielle

Les programmes embarqués (nœud et passerelle) et la lecture côté Raspberry Pi fonctionnent ; le serveur complet reste à écrire, selon le cahier des charges logiciel (PDF v1.0 du 5 décembre 2026).

| Programme | Où | Rôle | État |
| --- | --- | --- | --- |
| `L6_Noeud` (Arduino) | nœud | Lit les capteurs, fabrique la trame JSON, l'envoie en LoRa avec CRC | Fonctionne |
| `L6_Passerelle` (Arduino) | passerelle | Reçoit, filtre, ajoute RSSI et SNR, écrit une ligne JSON sur l'USB | Fonctionne |
| `lire_trames.py` | Raspberry Pi, `/home/pi/nar-guard/` | Lit le port série, décode le JSON, signale les trames perdues, convertit la lumière en % | Fonctionne |
| `portee.py` | Raspberry Pi | Affiche RSSI, SNR et pertes, et enregistre chaque trame dans `portee.csv` | Prêt pour le test de portée |
| Serveur Nar-Guard (SQLite, détection, alertes) | Raspberry Pi | Partir de `lire_trames.py` | À développer |
| Tableau de bord web | Raspberry Pi, réseau local | Mesures en direct, courbes, journal des alertes, carte | À développer |

**Pile technique.** Arduino C/C++ avec les bibliothèques `LoRa` (Sandeep Mistry 0.8.0) et `DHT sensor library` (Adafruit). Côté Raspberry Pi : Python 3 dans l'environnement dédié `/home/pi/narguard`, `pyserial` pour le port série, SQLite pour la base, Flask ou FastAPI pour le site, Chart.js pour les courbes, Leaflet pour la carte, scikit-learn pour Isolation Forest, API Telegram Bot pour les alertes.

**Détection en deux niveaux.**

- **Niveau 1, règles à seuils (obligatoire).** NORMAL : aucune règle franchie. VIGILANCE : chaud et sec (par exemple T > 35 °C et H < 25 %). ALERTE : un indicateur direct de feu franchit son seuil (fumée au-dessus de la ligne de base, flamme). CRITIQUE : au moins deux indicateurs directs ensemble. Chaque alerte enregistre la règle qui l'a déclenchée.
- **Ligne de base glissante pour la fumée.** Le MQ-2 au repos a donné 34 un soir, 19 à 47 le lendemain dans la même pièce, et 120 à 138 dans un autre lieu : un seuil fixe produirait de fausses alertes. On compare donc l'écart à une moyenne récente (seuil de départ proposé : base + 20 sur 2 lectures de suite, à calibrer).
- **Niveau 2, Isolation Forest (souhaitable).** Entraîné uniquement sur de vraies mesures normales (au moins 200), il produit un score d'anomalie affiché en appui ; il peut faire passer en VIGILANCE, jamais déclencher seul une ALERTE.
- **Indice d'Angström** : I = H / 20 + (27 − T) / 10. Plus il est bas, plus l'air est favorable au feu ; il s'affiche comme tendance, pas comme décision.

## Sécurité et fiabilité

Quatre protections se complètent ; deux sont en place, deux sont prévues. Leur nécessité a été démontrée par l'expérience : avant l'activation du CRC, la passerelle a affiché « Binjour)Nar-Guarl #71 » au lieu de « Bonjour Nar-Guard #71 », une trame abîmée en vol et acceptée comme correcte.

| Protection | Contre quoi | Comment | État |
| --- | --- | --- | --- |
| CRC (code de contrôle) | Trames abîmées pendant le trajet radio | Calculé par l'émetteur, vérifié par le récepteur ; une trame fausse est jetée | En place (`LoRa.enableCrc()` des deux côtés) |
| Numéro de séquence `seq` | Trames perdues, doublons, rejeu d'une ancienne trame | Chaque trame porte un numéro croissant ; un trou = une perte, un numéro plus ancien = un rejeu | En place ; une perte (seq 87) a déjà été repérée ainsi |
| Signature HMAC | Trames falsifiées par quelqu'un qui émet sur 868 MHz | Signature calculée avec une clé secrète partagée, vérifiée par le Raspberry Pi | Prévue ; la clé d'exemple du code d'origine est à remplacer |
| Accusé de réception (ACK) | Trame perdue sans que le nœud le sache | La passerelle répond « bien reçu » ; sans réponse, le nœud renvoie (2 ou 3 essais) | Prévu |

Côté serveur, le cahier des charges impose aussi : secrets (jeton Telegram, clé HMAC) dans un fichier `.env` jamais publié, tableau de bord accessible uniquement sur le réseau local avec mot de passe, redémarrage automatique des services, et notifications mises en file d'attente quand Internet est coupé.

## Résultats expérimentaux

Chaque capteur a été testé seul avant d'être intégré, puis la liaison radio a été validée étape par étape ; toutes les valeurs ci-dessous ont été relevées les 5 et 6 décembre 2026, montages à 1–2 m l'un de l'autre pour la radio.

| Test | Ce qui a été fait | Résultat mesuré | Ce qu'on en retient |
| --- | --- | --- | --- |
| Liaison nœud → passerelle → Raspberry Pi | Trames JSON des capteurs par radio, lues en Python | Reçues et décodées (seq 186, 187 : 19,4 °C, 48 %, RSSI −44 dBm, SNR 9,8 dB) | La chaîne complète fonctionne ; le programme Python est le même qu'avec un câble |
| Radio avec CRC, message « Bonjour » | 9 messages envoyés (n°10 à 18) | 9 reçus, RSSI −40 à −44 dBm, SNR +9,75 à +10,25 dB | Lien stable, 0 trame abîmée |
| Radio sans CRC | Envoi en continu | 1 trame reçue abîmée (SNR 5,5 dB) | Le CRC est indispensable |
| Trame JSON par radio | Trames 80 à 89 | La 87 manque côté passerelle | Les pertes existent et `seq` les révèle |
| MQ-2, fumée d'une allumette éteinte à 5 cm | Repos puis fumée 5 s | 32–37 au repos, pic à 72 (×2) | Réaction nette, plus de 10 fois le bruit (±3) |
| MQ-2, lieux et moments différents | Repos | 34, puis 19–47, puis 120–138 | Il faut une ligne de base glissante, pas un seuil fixe |
| MQ-2 près du DHT11 | Les deux sur la même breadboard | Température +0,3 °C en 20 s | Le DHT11 doit être placé loin du MQ-2, qui chauffe |
| Photorésistance | Lampe torche à 5 cm, pièce le soir | 2–4 en pleine lumière, \~820–850 le soir | Échelle inversée : bas = lumineux |
| DHT11, souffle | Souffle 3 s | T de 16,6 à 25,8 °C puis retour ; H saturée à 95 %, retour lent | Fiable pour la température ; humidité peu fiable au-delà de 90 % |
| Module livré comme KY-026 | Télécommande IR, briquet à 30 cm, aimant | Aucune réaction à l'IR ni à la flamme ; 542 → 700 avec l'aimant d'une montre | C'est un capteur magnétique (KY-024) : écarté |
| Programme du DHT11 seul | Compilation | 16 % de la mémoire Flash, 10 % de la SRAM (2 Ko) | La SRAM de l'Uno est la ressource à surveiller |

## Difficultés rencontrées et solutions

Chaque difficulté a été résolue en testant un seul élément nouveau à la fois, ce qui permettait de savoir d'où venait la panne.

| Difficulté | Cause | Solution |
| --- | --- | --- |
| Conflit de broche pour le DHT11 | D7, prévue par le guide d'origine, est reliée au signal DIO2 de la radio | DHT11 déplacé sur D5 ; aucun cavalier du shield modifié |
| Détecteur de flamme non conforme | Le module livré était un capteur magnétique à effet Hall | Identifié par 3 tests (IR, flamme, aimant), écarté ; broche A1 réservée au vrai KY-026 |
| Trames abîmées acceptées | Le CRC est désactivé par défaut dans la bibliothèque LoRa | `LoRa.enableCrc()` activé sur le nœud et la passerelle |
| Fausse température | La chaleur du MQ-2 réchauffe le DHT11 voisin | DHT11 à éloigner (10 cm ou plus) et à placer sous le MQ-2 dans le boîtier |
| Fumée au repos très variable | Le MQ-2 dépend du lieu, du moment et de son préchauffage | Ligne de base glissante prévue dans la détection |
| Alerte « Low voltage » sur le Raspberry Pi | Il alimentait l'Arduino et le MQ-2 (élément chauffant) par USB | La passerelle, sans capteur, consomme peu ; prévoir une alimentation 5 V 2,5 A et une alimentation séparée pour le nœud |
| Port série introuvable | Les deux Arduino ont des puces USB différentes (`/dev/ttyUSB0` et `/dev/ttyACM0`) | Port rendu paramétrable dans le programme Python |
| Accents abîmés dans le code Python | Copier-coller entre Windows et le Raspberry Pi via RealVNC | Scripts Python écrits sans accents ; environnement Python dédié `narguard` |

## Limites actuelles

Le prototype fonctionne sur table ; plusieurs points restent à démontrer avant de parler de détection fiable en conditions réelles.

- **Pas de détection de flamme** tant que le vrai KY-026 n'est pas installé.
- **Portée radio non mesurée au-delà de 2 m.** Les « plusieurs kilomètres » souvent cités pour LoRa dépendent du relief, des arbres et de la hauteur des antennes ; ils ne seront annoncés qu'après le test de portée.
- **Pas encore de position GPS** : le module est sur la carte mais pas câblé (2 fils, D3 et D4).
- **Pas encore de signature HMAC ni d'accusé de réception** : une trame falsifiée serait acceptée, une trame perdue n'est pas renvoyée.
- **Seuils non calibrés** : ils seront fixés après plusieurs heures de mesures normales.
- **Pas d'IA évaluée** : Isolation Forest demande d'abord au moins 200 mesures réelles.
- **Capteurs d'entrée de gamme** : DHT11 peu précis (±2 °C, ±5 %), MQ-2 sensible à d'autres gaz et à la dérive.
- **Énergie** : alimentation USB ; la consommation du MQ-2 n'est pas compatible en l'état avec une longue autonomie sur batterie.
- **Réglementation radio** : en 868 MHz, un émetteur ne doit émettre qu'environ 1 % du temps. Une trame toutes les 5 s convient aux essais courts ; la démonstration longue passera à 30 s ou plus.

## État d'avancement au 6 décembre 2026

La partie matérielle et radio est validée de bout en bout ; il reste trois éléments matériels et toute la partie serveur.

| Étape | État | Date |
| --- | --- | --- |
| Liaison complète nœud → LoRa → passerelle → Raspberry Pi | Validé | 6 déc. |
| Trame JSON envoyée par radio, passerelle qui ajoute RSSI et SNR | Validé | 6 déc. |
| Premier message radio, puis CRC activé | Validé | 6 déc. |
| Identification radio : 868 MHz, puces HRF96, antennes | Validé | 6 déc. |
| Trame JSON lue par le Raspberry Pi en USB (TP5) | Validé | 6 déc. |
| MQ-2 (TP4) | Validé | 5 déc. |
| Détecteur de flamme (TP3) | Bloqué : module non conforme | 5 déc. |
| Photorésistance (TP2) | Validé | 5 déc. |
| DHT11 (TP1) | Validé | 5 déc. |
| Brochage du nœud | Validé | 4 déc. |
| Cahier des charges logiciel (PDF) | Rédigé | 5 déc. |
| Test de portée | Programme prêt, mesures à faire | — |
| GPS (2 fils) | À faire | — |
| Accusé de réception et HMAC | À faire | — |
| Serveur : SQLite, détection, tableau de bord, Telegram | À faire (coéquipier) | — |

## Perspectives

Avant la soutenance, l'objectif est une démonstration complète jusqu'à l'alerte Telegram, avec une portée radio mesurée ; l'autonomie et le terrain viennent ensuite.

&#91;embedded content: Perspectives de Nar-Guard · 3 horizons\]

La colonne de gauche est le travail restant pour la V1 : elle se partage entre le matériel (portée, GPS, flamme, sécurité radio) et le logiciel (base, règles, tableau de bord, Telegram), qui peuvent avancer en parallèle.

## Plan de présentation proposé

Une présentation de 5 à 7 minutes en 7 diapositives, qui met en avant ce qui a été **mesuré** plutôt que ce qui est prévu.

| N° | Diapositive | Message clé | Source dans ce dossier |
| --- | --- | --- | --- |
| 1 | Le problème et notre réponse (45 s) | Feux repérés tard, forêts sans GSM : on mesure, on transmet par LoRa, on alerte | Contexte et problème, En bref |
| 2 | Architecture (1 min) | Deux sites reliés par radio ; Internet seulement au centre | Schéma d'architecture |
| 3 | Matériel et trajet d'une mesure (1 min) | Arduino, shields LoRa/GPS, capteurs, Raspberry Pi ; 8 étapes, exemple de trame JSON | Composants matériels, Flux de données |
| 4 | Fiabilité et sécurité (45 s) | La trame « Binjour » : pourquoi CRC, `seq`, HMAC, ACK | Sécurité et fiabilité |
| 5 | Résultats et difficultés (1 min) | Capteurs validés, RSSI et SNR, faux KY-026, chaleur du MQ-2 | Résultats expérimentaux, Difficultés |
| 6 | Démonstration (1 min 30) | En direct, vidéo en secours | Scénario ci-dessous |
| 7 | Limites et perspectives (45 s) | Ce qui reste à prouver, la suite | Limites, Perspectives |

**Scénario de démonstration (1 min 30).**

1. Montrer le nœud et la passerelle séparés, antennes verticales, et le terminal du Raspberry Pi qui affiche une trame toutes les 5 s.
2. Couvrir la photorésistance avec la main : la luminosité chute dans la trame suivante.
3. Souffler sur le DHT11 : la température et l'humidité montent.
4. Approcher la fumée d'une allumette éteinte du MQ-2 : la valeur `smoke` double.
5. Montrer les valeurs `rssi`, `snr` et le numéro `seq` sans trou.
6. Une fois le serveur prêt : le niveau passe en ALERTE et le message Telegram arrive sur un téléphone.

La démonstration se fait en direct. Prévoir une **vidéo de secours** de cette séquence en cas de problème le jour J.

**Questions probables du jury et éléments de réponse.**

| Question | Réponse |
| --- | --- |
| Pourquoi LoRa et pas le Wi-Fi ou le GSM ? | Pas de réseau en forêt ; LoRa porte loin, consomme peu et n'a besoin d'aucun opérateur. Le débit est faible, mais une trame fait environ 140 octets. |
| Quelle portée réelle ? | Mesurée à 1–2 m pour l'instant (RSSI −28 à −50 dBm). Le test de portée est prêt ; aucune distance n'est annoncée sans mesure. |
| Le système peut-il donner de fausses alertes ? | Oui. D'où la combinaison de plusieurs capteurs, la ligne de base glissante, l'exigence de 2 lectures de suite et le niveau CRITIQUE réservé à deux indicateurs simultanés. |
| Pourquoi un Arduino et un Raspberry Pi ? | L'Arduino lit les capteurs analogiques et consomme peu ; le Raspberry Pi n'a pas d'entrée analogique mais peut stocker, calculer et accéder à Internet. |
| Où est l'IA ? | Elle vient en appui des règles, après collecte de vraies mesures normales ; elle ne déclenche jamais seule une alerte. |
| Comment empêcher une fausse trame ? | CRC contre les erreurs, `seq` contre le rejeu, signature HMAC (prévue) contre la falsification. |
| Quelle autonomie ? | Non mesurée ; le MQ-2 consomme beaucoup. L'alimentation solaire est prévue en V2. |

## Glossaire

| Terme | Définition |
| --- | --- |
| IoT | Internet des objets : objets qui mesurent, communiquent et déclenchent des actions |
| LoRa | Radio longue portée et faible débit ; utilisée ici en point à point, sans réseau LoRaWAN |
| 868 MHz | Bande de fréquence libre utilisée en Europe et en Tunisie pour LoRa |
| Nœud | Boîtier de terrain qui mesure et émet |
| Passerelle | Arduino qui reçoit la radio et la transmet en USB au Raspberry Pi |
| Trame | Un message envoyé, ici au format JSON |
| JSON | Format texte de données avec des étiquettes et des valeurs |
| RSSI | Force du signal reçu, en dBm ; plus proche de 0 = plus fort |
| SNR | Netteté du signal par rapport au bruit, en dB ; plus grand = mieux |
| CRC | Code de contrôle qui permet de rejeter une trame abîmée |
| HMAC | Signature calculée avec une clé secrète ; prouve qu'une trame vient du bon nœud |
| ACK | Accusé de réception renvoyé au nœud |
| `seq` | Numéro de trame croissant : révèle pertes, doublons et rejeu |
| Ligne de base | Valeur normale d'un capteur dans un lieu, recalculée en continu |
| Isolation Forest | Algorithme qui repère les mesures inhabituelles par rapport aux mesures normales |
| Indice d'Angström | Indicateur simplifié du risque lié à la température et à l'humidité |
