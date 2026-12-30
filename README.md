# planner-crown
Planner Crown of the Gods, hébergé sur GitHub Pages. Connexion Google, données dans Cloud Firestore
(`src/firebase-shim.js`, partagé par les deux pages ; accès limité aux comptes autorisés par les règles Firestore).

## Export par joueur (19/12/26)
- **Contrôle des exports** (`src/controle-export.js`) : avant chaque copie ou téléchargement, le texte fini est relu et comparé aux données brutes de l'opé (château, cible, pseudo, heure, type, réel / fake, sénateur, notes, sharestrings). Un écart bloque la copie. Ce fichier ne doit jamais appeler les fonctions de l'export. `planAlertes` signale, sans bloquer, les châteaux sans coordonnées, perdus, ou présents dans deux fiches. Test automatique : `tests/test_export.py`, lancé par GitHub à chaque modification (`.github/workflows/tests.yml`) ; ne pas publier s'il est rouge.
- **Guerre → Attaques → Envois par joueur** : le message (copié, .txt ou .zip) est rangé par château de départ (`envChateaux`), puis par heure et type ; envois réels avant les fakes, total en haut. Les sharestrings sont sous chaque bloc (case à cocher, localStorage.msgCodes), seulement si l'opé a son jour d'arrivée. Remplace le format « une ligne par envoi » décrit plus bas. Texte en anglais ; cibles au format `<coords>X:Y</coords>`. Le sénateur suit le réel / fake du siège qu'il accompagne. Chaque cible porte le pseudo noté dans le planner ; un château sans coordonnées est décrit par ses troupes. La note d'un envoi est reprise (« Note for X:Y »). Le jour d'arrivée se choisit aussi à côté du joueur ; sans lui, l'export est bloqué tant que les sharestrings sont demandés.
## Cibles depuis le renseignement (19/12/26)
- **Guerre → Attaques → Ajouter une cible** : on choisit un joueur ennemi, ses villes connues s'affichent en tuiles, au même format que nos châteaux, filtrables par troupe et continent ; on en clique une ou plusieurs et elles deviennent des cibles de l'opé (bouton Ajouter, ou tuile glissée sur le tableau : `cibAjoute`), avec le pseudo, les coordonnées et les troupes vues en défense. Les villes déjà ciblées sont grisées. La saisie à la main est repliée en dessous. La colonne des tuiles reste réservée à nos châteaux (Off / Def). « Ajouter une vague » est sous « Ajouter une cible », sur toute la largeur.

## Nos joueurs vus dans les rapports (19/12/26)
- **Alliance → Membres ajoutés → Troupes vues dans les rapports** (`mrCalc`) : compare les rapports aux fiches des membres. Types seulement. Troupes parties en attaque : ville de départ (sûr) ; troupes vues sur place : ville visée (renfort possible). Villes prises par un autre joueur d'après le dernier relevé : écartées. Villes nouvelles ou sans troupe choisies d'office, différences à valider. « Annuler » remet les fiches comme avant.
- **Châteaux perdus / gagnés** (`chCalc`) : dernier propriétaire connu (relevé CSV ou rapport, le plus récent) comparé aux fiches des membres. Jamais appliqué d'office.
- Une ville = ses coordonnées : relire un rapport ne crée pas de doublon, et un rapport plus ancien ne remet pas l'ancien propriétaire (`vuLe`).
- Les rapports mettent désormais à jour les renseignements des villes des membres (avant, toute ville présente dans une fiche était ignorée). Les comptes du site gardent leurs propres imports.

## Troupes par joueur (19/12/26)
- **Renseignement → Alliances ennemies → Troupes par joueur** (affichage par défaut) : pour chaque joueur ennemi du continent, les coordonnées de ses villes rangées par type de troupe vu dans les rapports, sans quantité (`etData`). ★ = sénateur déjà parti de la ville. « Copier » donne le texte d'un joueur.

