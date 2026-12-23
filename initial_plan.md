# Gulf GPS Jamming : plan initial

Écrit le 23/12/2026 à 10 h 55, avant le téléchargement de l'historique gpsjam et avant tout calcul. Seuls ont été vus : la FAQ du site, le
manifeste des jours disponibles, le format d'un fichier (22/12/2026) et trois ordres de grandeur de passages à Ormuz. Les
critères de la section 2 sont figés. Toute déviation est datée dans CHANGELOG.md.

## 1. Hypothèse et mécanisme
Les avions diffusent la précision de leur position (NACp). Un brouilleur militaire la dégrade sur des centaines de kilomètres.
Au-dessus du Golfe et d'Ormuz, un déploiement défensif ou offensif pourrait donc se voir avant l'incident qui fait bouger le Brent.

- H1 (le brouillage annonce) : une hausse du brouillage dans le Golfe précède une hausse de la volatilité du Brent, au-delà de ce
  que disent la volatilité passée et l'OVX.
- H1 bis (le brouillage suit) : le choc géopolitique frappe prix et brouillage le même jour, ou le brouillage réagit après.
- H0 : une fois connus HAR et OVX, l'indice n'apporte aucune réduction d'erreur hors échantillon.

En face : le marché des options sur pétrole, qui lit les mêmes dépêches et des sources militaires bien meilleures. L'a priori est
que le brouillage et la volatilité montent ensemble et que l'OVX a déjà tout.

## 2. Critères, figés
Cible principale : variance réalisée du Brent sur les 5 séances suivantes. Référence : HAR + OVX. Signal : choc de brouillage du Golfe.

| Critère | Mesure | Seuil |
|---|---|---|
| K1 mesure | Part des incidents GNSS du Golfe datés par une source publique où l'indice dépasse le 90e centile de ses 60 jours précédents, entre J et J+3 | >= 70 %, et p < 0,05 contre des dates tirées au hasard |
| K2 prévision | Gain de QLIKE hors échantillon à 5 séances contre HAR + OVX | >= 2 % ET Clark-West unilatéral p < 0,05 après Holm sur les horizons 1, 5 et 22 |
| K3 hors crise | Même gain en retirant l'épisode dominant de 2026 | gain > 0 ET Clark-West p < 0,10 |
| K4 spécificité | Gain du Golfe contre décalages circulaires du même indice et contre les zones témoins | au-dessus du 95e centile des décalages ET supérieur à chaque zone témoin |
| K5 événements | Volatilité anormale (contre HAR + OVX) sur les 5 séances après publication d'une hausse brutale | moyenne > 0, IC 95 % par bootstrap au-dessus de zéro, au moins 8 épisodes indépendants |

