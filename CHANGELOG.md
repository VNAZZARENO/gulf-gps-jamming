# Journal

## 23/12/2026
- 10 h 55 : plan et critères écrits avant le téléchargement de l'historique.
- 10 h 58 : chronologie de huit incidents GNSS datés (data/incidents.csv) écrite avant tout calcul de l'indice. Quand la source ne
  donne que la date de l'avis, le jour J est l'avis moins trois jours. Aucun incident daté propre au Golfe trouvé pour 2022-2024.
- Contrôle négatif noté avant calcul : le JMIC qualifie les interférences de « LOW » dans le Golfe du 4 au 11/12/2025.
- 11 h 03, avant tout résultat : K5 garde la règle stricte (prévision à la clôture du jour 0, séances +1 à +5). La variante favorable, qui
  compte aussi la séance ouverte juste après la publication (prévision à la clôture précédente, séances 0 à +4), est calculée et publiée à côté.
- 11 h 03 : ajout d'une variante de calendrier « ouverture » (dernier fichier public avant l'ouverture suivante, donc le samedi pour
  un lundi). La règle principale reste T - 1 à la clôture.
- 11 h 04, avant tout résultat : la règle de l'épisode (moyenne 7 jours des passages sous 50 % de la médiane 2025) donne un début au 04/03/2026
  et aucune fin au 20/12/2026. K3 porte donc sur l'échantillon d'avant le 04/03/2026. Comme les frappes datent du 28/02, le second
  contrôle s'arrête au 27/02/2026.
- 11 h 45 : premier passage complet, verdict KILL. Défaut trouvé dans les prix : un volume nul sur 8 séances (dont 18/06/2025 et 02/04/2026) me
  faisait jeter une amplitude valide, puis toute cible à 5 ou 22 séances qui la contenait. Filtre retiré. Un passage de contrôle avec
  l'ancien filtre donnait un gain à 5 séances de -1,28 % (876 séances) : le sens du résultat ne dépend pas de cette correction.
- 11 h 45 : le 28/02/2026 est retiré par la règle du plan (21 % du trafic mondial habituel) : le fichier de la source est incomplet ce jour-là. Le
  15/04/2026 renvoie un fichier vide. Du 28/02 au 30/03/2026 le ciel du Golfe est trop vide : l'indice est manquant.
- 11 h 45 : la règle d'événement figée ne trouve que trois hausses. K5 échoue par manque d'épisodes. Ajouts exploratoires, étiquetés
  comme tels et hors critères : les 20 plus gros chocs de volatilité (avant ou après ?), les deux débuts de guerre jour par jour,
  sensibilité du nombre d'événements aux seuils.
- 11 h 49 : défaut trouvé dans l'indice. Avec une médiane de 60 jours seule, un mois de ciel vide devient la norme : fin mars 2026, 5 % du trafic d'avant
  guerre passait pour « habituel », et la réouverture du calcul créait une fausse hausse le 31/03/2026. Trafic habituel redéfini comme la plus haute
  des médianes passées à 60 et 365 jours. Écart à la lettre du plan, conforme à son principe (ciel vide = donnée manquante). La règle littérale
  est recalculée à côté (ref60 dans results.json) : gain à 5 séances de -2,44 %, même verdict.
- 11 h 58 : contre-exemple trouvé en relisant la série et gardé en évidence. Le brouillage revient le 01/07/2026 (0,7 % à 5,1 %, puis 9,5 % le 02/07),
  une semaine avant la rupture de la trêve du 08/07 et le choc du Brent du 07/07. Ajouts exploratoires : troisième panneau jour par jour, et liste de
  tous les « allumages » (J > 5 % après trois jours sous 2,5 %) avec la volatilité qui suit, pour situer ce cas parmi les autres.
- 11 h 58 : contrôle indépendant de J sur quatre jours (csv relu avec le module csv, point dans polygone écrit à la main) : valeurs identiques.
- 12 h 08 : arrêt brutal du poste pendant le rendu du clip. Reprise à 13 h 00. Contrôle : tous les parquet se relisent, results.json et grid.csv sont
  complets, la page est entière. Page reconstruite par précaution, clip et affiche rendus après la reprise. Critères et plan inchangés.
- 13 h 05 : la page affiche désormais l'indice du jour (elle montrait une moyenne sur trois jours, en écart avec la carte et le texte).
- 13 h 08 : relecture de K1. Le plan ne dit pas combien de jours lisibles il faut dans les 60 jours précédents ; le code en demandait 20. Après deux mois de ciel presque vide, ce
  réglage juge le 08/07/2026 sur un historique qui contient déjà le retour du brouillage, et le compte comme manqué. Avec 10 ou 15 jours : 5 sur 7, p = 0,02,
  K1 passe. Avec 30 ou 40 : 4 sur 6, p = 0,05 à 0,06, K1 échoue. Le réglage d'origine reste la valeur principale (il était écrit avant les résultats), la
  sensibilité est publiée (k1.sens dans results.json). Le verdict ne change pas : K2 et K4 échouent, et le plan exige les deux.
- 13 h 10 : checklist anti-biais du plan cochée après vérification de chaque point.