## Suivi des messages exportés (19/12/26)
- **Envois par joueur** : l'aperçu du message suit l'opé en direct (ouvert d'office). Chaque copie ou téléchargement garde la liste des envois dans le navigateur (`localStorage.msgEnvoyes`, rien dans la base) ; si l'opé change ensuite, le joueur passe « à renvoyer », avec le détail, et « Exporter les messages modifiés » ne sort que ceux-là.

## Tuiles Off / Def (19/12/26)
- **Guerre → Attaques** : bouton Off / Def au-dessus des tuiles ; la liste « Troupe » suit le choix (troupes off ou def). Les villes mixtes sont dans les deux. Choix gardé dans le navigateur (localStorage.tlMode).

## Alliances selon les classements (19/12/26)
- **Renseignement et cartes** : l'alliance d'un joueur vient d'abord des classements relevés (`alOff`), puis des rapports. Les rapports plaçaient des alliés chez l'ennemi. Corrigé à l'affichage ; la base est mise à jour au fil des rapports.
- **Relevé CSV** : les villes sans alliance la reçoivent des classements ; si le relevé est plus récent qu'un rapport et que la ville a changé de main, le relevé l'emporte. Les lignes sans joueur (un nombre à la place du pseudo) sont ignorées.
- **Membres ajoutés** : « horse » est reconnu (Horseman) ; message si une ligne n'a pas de troupe reconnue ou si des lignes de même nom sont regroupées.
- **Tuiles du planner** : un château sans coordonnées mais au continent noté répond au filtre Continent.

## Fiche partout et aide « ? » (12/12/26)
- **Fiche partout** : un clic sur un nom de joueur ([data-fp]) ou des coordonnées ([data-fxy]) ouvre une fiche à droite sans quitter la page — joueur du site ou membre (villes, TS, envois de l'opé), joueur ennemi (alliance, villes connues, défense vue, classements, opés, note partagée reglages/notesJoueurs), case (ville, défense vue, opés, Attaquer / cartes). Branché sur les en-têtes de cibles du plan, la liste des villes ennemies et dans la fiche elle-même.
- **Aide « ? »** : les longs textes d'explication fixes des blocs sont repliés derrière un « ? » à côté du titre ; Réglages → Apparence → Aide des blocs pour les laisser affichés.

## Journal de l'opé et duplication (12/12/26)
- **Journal** (Guerre → Attaques, sous le plan) : chaque écriture des cibles, vagues et envois d'une opé est notée dans operations/{opé}/journal {t, par, txt, undo:[{p, prev}], annule}. « Annuler » remet les documents comme avant. Les écritures rapprochées (moins de 1,5 s) forment une seule ligne. Enveloppe jrnWrap autour de db.
- **Dupliquer une opé** (bouton dans le bloc Opération) : nouvelle opé à partir d'une autre, avec cibles, vagues (décalées si nouvelle heure d'impact), envois (remis « prévu ») et notes au choix.
- Règles Firebase : la sous-collection operations/{opé}/journal doit être autorisée en lecture et écriture comme les autres sous-collections de l'opé.

## Reste du site selon les maquettes (12/12/26)
- Bandeaux rouge sombre en tête des panneaux de Recherches, Plans, Troupes C33, Classements et Réglages.
- **Recherches** en trois cartes (Combat par troupe, Durabilité, Foi des dieux).
- **Plans** en grille de cartes ; **Réglages** en grille de deux colonnes.

## Guerre : Défense, Équilibre, Carte (12/12/26)
- **Défense** en trois colonnes à bandeaux : Menaces, Défense à organiser, Mes renforts en cours.
- **Équilibre** en cartes : Équilibre off / def, Conseil, Par type de troupe, Résumé par joueur.
- **Carte** : la case choisie et les panneaux sont à droite de la carte.

## Carte unique (271226 05)
La carte des réservations et la page Barons sont retirées, avec les réservations et les barons eux-mêmes (peu utilisés : 2 réservations et 1 baron en base au 27/12). Il reste une seule carte : **Guerre → Carte** (`#carteatk` ; l'ancienne adresse `#carte` y mène), qui reprend le terrain et le relevé CSV. Continent garde Plans. Les collections `reservations` et `barons` ne sont plus lues ni écrites par les pages ; elles restent dans la sauvegarde pour que les anciens fichiers se restaurent.
- **À qui est la case** : `maSitu()` donne une seule réponse par case du continent affiché, et tout le reste s'en sert (dessin, survol, case choisie, zones, villes de départ, fenêtre Attaquer).
  1. Le relevé CSV plus récent que la fiche donne un autre propriétaire : il l'emporte. La ville est « perdue » : dessinée au nouveau joueur, ciblable, et plus proposée au départ. La fiche n'est pas modifiée.
  2. Sinon nos fiches (date : `updatedAt` de la ville ou import des villes). La même ville dans deux fiches : celle que le relevé confirme, sinon la plus récente.
  3. Sinon le relevé, complété par les rapports ; un rapport plus récent que le relevé l'emporte (`maAJour`).
  4. Une ville plus ancienne que le relevé, dans la zone qu'il couvre (au moins 100 villes relevées en 12 h), et qu'il ne donne pas : gardée, effacée avec un « ? ».
- **Pseudos** : une fiche au nom différent du pseudo du jeu est reconnue quand le relevé donne plus de la moitié de ses villes (3 au moins) au même allié.
- **À vérifier** : liste des villes perdues et des villes absentes du relevé, à côté de la carte.
- **Calques** : nos villes, alliés, autres joueurs, cibles (`localStorage.carteCalques`).
- **Ressources toujours affichées** : les cases Relief du monde, Carte dessinée et Fond (capture) sont retirées. Le fond est le relief du continent (`cartes/Cxx.webp`), sinon la carte dessinée ; pendant le chargement du relief, un fond uni.
- **Raccourcis épinglés** : une page retirée du site n'y apparaît plus (`pinsLus`).
- **Dessiner le terrain** : pinceau, rectangle, cases maritimes et import d'une capture, sur la même carte ; clic droit pour se déplacer.

Test : `tests/test_carte.py`.

## Renseignement, options 2, 3 et 4 (12/12/26)
- Alliances ennemies a quatre affichages : **Par alliance** (une carte par alliance : score, militaire, joueurs, villes connues, défense vue, évolution, joueurs les plus connus), **Fiche d'un joueur** (recherche, défense vue dans les rapports, score et unités tuées avec courbes, villes connues), **Suivi** (colonnes À surveiller / Cible possible / Dans une opé / Mis de côté, notes, glisser-déposer ; commun : reglages/suivi {j:{nom:{col, note, t, par}}} ; les cibles des opés apparaissent seules dans « Dans une opé »), **Liste des villes** (l'ancienne vue, inchangée).
- Continent choisi par pastilles (C34, C42…, tous) ; le jeu cachant défense / offense / militaire des joueurs hors alliance, la défense d'un joueur est celle vue dans les rapports.

## Accueil, option 3 (12/12/26)
- **Annonce épinglée** commune (reglages/annonce {texte, par, t}), modifiable et retirable depuis l'accueil.
- **Heure du serveur** : UTC + décalage commun choisi dans Paramètres → Réglages (reglages/serveur {decalage} ; UTC − 5 h tant que rien n'est choisi). Voir « Heure du jeu » en bas.
- **Depuis ta dernière visite** (localStorage.derniereVisite) : relevés de classements, rapports de la bibliothèque, imports de troupes et de villes, membres mis à jour, suggestions, opés créées, annonce.
- **Notre alliance sur 7 jours** : score et militaire de notre alliance (continent du haut, sinon le plus gros), rang, alliance rivale.
- **Mes raccourcis** : pages épinglées avec ☆ à côté du titre (localStorage.raccourcis) ; actions rapides Signaler une menace / Nouvelle opération.
- « Mes ordres » s'affiche seulement s'il y a des envois ; suggestions en dessous. Menaces et Équilibre ne sont plus sur l'accueil (toujours dans Guerre).

## Guerre : vues Tableau, Chronologie, Par joueur (12/12/26)
- **Tableau** (maquette G) : vagues en lignes, cibles en colonnes par défaut ; « Sens » permet de revenir aux cibles en lignes. Tuiles, glisser-déposer, éditeur de case inchangés. Résumé en tête : impact, nombre d'envois, cases vides.
- **Chronologie** (maquette H) : une ligne par joueur, une barre par envoi du départ à l'arrivée (départ calculé avec l'unité de la vague, comme « Attaquer » ; voir « Départs ») et une barre rayée pour le sénateur, ligne d'impact, alertes : deux départs à moins de 2 min, départs dépassés non marqués partis, premier départ de l'opé. Jour affiché quand le départ n'est pas le jour de l'impact.
- **Par joueur** (maquette I) : une carte par joueur (membres compris) avec ses envois, sa charge, ses villes off libres et un conseil d'équilibrage ; glisser un envoi sur une ville libre d'un autre joueur (ou cliquer l'envoi puis la ville) le lui confie, avec Annuler.
- Le menu Continent de la barre du haut ignore les châteaux sans coordonnées (plus de « C00 »).

## Barre du haut et Mes villes, option 3 (12/12/26)
- **Barre du haut** (maquettes de la refonte) : sélecteur d'opération (suit l'opé du planner), sélecteur de continent global (Carte, onglet du planner, Mes villes), avatar aux initiales qui ouvre « Je suis », « Importer mes CSV » et « Réglages ». Avatar « ? » tant que personne n'est choisi.
- **Mes villes → Registre** : vignettes compactes par continent repliable (rouge off, bleu déf, violet mixte, or hub, liseré orange = troupes à mettre à jour : aucune troupe enregistrée, ou dernier import de plus de 7 jours), filtres en pastilles (rôle, troupes les plus présentes, à mettre à jour), modes Compact / Détaillé / Tableau (l'ancien registre complet, avec synthèse et formulaire), fiche de la ville sur le côté (« Modifier la ville » ouvre le formulaire en mode Tableau), « + Ville ». Les cartes de joueurs (dont « Tous les joueurs ») servent de sélecteur ; les onglets de joueurs restent pour Recherches et Hubs.

## Registre et Alliance (12/12/26)
- **Mes villes → Registre** : seulement les joueurs qui se connectent au site. Une carte par joueur (relié ou non à un compte, villes, TS off et déf, âge des troupes) au-dessus du registre. « Je suis » relie la fiche choisie à l'adresse connectée (une adresse = une fiche) ; une fiche déjà reliée à une autre adresse ne peut pas être prise. Réglages → Accès montre la fiche de chaque adresse et permet de la délier.
- **Mes villes → Alliance** : les membres ajoutés à la main ou par import (fiches « membre », sans compte). Tableau avec alertes (aucun château, château sans coordonnées, troupes de plus de 7 jours), filtres, fiche latérale (châteaux, mettre à jour, modifier ville par ville, voir dans le planner, retirer), ajout et import (déplacés depuis Attaques), et « Vus dans les classements, pas encore ajoutés » (joueurs de notre alliance relevés par l'extension). Leurs châteaux restent utilisables partout dans le planner.

## Vitesse (12/12/26)
- **Mémoire locale de la base** : le navigateur garde une copie des données (IndexedDB, plusieurs onglets possibles). La page s'affiche aussitôt avec les dernières données connues, puis se met à jour ; moins de lectures Firebase. Sans IndexedDB (certaines navigations privées), le site marche comme avant.
- **Chargement par page** : plans, troupes C33 et accès (Réglages) ne sont chargés qu'à la première ouverture de leur page, puis restent à jour. Le reste (villes, opés, défense, renseignements, classements) est chargé dès l'ouverture car plusieurs pages ou l'extension en ont besoin.

## Navigation (refonte 12/12/26)
Barre du haut bleu nuit et or (police MedievalSharp, seulement dans la barre) avec 7 entrées ; chacune a ses
sous-onglets dans la barre en dessous :
- **Accueil** : Maintenant.
- **Mes villes** : Registre, Recherches, Début de serveur (`calculs.html`).
- **Guerre** : Attaques (toujours ouverte en premier), Carte, Défense, Équilibre.
- **Renseignement** : Alliances ennemies, Fiches de villes, Classements.
- **Continent** : Plans.
- **Alliance** : Vue d'ensemble, Toutes les villes, Membres ajoutés, Troupes C33.
- **⚙ Paramètres** : Imports et villes, Réglages (thème automatique, clair ou sombre, et densité aérée ou compacte,
  gardés dans le navigateur : `localStorage.theme`, `localStorage.densite`).
Les sections reprennent la dernière page vue (`localStorage.secLast`). Pastilles de fraîcheur : Mes villes (orange si
les troupes de ma fiche sont anciennes), Renseignement (vert < 24 h, orange < 72 h, rouge au-delà, d'après le dernier
relevé de classements ou de rapports). Couleurs reprises de l'interface du jeu : parchemin, bleu nuit, or, titres
rouge sombre, liens bleus, boutons sarcelle.

## Départs (29/12/26)
Une seule règle de trajet pour tout le site (`trajetU`, `trajetEnv`, `trajetSen`) : tableau, éditeur, Chronologie, Par joueur, Carte, « Attaquer », zones, Défense.
- Minutes = distance × minutes par case ÷ (1 + bonus). Navires : 5 min par case plus 1 h, et eux seuls passent d'un continent à l'autre.
- Bonus = recherche de vitesse du joueur (`reglages/vitessesJoueurs` {joueurs:{pseudo:{inf, cav, sct, art, nav, sen}}}, niveaux 0 à 12, même table de % que le combat)
  + 0,5 % par point de foi (`reglages/foi`) : Ibria pour l'infanterie, la cavalerie et les scouts, Domdis pour l'artillerie et les navires, Evara pour les sénateurs.
  Saisie dans Mes villes → Recherches ; notre foi n'est jamais comptée pour un ennemi. Sans rien de saisi : vitesses de base.
- Sénateur : il part de la même ville que sa frappe, à sa propre vitesse, donc plus tôt. « À temps » veut dire que les deux peuvent encore partir.
- Jour d'arrivée : `vague.jour` = 1 pour une vague du lendemain (case « Lendemain »), absent ou 0 pour le jour de l'opé. Une heure décalée et celle du sénateur sont prises au
  plus près de l'heure qu'elles décalent. Sharestrings, message (« Arrival 00:30:00 (1 Jan 2027) ») et `src/controle-export.js` portent la date de chaque bloc.
- Dupliquer une opé avec une autre heure d'impact fait passer minuit aux vagues concernées.

Test : `tests/test_departs.py`.

## Organisation du planner (`index.html`)

- `index.html#vue` ouvre directement une vue (utilisé par la barre de `calculs.html`).
- Toutes les listes suivent le même en-tête : titre, case « Voir les terminé(e)s », bouton « + … » qui ouvre le
  formulaire juste en dessous (`details.addp`, bouton `data-open`).

### Maintenant
Annonce épinglée, châteaux perdus, mes ordres, depuis ta dernière visite, notre alliance, raccourcis.
Suggestions pour le site : collection `suggestions` (texte, fiche, statut `afaire` / `fait`, creeLe, maj), modifiables,
marquées faites puis rouvertes, supprimables ; les faites sont masquées sauf avec « Voir les terminées ».

### Mes villes
Ligne « Voir la fiche de » : Tous, une fiche par joueur, puis deux sous-onglets limités au joueur choisi dans « Je suis ».
- **Registre** : coordonnées, rôle, troupes, TS, hub de rattachement ; « + Ajouter une ville » dans son en-tête,
  modification sous la ligne de la ville (suppression dans le formulaire). Âge du dernier import stocké dans
  `fiches/{fiche}.importVilles` et `.importTroupes`, délai d'alerte dans Réglages.
- **Fortifications** (fiche d'une ville) : niveau du mur (repris de l'import des troupes) et postes de Rangers / Triaires
  (nombre et niveau, `villes/{id}.postes`).
- **Recherches** : recherches de combat par unité (`fiches/{fiche}.recherches`, niveaux 0 à 12), durabilité des
  bâtiments et fortifications (`fiches/{fiche}.durabilite`, enregistrée mais non utilisée dans la def conseillée, elle
  joue contre le siège) et foi des dieux Naera, Vexemis, Cyndros, Ylanna, commune à l'alliance (`reglages/foi`).
  Bonus = 0/1/3/6/10/15/20/25/30/35/40/45/50 % selon le niveau + 0,5 % par point de foi du dieu de l'unité
  (d'après les scripts de joueurs GFunky et Dfunky ; table confirmée par les recherches de durabilité du jeu).

### Carte
Vue `#carteatk` (voir « Carte unique ») ;
même opération que Attaques (`curOp`). Affiche nos villes de toutes les fiches (pleines = off / mixte, cadre = def / hub),
les villes des autres joueurs (rouge) et les cibles numérotées de l'opération. Clic sur une case : fiche de la case,
ajout comme cible (`operations/{op}/cibles`, joueur prérempli depuis les autres villes), et villes de départ proposées
du même continent, triées par temps de trajet pour l'unité la plus lente choisie (ou celle d'une vague de l'opération),
avec « partir avant » si une arrivée est indiquée. Vitesses de base en minutes par case (page Troops du site du jeu) :
Scout 8 ; Horseman, Druid, Arbalist, Praetor 10 ; Vanquisher, Sorcerer, Ranger, Triari, Priestess 20 ; Ram, Scorpion,
Ballista 30 ; Senator 40 ; navires 5, plus 1 h de chargement. Bonus : voir « Départs ».
Repris de l'extension « CotG Map » : villes ennemies importées depuis l'export JSON de la bibliothèque de rapports
(`renseignements/{x_y}` : joueur, alliance, ville, château, types de troupes vus en défense / attaque, note partagée ;
troupes 0 à 17 dans l'ordre de TS_DEFAULT, à vérifier), règles de couleur communes (`reglages/couleursCarte`), zones de
déplacement d'une ville choisie (anneaux par heure, unités de même vitesse regroupées, navires + 1 h) avec recherches de
vitesse par joueur (`reglages/vitessesJoueurs`, niveaux 0 à 12, voir « Départs »).
Carte dessinée : rendu original de style carte de jeu (prairie nuancée et touffes d'herbe, rives sableuses, eau aux
bords arrondis, forêts de feuillus et conifères, collines ombrées, montagnes enneigées, lumière douce ; petits
châteaux aux couleurs des joueurs) dessiné à partir du terrain enregistré, sans aucune image du jeu.
Relief du monde : fond `cartes/Cxx.webp` (une image par continent, 2400 × 2400 px,
24 px par case) dessiné à partir de la carte du monde au format Tiled : côtes et rivières à leur vraie largeur (forme
des tuiles d'eau utilisée comme gabarit), lacs, forêts, collines et montagnes avec relief ombré ; graphismes originaux,
sans ville, donjon ni boss (ce qui change dans le jeu reste dessiné par le site). Si le fichier du continent manque,
la carte dessinée reprend le relais. Script de génération : `outils/relief_carte.py`.
Fonds disponibles : C11, C33, C34, C42. Pour en ajouter un : `python3 relief_carte.py cartes/C31.webp 31 terrain` (demande `layers.pkl`, `featcls.pkl` et `img/image2.png`, qui ne sont pas dans le dépôt).
Fluidité (051226 28) : les gros rendus (Attaques, Défense, Carte, Plans, Troupes C33, Équilibre)
sont regroupés à un par image affichée (requestAnimationFrame), sautés quand leur onglet est caché et refaits à son
ouverture ; aucun rendu pendant un glisser-déposer. Mesure locale : 50 mises à jour reçues d'affilée, 7,4 s → 1,1 s.
Import des villes ennemies (volet « Villes ennemies : importer ») : fichier CSV (virgule, point-virgule ou tabulation), JSON
(export de la bibliothèque ou liste de villes) ou Google Sheet partagé par lien (lu via `gviz/tq?tqx=out:csv`, liens
mémorisés dans `reglages/sourcesCarte` avec « Actualiser »). Colonnes reconnues automatiquement (coordonnées « x:y »,
« C42 (x:y) » ou X / Y, joueur, alliance, ville, château, troupes déf. / att. en noms anglais ou français, note) ; exports
d'attaques entrantes lus côté attaquant ; aperçu avant enregistrement ; nos villes ignorées ; note existante conservée.
Disponibilité à temps (Attaques et Carte d'attaque) : pour chaque ville, trajet = distance × vitesse de l'unité la plus lente
de la vague, départ au plus tard = arrivée (jour de l'opération + heure de la vague, sinon prochaine occurrence de l'heure)
− trajet, marge par rapport à maintenant. Grille : « N dispo à temps » sur chaque case libre (villes avec l'unité, même
continent, pas déjà engagées). Éditeur de case : villes triées à temps d'abord (✓ / ⛔ TROP TARD), trajet et heure de départ.
Carte : villes proposées triées à temps et libres d'abord, « Attribuer à cette case » quand une cible et une vague sont choisies.
Fenêtre « Attaquer… » (bouton dans la case choisie d'une ville ennemie) : type assaut / cata (aller-retour) ou siège (les
troupes restent), arrivée (jour + heure ou vague existante), filtres infanterie / cavalerie / mystique / siège / navale et
sénateur (indifférent, avec, sans). Liste les villes de toutes les fiches avec troupes, unité la plus lente (sénateur
compris s'il part), trajet, aller-retour, départ au plus tard, retour en ville, état (disponible, programmée sur cette
frappe, occupée = même type de troupe déjà engagé sur un créneau départ→retour qui se chevauche, trop tard, autre
continent). « Programmer » crée au besoin la cible et la vague puis l'affectation ; « Refrapper dès … » propose l'arrivée la
plus tôt pour une frappe suivante après retour. Retour supposé à la même vitesse qu'à l'aller (à vérifier en jeu).
Membres de l'alliance (Attaques, volet au-dessus d'« Envois par joueur ») : ajout d'un joueur sans fiche, à la main
(pseudo + un château par ligne « X:Y troupe nombre [nom] ») ou par import CSV / Google Sheet au format Player · Coordonnées ·
Troupes · Nombre (TS à défaut de Nombre). Crée une fiche marquée `membre: true` et ses villes (`fiches/{id}/villes/{x-y}`,
unités home = total = nombre) ; un joueur déjà existant est complété. Un château sans X:Y est quand même inscrit (nom de la colonne Coordonnées, ou « Château à préciser » ; un joueur sans
château en reçoit un) : on peut lui attribuer des attaques, sans calcul de trajet, et son message dit de vérifier dans le
jeu qu'il arrive à temps. Quand ses X:Y sont donnés plus tard avec le même nom, le même château est complété (les
attaques déjà attribuées restent liées).
Les membres apparaissent dans le choix des villes du plan et ont chacun leur fichier texte.
Types de troupes : chaque ville affiche ses troupes (plus gros effectif d'abord, 3 types au plus, sénateurs toujours
indiqués, ex. « 20k Vanquisher · 3k Ram · 1,5k Scorpion · 2 Senator ») dans les cases du plan, la liste des villes de
l'éditeur et Envois par joueur. Source : unités importées (CSV de troupes) ou, à défaut, types de troupes de la ville.
Villes proposées : par défaut, seulement celles du continent de la cible (plus les châteaux sans coordonnées), dans
l'éditeur de case et dans la fenêtre « Attaquer ». Case « Toutes les villes » pour voir celles des autres continents
(mémorisée pour l'éditeur).
Vague qui demande une troupe précise (Ram / Scorpion, Sorcerer, Vanquisher, Horseman…) : l'éditeur ne propose que les
villes qui ont cette troupe ; « Toutes les
villes » lève aussi ce filtre et indique combien de villes sont cachées.
Confort du plan (051226 26) : bouton « Annuler » dans la notification après un dépôt de tuile, un déplacement ou un
retrait ; en-têtes des vagues fixes au défilement ; liens modifier / suppr. visibles au survol (écrans avec souris) ;
tuiles triées par distance à la cible survolée ; vague « + Sénateur sur chaque envoi » (champ `sen` de la vague, coche
la case sénateur des envois de cette vague) ; format de date du jeu et sharestrings dans des volets repliés.
Onglets de continent : quand les cibles d'une opération sont sur plusieurs continents, des onglets (« Tous », « C11 · 2
cibles », « C34 · 1 cible »…) apparaissent au-dessus du plan et de la Carte d'attaque. Dans le plan, l'onglet filtre les
cibles et règle le continent des tuiles ; sur la carte, il affiche ce continent. Les deux onglets restent synchronisés.
L'opération reste une seule opération (mêmes vagues, envois et messages).
Les onglets sont toujours affichés ; « + Continent » ajoute un onglet avant d'avoir des cibles dessus (champ `conts` de
l'opération), et le × le retire tant qu'il n'a aucune cible.
Tuiles à glisser (Attaques, colonne collante à gauche du plan ; pendant le glisser, les cases compatibles sont colorées en vert, celles trop tard ou sur un autre continent en orange, les autres grisées) : une tuile par château (joueur, coordonnées, types de troupes, « déjà n× »),
filtres joueur / continent (par défaut ceux des cibles) / troupe ; glisser-déposer sur une case du plan crée
l'affectation, ou ajoute un joueur suivant si la case est prise. Avertit si le château n'a pas l'unité de la vague
ou arrive trop tard. Glisser-déposer à la souris (ordinateur).
Correction : une case attribuée se glisse vers une autre case (déplacement : nouvelle affectation, ancienne supprimée,
heure décalée remise à celle de la vague) ou vers les tuiles (retrait du plan).
Plusieurs joueurs par case : lien « + joueur » sous une case attribuée (même cible, même vague). Le 1er envoi garde
la clé `cible__vague`, les suivants `cible__vague__2`, `__3`… Chaque joueur ne voit que ses envois dans son message ;
« Attribuer » sur la carte et « Attaquer » ajoutent un joueur au lieu de remplacer celui déjà inscrit.
Sénateur (éditeur de case du plan) : case « + Sénateur », nombre et heure d'arrivée, par défaut 1 s après la frappe
(10:00:00 → 10:00:01, `SEN_DELAI`). Le sénateur part de la même ville, en envoi séparé (40 min/case) : ligne à part dans
Envois par joueur, dans le message en jeu (avec son heure de départ) et son propre code à importer. Champs `sen`, `senN`,
`senH` de l'affectation ; « Attaquer » sur la carte coche la case quand un sénateur est envoyé.
Contenu du message en jeu (depuis 051226 19) : nom de l'opération, puis une ligne par envoi « ville de départ (X:Y) /
ville d'arrivée (X:Y) / HH:MM:SS / SIÈGE, ASSAUT, CATA ou SIÈGE + SÉNATEUR / réelle ou fake », classée par heure d'arrivée ; le sénateur a sa ligne, marquée
« (sénateur) ». Nom de la ville d'arrivée : renseignements de la carte, sinon pseudo du joueur ciblé.
Message en jeu (Attaques › Envois par joueur) : « Message en jeu (.txt) » pour le joueur choisi, « Un fichier par joueur
(.zip) » (JSZip chargé à la demande depuis jsDelivr, sinon un téléchargement par joueur) et aperçu copiable. Chaque fichier
ne contient que les envois du joueur : départ au plus tard (arrondi à la minute inférieure), ville de départ, type, unité,
cible, arrivée, trajet, fake, note, puis ses sharestrings.

### Défense
- Composition de l'attaque (facultative : Vanquisher, Cavalier, Sorcière, Druide, Bélier, Scorpion, Navire) dans
  `menaces/{id}.compo`. La carte de la menace affiche une **def conseillée** et une **alternative** : défense moyenne de
  chaque unité face au mélange d'attaque, nombre pour égaler l'attaque, villes qui ont l'unité (de la plus proche à la
  plus loin). Classement : unités disponibles d'abord, puis défense par ressource dépensée (pas de limite de place en
  renfort). L'ajout de renfort présélectionne l'unité conseillée.
- Couverture réelle : défense en points face à l'attaque (sur place + renforts, avec mur, recherches, foi et postes),
  repères égaler (= attaque) et écraser (4 × l'attaque). « Couverte » = écrasée ; entre 1 et 4 fois, « Tient un assaut ».
  Plan de renfort en un clic (unité conseillée d'abord, villes les plus proches, villes trop tardives écartées) : d'abord pour
  égaler, puis, une fois égalée, pour écraser.
- Siège (29/12/26, `vaguesSiege`) : 10 % de pertes par vague au lieu de 50 %, une vague par heure ; 4 fois l'attaque = 3 vagues, 11,1 fois = une seule.
- Continents (`rfPasse`) : les troupes à pied d'un autre continent ne sont ni proposées ni comptées comme disponibles ; les Stinger viennent par la mer.
  L'ajout à la main reste possible (Galleys, portail ouvert), avec un avertissement.
- Pour la ville menacée sont comptés : le mur (unités terrestres ; +1 % au niveau 1 à +50 % au niveau 10), les
  recherches de son propriétaire et les unités doublées par les postes : Ranger, Triari et Priestess (30 au niveau 1 à 2 000 au niveau 10 par poste), Ballista (4 à 250).
- Données (`DEF_STATS`, `OFF_ATK` dans `index.html`) : wiki Crown of the Gods, valeurs de base. Ranger d'après sa
  fiche (déf. 40 / 10 / 25 / 15).

### Liaison avec la bibliothèque de rapports
Extension 0.5 et plus : types de troupes seulement (plus de quantités) et renforts (`reinforcers`) rangés à leur ville d'origine (`renf`, `renfDate`). La liaison démarre quand le serveur a confirmé les renseignements (`onSync` du shim, `cbPret`) : avant, une page rechargée sans changement ne démarrait jamais la liaison. Depuis le 19/12/26, le site redemande les nouveaux rapports toutes les 30 s et au retour sur l'onglet (`cbVeille`) ; l'état de la liaison s'affiche aussi dans Troupes par joueur et dans Alliance → Membres ajoutés.

L'extension « CotG Battle Library » (0.3 et plus) range les rapports de combat que le joueur ouvre dans le jeu (lecture
des seules réponses de rapports, aucune requête envoyée au serveur). Si le planner est ouvert dans le même navigateur, sa
passerelle `bridge.js` donne les rapports déchiffrés (messages de page `__CBQ__` / `__CB__`, même origine uniquement,
jamais de contenu brut). Le site n'enregistre pas les rapports : il met à jour les villes ennemies (`renseignements`) avec
les mêmes règles que l'import du fichier, plus les quantités (`defN` : restants après le dernier combat connu, `atkN` :
plus gros envoi vu), affichées dans la fiche de la ville sur Carte d'attaque. `reglages/bibliotheque.recu` : dernier
envoi ; `localStorage.cbSince` : dernier rapport reçu dans ce navigateur.

### Alliances ennemies
Liste en lecture seule de toutes les villes ennemies connues (`renseignements`, nos villes exclues) : par alliance
(avec la somme des troupes connues), par joueur ou toutes les villes. Filtres : recherche, alliance, continent, troupe
vue (en défense, en attaque ou les deux), châteaux seulement. Quantités et dates des derniers rapports, notes.

### Plans
On colle un sharestring de plan de ville (`[ShareString.1.3]`, celui du jeu et de CotG Optimizer), avec un nom et une
note. Une ligne par plan (nom, auteur, principaux bâtiments, bouton Copier) ; en dépliant, le dessin (grille 19 × 19,
lettres) et le nombre de chaque bâtiment. Modifier, supprimer, filtrer par auteur ou chercher par nom. Collection
`plans` (nom, note, texte, fiche, creeLe, maj). Codes des bâtiments repris de CotG Optimizer (theladystar, GitHub).

### Classements
Classements du jeu (Offense, Défense, Militaire, Score, réputations, unités tuées, pillage, cavernes, boss ; côté
alliances : réputation, militaire, score, joueurs, villes, plus Offense / Défense / Militaire en somme des joueurs),
par monde et par continent, avec leur évolution. Les chiffres viennent de l'extension « Base de données des unités »
(2.3 et plus) : le joueur coche ses continents dans le jeu et clique « Tout relever » (aucun relevé automatique).
Si le planner est ouvert dans le même navigateur, la passerelle `bridge.js` de l'extension lui passe les nouveaux
points (messages de page `__CUQ__` / `__CU__`, même origine uniquement) ; la page les enregistre avec la connexion
de la personne. Dernier point envoyé : `localStorage.clSince` (par monde).
- Bloc « À surveiller » : variations d'au moins 5 % sur 24 h (défense, offense, militaire, unités tuées, réputation
  offensive), présentées comme des indices.
- Tableau trié, mini-courbe par ligne, courbe jusqu'à 8 noms, fiche (tous les classements, 24 h et 7 jours, profil
  offensif / défensif / équilibré d'après Offense et Défense), « Notre alliance » mise en avant, fraîcheur des données.
- Collection `classements/{monde~continent~p|a~nom}` : `{w, c, sc, n, al, s:{clé:{t:valeur}}, maj}` (écrite en
  fusion, `set(…, {merge:true})`) ; `reglages/classements` : `labels`, `frais`, `recu`, `notre`.
- Onglet autonome : ne lit ni ne modifie Attaques et Carte d'attaque.

## Début de serveur (`calculs.html`)

Même barre principale que le planner ; ses onglets propres sont en dessous :
« Au quotidien » (Recrutement, Raids) et « Préparer une cité » (Ma cité, Cabines, Castle).

- **Ma cité** : paramètres communs saisis une seule fois (recherche Construction Speed, fer envoyé par jour, Cabines
  démolies par groupes de…, plan de la cité : Barracks, Arenas, Académies, Marchés, Entrepôts, Tours, Castle) ;
  fer, pierre et bois par jour repris des raids d'une ville du Recrutement ou saisis à la main.
- **Castle** : Solveur (avec les Arenas et Barracks du plan de Ma cité, nombre et niveau de Cabines pour que le château
  soit construit et rempli — objectif de zerks — le plus tôt, soit max(construction, remplissage) minimal ; construire
  plus vite que le remplissage ne sert à rien, donc parmi les combinaisons à quelques heures du meilleur délai (3 h par
  défaut), le moins de pierre perdue ; la réponse indique si c'est le fer qui fixe le délai ; clic sur une des 10
  meilleures lignes pour la simuler). Deux réponses : ressources suffisantes (fer sans limite) et avec le fer envoyé
  par jour. Simulateur détaillé avec courbe (choix « Ressources suffisantes » / « Mon fer par jour »).
  Choix de la troupe du château (`TROUPES_CASTLE` dans `src/calc-engine.js`, fiches du jeu du 24/10) : temps
  d'enrôlement, places par unité, coût et bâtiment de recrutement (Training Arena, Écurie, Tour du sorcier, Académie,
  Forge ; même courbe de vitesse +5 % … +150 % pour tous). Les emplacements « Arenas » du plan deviennent les bâtiments
  de la troupe choisie. Fer, bois et pierre par jour de Ma cité limitent le recrutement ; l'or n'est pas limité.
  Simulateur : nombre de chaque bâtiment militaire saisi à la main (Training Arenas, Écuries, Tours du sorcier,
  Académies, Forges, Barracks), avec une troupe et un objectif par type de bâtiment ; les files recrutent en parallèle,
  places et ressources partagées (`castleMix` ; `castleCombo` = une seule file, pour le Solveur).
- **Cabines** : niveau et nombre optimaux pour construire toute la cité au niveau 10 le plus vite possible
  (10 emplacements par niveau de Basilica), plan de démolition groupe par groupe (suit l'optimum par défaut,
  paramètre `gardees` de `cabDemolition` ; « Un autre cas » pour tester ses valeurs).
- **Recrutement** : une fiche par ville du planner, raids en cours (une ligne = une armée en boucle), remplis depuis une
  capture du rapport (Tesseract.js dans le navigateur, contrôle Carried − Expended = Profit) ; zerks financés par
  heure à partir du fer net des pertes, 10 % gardés pour le raffinage, niveau des Training Arenas pour un recrutement
  continu, raids nécessaires et surplus à raffiner. Le formulaire alimente aussi le Journal des raids.
- **Raids** : Simulateur (troupes à envoyer, mélanges Ranger : Triaire, peut suivre les troupes à la maison de la
  ville ouverte dans Recrutement), Journal des raids et Synthèse par configuration.
- Coller une capture dans le planner ouvre Début de serveur › Recrutement (`src/planner-addons.js`).
- Saisies « 150k », « 1,5M » acceptées ; nombres affichés « 1 000 000 ».

Fichiers : `src/calc-engine.js` (moteurs, portage formule par formule des classeurs Excel Crown),
`src/calc-data.js` (données du jeu).

Firestore : `fiches/{fiche}/calculs/reglages` (réglages), `fiches/{fiche}/raids/{id}` (journal),
`fiches/{fiche}/recrutement/{ville}` et `…/rapports/{id}` (Recrutement).

## Finitions de design (121226 17)

- **Icônes de troupe** : petits dessins originaux (épée, arc, magie, fer à cheval, siège, bateau, œil, couronne) devant chaque troupe — planner, tuiles, Mes villes, Alliance, fiche. Aucune image du jeu.
- **Couleurs unifiées** : une seule palette par type (off, déf, mixte, hub ; siège, assaut, cata, fake), en clair et en sombre (`--off-bg/fg/bd`, etc.).
- **En-têtes de tableau fixes** : ils restent visibles sous la barre du haut, ou en haut du cadre quand un long tableau défile.
- **Pages vides** : encart pointillé avec une icône et la marche à suivre.
- **Glisser-déposer** : même repère pendant le glisser, éclair sur l'élément déposé, « Annuler » partout (y compris le suivi en Renseignement).
- **Nombres** : un seul format compact (`nC` : 5 432 · 12 k · 1,5 M · 2,1 Md), chiffres de même largeur, colonnes de nombres à droite.

## Grosses opés (121226 19)

Quand plusieurs joueurs sont sur la même case (même cible, même vague), la case se résume : nombre d'envois, fakes, envoyés (✓), villes en double (⚠) et une pastille par joueur (couleur du joueur, toi en gras, fake en pointillés). Un clic déplie la case pour déplacer ou modifier un envoi ; « Replier » la referme. Réglage « Cases chargées » à côté de « Sens » : résumées dès 3 envois (par défaut), dès 2, ou toujours détaillées. Le dépôt d'une tuile sur une case résumée fonctionne toujours.

Alertes de l'opé (même version) : `opProblems()` repère les châteaux sans l'unité de la vague (hors fakes), les villes engagées sur plusieurs cases, les départs d'un même joueur à moins de 2 min et les villes supprimées. Chaque envoi en tort est encadré en rouge avec sa raison ; une case résumée affiche « ⚠ N problèmes » ; la barre « ⚠ problèmes » (trois vues) liste tout et un clic amène à la case. Les départs passés sans statut « parti » ne sont qu’un rappel gris groupé dans la barre (jamais en rouge dans les cases, plus rien une fois l’attaque arrivée). Rien n’est envoyé hors du site.

Ménage (même version) : l'onglet **Hubs et ressources** est retiré (non relié au jeu) avec son code, la colonne « Hub » du registre et le choix du hub dans la fiche ville ; les données déjà saisies restent dans la base. Le rôle de ville « Hub » est conservé. **Accueil** : le fil « Depuis ta dernière visite » montre 5 lignes (« Voir plus »), et les blocs du bas prennent toute la largeur quand une colonne est vide.

## Section Alliance (121226 20)

Nouvelle entrée **Alliance** dans la barre, après Continent :
- **Vue d'ensemble** : une ligne par pseudo, qui regroupe les membres ajoutés à la main et les joueurs de Troupes C33 (badges AJOUTÉ / C33). Villes, continents, TS off / déf, troupes principales, date de mise à jour ; filtres continent, troupe, source ; fiche à droite avec ses villes et son relevé C33. Les comptes du site n'y figurent pas (ils restent dans Mes villes).
- **Toutes les villes** : chaque ville des membres ajoutés avec ses troupes ; les joueurs C33 sans villes saisies y figurent avec leurs châteaux relevés.
- **Membres ajoutés** (ancien Mes villes → Alliance) et **Troupes C33** (ancien Continent → Troupes C33) y sont déplacés, inchangés.

Continent sans coordonnées (même version) : une ville sans X/Y peut porter un continent (`cont`). Choix rapide « Continent ? » dans Alliance → Toutes les villes, dans la fiche d'un joueur et dans Membres ajoutés (avec « Annuler ») ; champ « Continent (sans coord.) » dans le formulaire de ville (X/Y deviennent facultatifs, mais il faut alors le continent) ; dans la saisie des membres, « C11 Vanquisher 90000 Château sud » note le continent. `cityCont(c)` sert partout où l'on classe les villes par continent (Mes villes, filtres, Binôme, Alliance, Troupes C33).

## Dessin de la carte (121226 22 et 23)

Fonds : relief (image `cartes/Cxx.webp`), sinon carte dessinée (terrain dessiné). À partir de 100 % de zoom, un château est crénelé (`maCastle`), les autres villes sont un petit bourg (`maTown`), à la couleur du joueur (plein pour off et mixte, lettre du rôle au zoom), bleu pour un allié hors fiches, couleur de la règle pour les autres (`maEnemyCol`). En dessous, cases colorées.

## Paramètres → Imports et villes (151226 26)

Nouvelle entrée **⚙ Paramètres** dans la barre, avec deux onglets : **Imports et villes** et **Réglages** (l'ancien Réglages, inchangé, sauf que l'import y est remplacé par un lien vers le nouvel onglet).
- **1 · Pour quel joueur ?** : liste des joueurs en deux groupes (comptes du site / membres ajoutés) et « + Nouveau joueur… » pour taper un nom (membre ajouté ou compte). Si le nom existe déjà, sa fiche est choisie.
- **2 · Ses fichiers CSV** : le dépôt de CSV habituel (villes et troupes), appliqué au joueur choisi.
- **3 · Villes de <joueur>** : toutes ses villes (coordonnées, continent, château, troupes, TS, mise à jour), recherche, « Tout cocher » et **Supprimer les villes cochées** (deux clics pour confirmer, puis « Annuler » dans la notification pour les remettre).
Le menu de l'avatar « Importer mes CSV » ouvre directement cet onglet.

## Thème automatique (151226 27)

Avec le thème « Automatique (comme l'ordinateur) » et un ordinateur en mode sombre, une partie des règles du mode sombre ne s'appliquait pas (elles ne visaient que le thème « Sombre » choisi à la main) : villes sans rôle en case claire avec texte illisible, onglet actif peu visible, montants off pâles, etc. Désormais `applyTheme()` pose `data-theme="dark"` ou `"light"` selon l'ordinateur (et suit son changement) ; le réglage enregistré reste « Automatique ». Ajout aussi des couleurs sombres pour « pas encore de fiche » (Réglages) et « dispo à temps » (plan d'attaque).

## Relevé des villes en CSV (161226 28)

Guerre → Carte, panneau **Relevé des villes (CSV)** sous la carte : on dépose le CSV du relevé (colonnes Ville, Joueur, Score, Alliance, Alliance (nom complet), X, Y, Continent, Type, Image, Date relevé ; séparateur ; ou ,). Aperçu (villes par continent, châteaux/villes, alliances), puis « Mettre sur la carte ».
- Chaque ville va dans `carte/autres_Cxx` de son continent avec joueur, alliance, nom de ville, château ou ville, score et date (`src:"releve"`).
- Un nouveau relevé remplace l'ancien sur la même zone ; la saisie à la main est gardée (sauf aux coordonnées que le relevé redonne). « Annuler » remet la carte d'avant.
- Les villes de notre alliance (choisie dans Classements) sont dessinées en bleu sur la carte, et ne sont jamais proposées comme cibles ; les autres apparaissent comme ennemies, avec leur alliance et le nom de la ville au survol et dans la case.

## Attaques entrantes (251226 01, cases compactes 251226 02)

Guerre → Défense, panneau **Attaques entrantes** (`src/entrantes.js`) au-dessus des trois colonnes, inchangées. On dépose l'export du jeu « Alliance_Incoming-HHMMSSJJMMAAAA.csv » ; les attaques internes sont écartées.
- **Unité la plus lente** : (arrivée − détection) ÷ distance donne les minutes par case ; l'unité retenue est celle dont le bonus de vitesse (0 à 100 %) tombe sur un demi-pourcent (bases 8 / 10 / 20 / 30 / 40), à 1,5 s près. Bonus = palier de recherche + moitié de la foi : `enFoiDe` prend la foi saisie, sinon les valeurs qui expliquent toutes les attaques sûres de l'alliance, et écarte les lectures impossibles (marge de 2 points de foi). S'il en reste deux, elles sont affichées toutes les deux (« Cavalerie ou scouts », « Siège ou infanterie », « Siège ou sénateur »). Une attaque détectée 20 h pile avant l'arrivée n'a pas de vitesse lisible (`tard`) : trajet d'au moins 20 h, donc « Siège ou sénateur ». Autre continent = flotte, contenu caché. « Siège ou sénateur » est tranché quand le même joueur a un siège certain à un autre bonus ; ce bonus de sénateur vaut pour son alliance dans le même export. Un claim au-dessus de 0 vaut sénateur.
- **Ciblée / dispersée** : dispersée = le château vise 3 villes ou plus (`EN_SEUIL`). C'est un indice, pas une preuve.
- **Après l'impact** (251226 03, vu sur l'export du 25/12 à 16:05) : le type devient « Sieging », « Arrives » donne l'heure du prochain tic, « Attacking TS » et « Senator Claim » se remplissent. Jusqu'à 5 000 TS (`EN_FAKE`) c'est un fake, au-dessus l'attaque est réelle même si le château vise plusieurs villes. Les sièges de notre propre alliance sont écartés.
- **Troupes** : icône et nom de chaque troupe (`EN_TR`) d'après le rapport de combat du château (`renseignements`) ; « vu en rapport » s'il date de cette attaque, « à confirmer » s'il est plus ancien, sinon unité déduite de la vitesse. Mise à jour dès qu'un rapport arrive.
- **Blocs** : Sénateur en approche, À surveiller, Attaques dispersées ; choix du joueur, décision par ville (plus de carte ici depuis le 29/12/26 : Guerre → Carte), heure seule sur les cartes dans les 24 h, unité précisée par les rapports de combat (`renseignements`).
- **Heures** : le décalage du serveur se déduit de l'heure de l'export (dans le nom du fichier), modifiable par « Avance sur le serveur ». Affichage à l'heure de l'ordinateur ; « Organiser les renforts » crée une menace à l'heure du serveur (celle à régler dans le jeu).
- **Export suivant** : attaques nouvelles et disparues, TS attaquant et claim dès que le jeu les donne. « Annuler » remet l'export précédent.