Verdict : GO si les cinq passent. CONDITIONNEL si K1, K2 et K4 passent et que K3 ou K5 échoue (signal réel, porté par trop peu
d'épisodes). KILL sinon.

## 3. Données
- gpsjam.org, un fichier par jour depuis le 14/02/2022, hexagones H3 de résolution 4. Aucune licence ni interdiction affichée ; le site
  se dit libre d'usage. Une requête à la fois avec pause, attribution, aucune redistribution des fichiers bruts.
- Rupture de source : le manifeste passe à « merged » (ADS-B Exchange + airplanes.live) le 27/08/2026. Le chemin historique
  /data/AAAA-MM-JJ-h3_4.csv est utilisé partout ; vérifier qu'il reste sur la source d'origine.
- Jours marqués « suspect » par le manifeste (16), jours absents (01 et 02/01/2025), pannes listées dans la FAQ : un jour suspect
  n'est retiré que si le nombre mondial d'avions observés chute de plus de 40 % contre sa médiane sur 28 jours. Raison :
  le 28/02/2026 est marqué suspect et peut l'être parce que le ciel du Golfe s'est vidé.
- yfinance : BZ=F, CL=F (OHLC), ^OVX, ^VIX, FRO, DHT, INSW, TNK, XLE, KSA, QAT, UAE. PortWatch : passages quotidiens à Ormuz.

## 4. Indice
- Zones définies par polygone sur le centre des hexagones, figées dans config.py : Golfe (avec Ormuz), Ormuz seul, mer Rouge,
  Méditerranée orientale, Baltique, mer Noire, Texas. Le Texas est le témoin le plus pur : la FAQ attribue ses dégradations à
  l'entraînement militaire. Baltique et mer Noire touchent le pétrole russe, sans lien direct avec celui du Golfe.
- J(z, j) = somme de max(mauvais - 1, 0) / somme des avions, sur les hexagones de la zone. Le « - 1 » est la règle du site contre
  les faux positifs. L'unité est le couple avion-hexagone.
- Ciel vide : couverture = part du trafic de référence (médiane des 60 jours précédents par hexagone) portée par les hexagones encore
  survolés par 3 avions au moins. Sous 50 % de couverture ou sous 30 % du trafic habituel, J est manquant, jamais nul.
- Choc principal : s = moyenne sur 3 jours de log(J + 0,5 %) moins la médiane des 60 jours précédents. Valeur manquante : dernière
  valeur connue, 5 jours au plus, puis séance retirée pour tous les modèles.
- Variantes déclarées : niveau log(J + 0,5 %) ; chute du trafic q = log(n / médiane 60 jours) ; indice à poids fixes.

## 5. Calendrier d'information
Le jour J (UTC) paraît « peu après minuit UTC » le lendemain (FAQ). À la clôture de la séance T, le dernier fichier public est T - 1.
Règle principale : prévision faite à la clôture T avec l'indice jusqu'à T - 1. Variante favorable : prévision vers 1 h UTC le
lendemain, avec l'indice de T. Une seule des deux compte pour K2 : la principale.

## 6. Tests
1. Volatilité : variance de Garman-Klass quotidienne (dans la séance, donc insensible au roulement du contrat), validée contre la variance
   réalisée horaire sur les 730 derniers jours. CL=F en contrôle.
2. HAR en logs (1, 5, 22 séances), fenêtre croissante, 250 séances au départ, réestimé chaque jour, cible connue seulement une fois
   écoulée. Pertes QLIKE et carré du log. Clark-West et Diebold-Mariano, variance de Newey-West.
3. Références : HAR ; HAR + log OVX. Ajouts : choc, niveau, trafic, par zone. Benjamini-Hochberg sur la grille complète.
4. Événements : s franchit le 95e centile de ses 250 jours précédents (120 au moins) et J dépasse 2 %, sans autre franchissement
   dans les 20 séances d'avant. Jour 0 = première séance où le fichier est public. Profil de -10 à +20 séances pour volatilité, OVX, Brent.
5. Sens inverse : la volatilité et l'OVX prévoient-ils le choc de brouillage ? Même protocole hors échantillon.
6. Placebos : zones témoins ; décalages circulaires de 60 séances au moins.
7. Épisode dominant de 2026 : du premier jour où les passages à Ormuz (moyenne 7 jours) tombent sous 50 % de leur médiane 2025 au
   premier jour suivi de 10 jours consécutifs au-dessus. S'il ne se referme pas, il va jusqu'à la fin de l'échantillon. Second
   contrôle : arrêt de l'échantillon juste avant.
8. Puissance : écart type du gain, effet minimal détectable à 80 %, nombre d'épisodes indépendants.
9. Desk : après une hausse, écart entre variance réalisée sur 22 séances et variance implicite de l'OVX, contre les autres jours.

## 7. Facteurs de confusion
Couverture des récepteurs au sol, surtout en mer ; fermeture d'espace aérien et déroutement ; déploiement naval qui cause à la fois
brouillage et peur ; tendance mondiale à la hausse du brouillage ; OVX fondé sur les options USO donc WTI ; volume faible de BZ=F.

## 8. Checklist anti-biais
- [x] Lookahead : délai de publication appliqué, seuils et médianes calculés sur le passé
- [x] Survivorship : hexagones de référence définis au jour le jour
- [x] Sélection : chronologie des incidents écrite avant de regarder l'indice
- [x] Coûts : sans stratégie, aucun P&L annoncé
- [x] Tests multiples : variantes comptées, Holm et Benjamini-Hochberg
- [x] Régimes : 2022-2023, 2024-2025, 2026 séparés

## 9. Phases
Chronologie et téléchargement -> indice -> volatilité -> tests -> page et clip -> brief.