Firestore : `reglages/attaquesEntrantes` {json (toutes les attaques dans un seul document), vu (clés de l'export précédent), off (UTC), exp, nom, par, diff, t} · `reglages/attaquesDecisions` {d:{x_y:décision}} · `reglages/foiEnnemie` {al:{alliance:{ibria, domdis, evara}}}, facultatif (bloc « Foi de l'alliance ennemie »).
Importer plusieurs fois : chaque export remplace le précédent. Le même fichier deux fois ne change rien ; un fichier plus ancien que la liste affichée demande confirmation ; « Annuler » n'efface pas l'export d'un autre joueur. Les attaques « nouvelles » sont comptées une par une, même si un château en envoie deux sur la même ville. Une décision vaut pour les châteaux qui attaquaient quand elle a été prise (48 h au plus) : elle passe « à revoir » si un autre s'y ajoute, et disparaît avec eux. Une menace finie ne se rattache plus à une nouvelle vague ; si une attaque arrive avant l'heure de la menace, un lien l'avance.

Continents : une ligne de boutons sous les joueurs, dès que l'alliance est attaquée sur deux continents. On peut en choisir plusieurs ; le choix est gardé sur l'ordinateur de chacun, et le nombre de villes masquées reste écrit sous le titre. Un continent où le joueur affiché n'a aucune ville attaquée est ignoré.

Villes défendues : le bouclier d'une carte (ou le bouton « Marquer défendue » à droite) la fait passer sur la ligne « Défendues », la première, pour tous les joueurs ; un deuxième clic la remet dans la liste. Enregistré dans `reglages/attaquesDecisions` {f:{x_y:{t, c, par}}}. La ville y reste d'un import à l'autre tant qu'un des châteaux qui l'attaquaient est là (48 h au plus, sauf siège en cours) ; un autre château qui s'y ajoute affiche « nouvelle attaque », un clic confirme.

Tests : `tests/test_entrantes.py`, `tests/test_defense.py`, `tests/test_imports.py` et `tests/test_continents.py` (données inventées).

## Heure du jeu, troupes et cases à deux (271226 02)

- **Heure du jeu** : le jour et les heures d'une opé ou d'une menace sont ceux de l'horloge du jeu. « Trop tard », « dispo à temps », la Chronologie, la Carte d'attaque et la fenêtre « Attaquer » les comparent à `jeuNow()`, jamais à l'horloge de l'ordinateur : tous les joueurs voient la même réponse, quel que soit leur fuseau. Défense garde « Partir avant » à l'heure de l'ordinateur (« chez toi »). Le décalage n'est pas ajusté tout seul : si l'horloge de l'accueil ne colle plus à celle du jeu (changement d'heure de mars ou de novembre), changer « Heure du serveur » dans Réglages.
- **Écrire dans la base** (`src/firebase-shim.js`) : `update` garde les anciens sous-objets, `replace` remplace en entier chaque champ donné, `transaction` lit puis écrit d'un seul geste. Une ville corrigée à la main ou un château de membre réimporté ne garde donc plus ses anciennes troupes, et « Retirer » / « Réinitialiser » (Classements) effacent vraiment.
- **Deux joueurs sur la même case** : tout envoi passe par `affPose`, qui relit la case au moment d'écrire. Place prise entre-temps : l'envoi va à la suite. Envoi changé ou retiré par un autre pendant la saisie : rien n'est écrit et un message le dit. Sans réseau, l'envoi est refusé au lieu d'être écrit plus tard.
- **Attaques entrantes** : si « Notre alliance » est réglée sur l'alliance qui attaque, la liste reste affichée et un message le signale.

Test : `tests/test_base.py` passe par la vraie couche d'accès, avec une base partagée par plusieurs navigateurs (`tests/fausse_base.py`, `tests/faux-firebase/`) et trois fuseaux horaires. Données inventées.

## Accès, sauvegarde et adresses mail (271226 03)

- **Trois droits**, lus dans `reglages/acces` par `src/firebase-shim.js` : `emails` = joueurs (tout modifier), `lecture` = lecture seule (tout voir, rien enregistrer), `chefs` = responsables. Les responsables sont les deux comptes écrits dans les règles Firebase ; ils s'inscrivent eux-mêmes dans `chefs` à leur première visite, pour que la liste les affiche sans adresse dans le code public. Eux seuls changent les accès, suppriment un joueur et restaurent une sauvegarde.
- **Règles Firebase** : `firestore.rules`, à publier à la main (Firestore Database, onglet Règles) après avoir mis les deux vraies adresses dans `chef()`, et seulement une fois la version 271226 04 en ligne. Pour remettre une version plus ancienne du site, remettre aussi les règles d'avant (onglet Règles, historique à gauche). Tant que l'ancienne version est en place, Réglages le signale et « Lecture seule » reste indisponible ; les boutons sont déjà réservés, mais seulement par la page.
- **Ajouter ou retirer une adresse** : la liste est relue au moment d'écrire (`accChange`), deux ajouts en même temps ne s'écrasent plus.
- **Sauvegarde** (`src/sauvegarde.js`, Réglages → Sauvegarde) : toute la base dans un fichier JSON, sans adresse mail ni liste des accès. « Restaurer » compare le fichier à la base et propose, joueur par joueur et opé par opé, de remettre ce qui a disparu ; ce qui a été modifié depuis n'est remplacé que si on le demande, et la version d'avant est alors enregistrée d'abord. Une nouvelle collection doit être ajoutée à `SV_BASE` ou `SV_SOUS` : le test échoue si elle manque.
- **Adresses mail** : visibles seulement dans le menu de l'avatar et dans Réglages → Accès. « Se déconnecter » efface aussi la copie locale des données ; un accès retiré la fait effacer à la prochaine ouverture, ou tout de suite si la page est ouverte.

Test : `tests/test_acces.py` (règles comprises, lues par `tests/regles.py`).

## Lectures réduites et base qui ne répond plus (271226 04)

- **Pourquoi** : l'offre gratuite de Firestore donne 50 000 lectures par jour à toute l'équipe, une par document reçu, et tout est recompté après 30 minutes d'absence. Une ouverture relisait presque toute la base (environ 4 400 lectures) ; elle ne demande plus que ce qui a changé.
- **Comment** (`src/firebase-shim.js`, « lectures réduites ») : renseignements, fiches de villes, classements, villes, cibles, vagues, envois et journaux sont lus dans la copie locale du navigateur. Chaque écriture porte l'heure du serveur dans `_maj` (la page ne voit jamais ce champ) et chaque suppression laisse une trace dans `supprimes`. À l'ouverture, on demande seulement les documents et les traces plus récents que la dernière visite.
- **Garde-fous** : tout est relu à la première visite, si la copie locale est incomplète, 3 jours après la première lecture puis tous les 14 jours, et quand le nombre de documents (vérifié une fois par jour) n'est pas celui du serveur. Réglages → Sauvegarde → « Relire toute la base » le fait à la demande.
- **À savoir** : toute écriture doit passer par `src/firebase-shim.js`. Les règles Firebase refusent celles qui ne portent pas l'heure du serveur, donc une page restée ouverte depuis une version plus ancienne n'enregistre plus rien tant qu'elle n'est pas rechargée. Une modification faite dans la console Firebase n'arrive chez les autres qu'à la relecture complète suivante.
- **Bandeau** : si la base ne répond plus depuis dix secondes, ou si une écoute est refusée, un bandeau le dit avec la cause (internet, quota du jour et son heure de reprise, panne). Il prévient aussi quand un changement reste sans réponse alors que la connexion est bonne.
- **Quota de lectures dépassé** : constaté sur la vraie base le 27/12/2026, Firestore refuse alors les transactions et les comptes (« Quota exceeded »), mais sert encore les écoutes ; les écritures ont leur propre quota (20 000 par jour). `transaction` lit dans ce cas la copie locale, tenue à jour par les écoutes, au lieu de refuser l'action jusqu'à 09:00 le lendemain. Pour voir la consommation : Firebase, Firestore Database, onglet Utilisation.
- **Requêtes** : Firestore refuse une limite au-dessus de 10 000 documents.
- **Suppressions** : retirer un joueur efface aussi ses raids, ses calculs, son recrutement et ses envois dans toutes les opés (une ligne au journal de chacune) ; supprimer une opé efface aussi son journal.

Test : `tests/test_lectures.py`, avec une copie locale gardée d'une visite à l'autre et un compteur de lectures.

## Affichage (271226 05)

- **Largeur** : `.wrap`, `.topin` et `.subin` ont la même largeur (toute la fenêtre, 2 560 pixels au plus). Une balise de fermeture en trop sortait 16 pages du cadre depuis le 12/12.
- **Adresse** : `showView` inscrit la page dans l'adresse (`#attaques`). Un rechargement la rouvre, « Précédent » et « Suivant » passent d'une page à l'autre. Sans rien dans l'adresse, on arrive sur l'accueil.
- **Mes ordres** : un ordre disparaît de l'accueil quand son heure d'arrivée est passée (heure du jeu) ; « voir les passés » les remontre.
- **Coller une image** (`src/planner-addons.js`) : sans effet pendant une saisie ou dans une fenêtre ouverte.
- **Supprimer une ville** : la confirmation cite les opés à venir et les renforts où elle est engagée (`villesEngagees`).
- **Début de serveur** (`calculs.html`) : même barre, mêmes couleurs, thème choisi dans le planner. Les styles y sont recopiés d'`index.html` : changer les sections ou les couleurs dans les deux fichiers, le test échoue sinon.
- **Contrastes** : au moins 4,5 pour tous les textes, en clair et en sombre.
- L'onglet « Binôme » s'appelle « Équilibre » (son nom dans le code reste `binome`).

Test : `tests/test_affichage.py`.

## Châteaux perdus, opé et défense (281226 01)

- **Alerte « châteaux perdus »** (`src/perdus.js`) : un encart à l'accueil et une cloche sur toutes les pages, avec ses propres pertes d'abord, les 3 châteaux qui ont le plus d'attaques prévues et un bouton vers Guerre → Attaques, où la liste complète est au-dessus du plan. Elle se met à jour seule chez ceux qui ont le site ouvert ; il n'y a pas de message en plus.
- **Perdu** = l'information la plus récente, relevé des villes ou rapport de combat, donne la case à un joueur d'une autre alliance, et elle est plus récente que la fiche. Un château passé à un allié n'est pas une perte. Tout est recalculé à chaque changement : repris, remis à jour ou retiré de la fiche, il sort de l'alerte.
- **`reglages/perdus`** {l:{"x:y":{n, al, vu}}, maj, par} est écrit par le navigateur qui importe un relevé (la première fois, à partir des relevés déjà sur la carte), pour que les autres ne lisent pas les relevés entiers. Un rapport sur une ville de nos comptes est maintenant gardé s'il la donne à une autre alliance.
- **Un château perdu n'est plus proposé** dans les tuiles, le choix de la ville, les villes libres, la fenêtre Attaquer et les renforts (`pdDe`). Ses envois sont marqués dans le tableau, la chronologie et « Par joueur ».
- **Problèmes de l'opé** : « engagée sur N cases » ne compte plus que les vrais envois.
- **Vague sans unité** (`envVit`) : le trajet est celui de la troupe d'attaque la plus lente du château, à défaut de sa troupe de défense la plus lente ; il était compté à 20 minutes par case pour tous. Troupe inconnue, navires ou autre continent : pas de départ affiché. L'ordre des messages aux joueurs n'a pas changé.
- **Journal** : la série est écrite 1,5 s après son dernier changement, ou dès que la page est quittée.
- **Attaques entrantes** : celles qui sont arrivées sont masquées et comptées (un siège reste 12 h après son tic, `EN_SIEGE`) ; au-delà de 2 h (`EN_AGE`), la page demande un nouvel export.
- **Menaces** : terminées d'elles-mêmes 24 h après l'impact, sans rien écrire (`menFinie`) ; rouverte à la main, une menace le reste.
- **Membres ajoutés** : tous les châteaux que le relevé donne à un membre et qui manquent dans sa fiche sont proposés, avec « Tout choisir ». Deux fiches pour un même pseudo : celle qui a le plus de ses châteaux.

Test : `tests/test_perdus.py`, et la fin de `tests/test_entrantes.py` pour l'export qui vieillit.

## Suppressions et saisie (281226 02)

- **Supprimer une opé** : réservé aux deux responsables (`estChef`), dans une fenêtre qui compte ce qui va partir et demande de taper le nom de l'opé. « Annuler » la remet en entier. Les règles Firebase (`firestore.rules`) refusent aussi cette suppression aux autres, comme l'effacement du journal, une fois republiées.
- **Signaler une menace** : tous les nombres entiers sont acceptés. Un nombre refusé dans la composition repliée la déplie.
- **Villes en double** (`villeDe`) : l'import CSV, les membres ajoutés et la saisie à la main cherchent la ville par ses coordonnées, puis par son nom si elle n'en a pas encore. L'aperçu d'import signale les doubles déjà présents, sans y toucher.
- **Écritures en une fois** (`db.lot`) : import de villes, suppression de villes, cible ou vague avec ses envois, menace avec ses renforts, mise à jour des membres, duplication d'une opé et « Annuler » du journal. `m:true` ne change que les champs donnés, comme `update`.
- **Note sur une ville ennemie** : seule la note est écrite, un rapport reçu au même moment n'est plus effacé.

Test : `tests/test_saisie.py`.

## Joueurs et villes ennemies (281226 03)

- **Alliances ennemies** : `enIntel` retire les villes de nos fiches, et la liste retire aussi celles de notre alliance. Un château qu'on nous a pris y compte.
- **Volet d'une case** (`fpCase`) : même réponse que la Carte (`maCaseAt`, `pdDe`). Une ville prise est à son nouveau propriétaire, avec la mention de la fiche en retard. Pas de bouton « Attaquer » sur une ville alliée.
- **Couleurs** : 20 couleurs, dans l'ordre de création des fiches. `--m0` à `--m19` pour les aplats (carte, tuiles, `pMap`), `--p0` à `--p19` pour les noms écrits (`pCol`, contraste d'au moins 4,5). Le rouge reste à l'ennemi et le bleu moyen aux alliés hors fiches. La légende ne cite que les joueurs du continent affiché.
- **Même joueur sous deux noms** : Alliance → Vue d'ensemble propose les noms qui se ressemblent (`psPropose`) ; rien n'est relié sans clic. Les liens sont dans `reglages/pseudos` {liens:{autre nom:nom gardé}}, un lien vide veut dire « deux joueurs différents ». Les fiches et Troupes C33 ne sont pas modifiées.
- **Champs** : tous ont un nom pour les lecteurs d'écran, dans les deux pages.

Test : `tests/test_joueurs.py`.

## Un clic amène au bon endroit (281226 04)

- Les grands rendus sont regroupés sur la prochaine image. Après un tel rendu, passer par `apresRendu` pour défiler ou placer le curseur, jamais juste derrière l'appel.
- `amene(bloc, champ, bouton)` : éditeur d'une case et ajout d'un renfort. `ramene(bloc)` revient à l'endroit du clic à la fermeture. Échap ferme ces deux blocs.
- « Ses envois » attend que la liste des joueurs soit remplie. « Nouvelle opération » (Accueil) ouvre le bloc. Un « problème » cliqué depuis la Chronologie mène à sa case.
- Sous 900 px de large, le plan défile dans son cadre (`minmax(0,1fr)`).

Test : `tests/test_arrivees.py`.

## Guerre plus lisible (281226 05)

Présentation seulement : aucune commande retirée, aucun calcul changé.

- **Attaques** : à partir de 1 100 px, `#planPanel` est une grille. Les deux alertes, puis « Ajouter une cible » et « Ajouter une vague », sont côte à côte ; un bloc ouvert reprend toute la largeur. « Exporter les messages ↓ » descend au bloc 3.
- **Chronologie** : la ligne des heures et le nom du joueur sont collants. Sous 900 px, le graphique défile dans son cadre.
- **Carte** : sans zoom choisi sur l'appareil, le plus grand zoom qui tient dans le cadre.
- **Équilibre** : les joueurs sans troupe importée sont à la fin, sur une ligne chacun.

Test : `tests/test_lisibilite.py`.

## Noms, délai et import (281226 06)

- **Pages** : `PAGE_NOM` donne le nom de chaque page pour le titre, les raccourcis et l'onglet du navigateur ; il doit rester égal au libellé du menu.
- **Troupes** : partout le nom du jeu en anglais, c'est-à-dire la clé de l'unité. `NOMS_FR` ne sert qu'à comprendre les anciens fichiers à l'import. Dans `calculs.html`, `nomU` traduit à l'affichage : les données et les bonus enregistrés gardent leurs clés françaises.
- **Délai** : `ageMax`, en jours, 7 au départ, réglable dans Réglages, sert à toutes les alertes « à mettre à jour » (`tropVieux`).
- **Date d'import** en haut des pages : ouvre « Imports et villes ».

Test : `tests/test_noms.py`.

## Bibliothèques extérieures (281226 03)

- **Firebase 10.12.2**, chargé depuis gstatic. La 13.5.1 a été regardée le 28/12/26 et n'est pas prise : elle pèse 256 Ko au lieu de 173 Ko (compressés) à l'ouverture, aucune faille connue ne touche ce que le navigateur charge en 10.12.2, et `lectures réduites` a été réglé sur le comportement de cette version. À revoir si une faille est annoncée.
- **JSZip 3.10.1** et **Tesseract.js 5.1.1**, chargés à la demande depuis jsDelivr avec leur empreinte (`integrity`) : un fichier modifié est refusé. Changer de version demande de changer l'empreinte. Le moteur et la langue que Tesseract charge ensuite n'en ont pas.

## Planneur d'attaque en plein écran (`src/plein.js`)

Bouton « ⛶ Plein écran » de la vue Tableau : le tableau seul, une ligne par cible, rangées par joueur ennemi. Les vrais envois sont en grand avec leur premier départ (heure du jeu, ★ si c'est le sénateur), les fakes sont comptés ; « Voir les fakes » les détaille. « ☰ Tuiles » ouvre la colonne des châteaux à gauche. Les gestes sont ceux du tableau (clic, glisser, + joueur) : mêmes attributs `data-cell`, `data-drop`, `data-move`, donc mêmes écritures. Échap revient au tableau, qui n'est pas modifié. Test : `tests/test_plein.py`.

## Retirer des châteaux perdus (`src/perdus.js`)

Dans le bandeau rouge de Guerre → Attaques : une croix par château, ou « Tout retirer… » (aussi « à refaire » dans la barre du plein écran), une fenêtre où tout est coché d'avance. Le château part de la fiche ; ses envois partent des opés à venir et ses renforts en cours aussi, en une seule écriture. Les opés passées ne sont pas touchées. La trace est écrite d'abord dans le journal de l'opé affichée, avec tout ce qu'il faut pour remettre l'ensemble (« Annuler », dans le message ou dans le journal). Rien en lecture seule ni hors connexion. Test : `tests/test_croix.py`.

## Français / English (`src/langue.js`, `src/en.js`)

Sous « Planner Crown », dans la barre du haut : **Français · English**. Le choix est gardé dans le navigateur de chacun (`localStorage.langue`) ; la page se recharge et rouvre le même onglet.
- Le code et la base restent en français. En anglais seulement, `src/en.js` (dictionnaire) est chargé et `src/langue.js` traduit les textes au moment où ils arrivent dans la page. Un texte absent du dictionnaire reste en français.
- **Nouveau texte dans le site = une ligne à ajouter dans `src/en.js`** (`{}` à la place des valeurs, `{:|s}` pour les pluriels). `tests/test_langue.py` parcourt les pages en anglais et signale les oublis.
- Jamais traduits : noms de joueurs, notes, champs de saisie, message et sharestrings pour le jeu. Le code qui relit un texte affiché passe par `texteSource(élément)`.
- « Début de serveur » (`calculs.html`) est encore en français.
