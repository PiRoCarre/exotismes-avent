# Le Noël des équipes — Exotismes

Application fonctionnelle : connexion, administration, calendrier et premier jeu « Puzzle de Noël ». Le calendrier approuvé, ses deux thèmes, son paysage animé et ses easter eggs sont conservés. Les données fictives de la maquette sont remplacées par SQLite. Les cadeaux 2 à 16 restent des emplacements à préparer ; aucun autre jeu n’est présenté comme jouable.

## Démarrage avec Docker

Prérequis : Docker Engine et Docker Compose v2.

```bash
cp .env.example .env
docker compose up -d --build
```

Ouvrir **http://localhost:8098**.

Premier accès : identifiant **Dodo**, mot de passe initial **Dodo**. Le changement est obligatoire avant tout accès au calendrier ou à l’administration. Choisir au moins 12 caractères. Aucune donnée de test et aucun mot de passe personnel ne sont livrés dans l’archive : la base est créée au premier démarrage.

Le port est lié à `127.0.0.1` par défaut. Pour un accès par le réseau interne, choisir l’adresse d’écoute dans `.env`, ou placer le service derrière votre reverse proxy. Avec HTTPS, renseigner l’origine exacte dans `PUBLIC_ORIGIN` et mettre `COOKIE_SECURE=true` : les cookies ne seront alors transmis qu’en HTTPS. Le proxy doit transmettre les requêtes vers le port choisi et conserver le cookie. Aucun CDN ou appel à une IA n’est nécessaire au fonctionnement du jeu.

La saison par défaut est **2026**, configurable avec `SEASON_YEAR`. Les cadeaux s’ouvrent du **1 au 16 décembre à 00 h, heure de Paris**, puis restent disponibles. L’année suivante utilise une nouvelle série de participations et de scores, tout en conservant les comptes et les équipes. Le classement affiche la saison configurée. Les scores des saisons précédentes restent dans la base.

```bash
docker compose logs -f avent
docker compose ps
docker compose down
```

Le volume nommé `avent-data` est conservé lors d’un arrêt normal. Ne pas utiliser `down -v` pour une simple mise à jour : cette option détruirait les données.

Pour une mise à jour du code : remplacer les sources puis relancer `docker compose up -d --build` en conservant `.env` et le volume.

## Accueil interactif

Après le premier changement de mot de passe, une visite en quatre étapes explique le calendrier, propose un petit paquet de démonstration à ouvrir, présente les règles du puzzle et annonce que **l’équipe première au classement à la fin des 16 jours remporte un cadeau**. La fin de visite est mémorisée dans le compte SQLite, sur tous les navigateurs. Les comptes existants voient cette visite au premier accès après la mise à jour. Le profil permet de la revoir.

## Connexion et mots de passe

- Les nouveaux utilisateurs sont créés par Dodo, avec identifiant = mot de passe temporaire, conformément au parcours demandé.
- Le mot de passe initial doit être remplacé avant d’accéder au jeu. Les mots de passe personnels doivent contenir 12 à 128 caractères et être différents de l’identifiant et du mot de passe précédent.
- Tous les mots de passe sont dérivés avec **scrypt**, sel aléatoire individuel, paramètres N=32768, r=8, p=1. Aucun mot de passe personnel n’est conservé en clair ou sous forme réversible.
- Dodo **ne peut pas lire un mot de passe personnel**. L’atelier permet de le réinitialiser : un mot de passe temporaire aléatoire est affiché une fois, les sessions existantes sont invalidées et un changement est exigé à la prochaine connexion.
- Le profil permet de modifier son propre mot de passe et de se déconnecter.
- Sessions de 12 heures, jetons aléatoires dont seuls les hash sont stockés en base, cookie HttpOnly/SameSite, protection CSRF et vérification d’origine, limitation des tentatives de connexion, requêtes SQL paramétrées et contrôle serveur des rôles.

Si Dodo oublie son accès, depuis le serveur :

```bash
docker compose exec avent python -m flask --app server:create_app reset-dodo
```

Cette commande affiche un nouveau mot de passe temporaire et révoque les sessions admin. Elle nécessite l’accès à l’hôte Docker. Aucun envoi d’e-mail automatique.

## Administration et équipes

L’onglet **Atelier Dodo** permet de créer et renommer les équipes, supprimer une équipe vide, créer des joueurs, modifier leur nom et leur équipe, désactiver/réactiver leurs accès, supprimer un joueur désactivé et réinitialiser leurs mots de passe. Un utilisateur désactivé est déconnecté. Dodo ne peut être ni désactivé ni supprimé.

Pour supprimer un joueur : **Désactiver**, puis **Supprimer définitivement**, puis recopier exactement son identifiant. Le serveur exige aussi cet ordre. La suppression efface le compte, les sessions, les cadeaux ouverts, toutes ses parties et tous ses scores, sur toutes les saisons, ainsi que ses traces personnelles dans le journal applicatif. Les classements se recalculent à partir des joueurs restants. La base active est purgée ; les sauvegardes historiques restent indépendantes et ne doivent pas être confondues avec une corbeille dans l’interface.

L’équipe d’un joueur est figée pour la saison dès le lancement de sa première participation officielle, afin de ne pas déplacer des scores entre équipes en cours de compétition. Une équipe contenant des utilisateurs ne peut pas être supprimée. La désactivation exclut le joueur des effectifs et du classement actifs ; réserver cette opération aux vrais départs/retraits de participants, puisqu’elle peut changer la moyenne.

Dodo possède deux modes :

- **Admin**, par défaut : accès anticipé aux 16 paquets, administration et parties de référence du puzzle. Le meilleur total complet de Dodo devient le score à battre.
- **Joueur** : les dates réelles du serveur s’appliquent, comme pour les autres participants. Les parties Dodo dans cette vue restent hors compétition et ne remplacent pas les références de l’atelier.

Le changement de vue ne modifie pas le rôle du compte et ne confère aucun droit à un joueur ordinaire. Les API d’administration sont interdites en mode joueur. L’accès au jeu reste contrôlé côté serveur même avec une URL directe. Dodo est toujours exclu des scores et de l’effectif des équipes.

### Remettre uniquement les points et parties de Dodo à zéro

Dans **Atelier Dodo → Mes points et participations → Réinitialiser mes points et participations**, recopier **Dodo** puis confirmer. Cette action efface uniquement les parties de votre compte admin pour la saison configurée, avec leurs points, pénalités, pièces placées et références. Les données des autres joueurs, les scores des équipes, les saisons précédentes, le compte admin et les cadeaux ouverts sont conservés. Les références Dodo sont recalculées immédiatement et de nouvelles parties peuvent être lancées. Le serveur cible le compte connecté : il n’accepte aucun identifiant de joueur à réinitialiser depuis le client.

### Calcul des équipes

**Score d’équipe = somme des scores officiels validés de tous les membres actifs / nombre de membres actifs non administrateurs.**

Les défis non joués valent zéro. Cette moyenne corrige la différence entre une équipe de 2 et une équipe de 10 joueurs, sans favoriser la seule somme brute. Exemple : 2 joueurs totalisent 2 400 points → 1 200 points d’équipe ; 10 joueurs totalisent 12 000 points → 1 200 points d’équipe. Un joueur gagnant 300 points dans une équipe de 10 fait progresser la moyenne de 30 points.

Ce choix équilibre les effectifs, pas la variance statistique des petites équipes ni le poids de futurs jeux aux barèmes très différents. Le calcul pourra être normalisé par jeu lorsque la liste des prochains défis sera définie. Les rangs affichent les moyennes à une décimale ; le serveur conserve le calcul à deux décimales.

## Puzzle de Noël — cadeau 1

**Deux puzzles seulement : 9 puis 16 pièces. Aucun entraînement.** Les deux images originales sont conservées dans les ressources du projet et préchargées avant le lancement. Les pièces ont de vrais contours avec tenons et creux : chaque bord intérieur est complémentaire de celui de la pièce voisine. Le découpage SVG clippe l’image entière, y compris les parties qui dépassent de la cellule. Les contours s’assemblent sans déformation ni rotation imposée.

| Puzzle | Grille | Points au départ | Perte dès la 1re seconde | Plancher lié au temps |
| --- | --- | ---: | ---: | ---: |
| Sapin des surprises | 3 × 3 | 300 | −5 points / seconde entière | 100 |
| Village illuminé | 4 × 4 | 500 | −5 points / seconde entière | 100 |

Le total maximum est **800 points**, avec 25 pièces. Le nouveau barème n’a aucune période de grâce.

```text
score = max(0, max(100, maximum − floor(secondesÉcoulées) × 5) − 50 × nombreDeDéparts)
```

Exemples : premier puzzle terminé en 1 seconde → 295 points ; en 20 secondes → 200 points ; en 20 secondes après un départ → 150 points. Un puzzle très long conserve 100 points avant les pénalités de départ. Celles-ci peuvent ramener le score à zéro, jamais en dessous. Les deux puzzles terminés sans départ rapportent entre 200 et 800 points. Aucune limite de temps éliminatoire.

Les images sont chargées et décodées avant le jeu. Chaque puzzle commence avec son bouton. Les transitions ne sont pas chronométrées. Le second puzzle ne peut démarrer qu’après le premier. Les bonnes pièces se verrouillent, s’animent, émettent un petit son et sont sauvegardées immédiatement. Les mouvements utilisent Pointer Events avec capture du pointeur, défilement près des bords et alternative par sélection puis clic/pression sur la case. Le son est désactivable ; les préférences de réduction des animations sont respectées.

### Participation et reprise

La première participation est officielle, sans essai. Elle est unique par joueur, cadeau et saison. Une partie commencée se reprend, sans recommencer et sans remélanger les pièces. Après les deux puzzles officiels, les parties libres sont illimitées, sans changement des points officiels. Les anciens endpoints d’entraînement ne permettent plus de créer de partie.

Le score d’un puzzle n’est attribué que lorsqu’il est entièrement assemblé. Il est alors définitif et ajouté au score officiel. Le compteur de défis terminés progresse après le second puzzle. À la fin : récapitulatif des temps, des départs et des points, confettis, puis une petite scène animée où Dodo arrive en luge et perd son bonnet.

### Quitter ajoute une pénalité

- Dans l’application, une fenêtre propose de rester ou de **quitter avec 50 points de pénalité**. Annuler ne coûte rien. Elle protège le retour au calendrier, la navigation, les liens de profil qui font quitter le jeu et la déconnexion.
- Les pièces correctes restent enregistrées. Le chronomètre ne s’arrête pas pendant l’absence. La pénalité concerne uniquement le puzzle commencé, jamais le précédent ni une transition vers le suivant.
- Une actualisation ou une fermeture utilise l’avertissement natif du navigateur, dont le texte est imposé par celui-ci. Le coût est aussi affiché en permanence dans le jeu et annoncé avant le lancement.
- Le départ est transmis au serveur au changement de page avec `sendBeacon` et repli `fetch` en mode keepalive. Un jeton de visite rend les signaux répétés et les signaux en retard inoffensifs : un départ n’est compté qu’une fois.
- Un repère de départ est conservé dans le stockage de session pour rattraper un signal perdu lors d’une actualisation. Un signal de présence est également envoyé toutes les 15 secondes. À la reprise, une absence de signal d’au moins 60 secondes compte comme un départ supplémentaire si celui-ci n’a pas déjà été enregistré. Cette règle d’interruption est annoncée au joueur.
- Aucun navigateur ne garantit la livraison d’un événement lors d’un arrêt brutal du processus ou du téléphone. La sauvegarde de chaque placement et les mécanismes de reprise limitent ces effets ; ils ne prétendent pas détecter parfaitement toutes les fermetures très brèves sans signal. Un long passage en arrière-plan peut être considéré comme une interruption. Le temps écoulé continue dans tous les cas.

Dodo utilise le même barème pour ses références. Ses points restent exclus du classement et des effectifs. Les parties libres affichent aussi les pénalités pour garder les mêmes règles, sans toucher au score officiel.

### Validation serveur

Le client transmet des placements et des jetons de visite, **pas un score ni un temps final faisant autorité**. Le serveur vérifie le propriétaire de la partie, les dates, le rôle, l’ordre des puzzles et les emplacements. Les scores et pénalités sont calculés dans des transactions SQLite. Une contrainte unique empêche plusieurs participations officielles. Une pièce déjà validée et un signal de départ répété ne rapportent ou ne retirent jamais deux fois les mêmes points. Le bouton « Synchroniser » retrouve les derniers placements validés après une erreur réseau.

Cette protection empêche un faux score envoyé directement et les remises à zéro du chronomètre. Elle ne détecte pas un robot qui résout les images, ni l’aide d’un tiers : le navigateur reçoit nécessairement les images pour afficher les morceaux.

### Mise à jour depuis la version à trois puzzles

Conserver le volume SQLite existant et reconstruire l’image Docker. La migration vers le schéma 2 est automatique et transactionnelle. Une **sauvegarde préalable** nommée `before-v2-…sqlite3` est créée dans `/app/data/backups/` avant la conversion d’une base existante.

Les comptes, mots de passe, équipes et pièces déjà placées dans les deux premiers puzzles sont conservés. Le troisième puzzle est retiré des parties du cadeau 1. Les scores des deux premiers puzzles déjà terminés sont recalculés avec le nouveau barème, à partir de leurs temps enregistrés ; les classements et références de Dodo suivent ce recalcul. Une partie dont les deux premiers puzzles étaient terminés devient complète. Les anciens entraînements sont archivés et ne peuvent plus être poursuivis. La migration ne s’exécute qu’une fois. Les sauvegardes permettent de retrouver l’état historique avant ce changement de règles.

## Architecture et développement

**Python 3.12 + Flask + Gunicorn**, **SQLite**, **HTML/CSS/JavaScript natifs**, sans compilation front. Cette base est légère pour un événement interne et laisse la possibilité d’ajouter des jeux Canvas/WebGL côté navigateur tout en gardant les mêmes comptes et règles de sauvegarde. Un worker et huit threads Gunicorn limitent la complexité autour de SQLite. Les écritures sont transactionnelles. Prévoir un stockage local persistant, pas un partage réseau NFS pour SQLite.

- `server.py` : fabrique Flask, schéma SQLite, authentification, calendrier, administrations et puzzle.
- `templates/login.html`, `static/login.js` : connexion et changement obligatoire.
- `templates/index.html`, `static/calendar.css`, `static/scene.js` : calendrier et décor approuvés.
- `static/app.js` : données réelles, cadeaux, profils, administration et classements.
- `static/puzzle.js` : puzzle, interactions, chronomètres affichés, son et célébrations.
- `static/app.css` : nouveaux écrans responsive.
- `backup.py` : sauvegarde SQLite cohérente pendant le fonctionnement.
- `tests/test_app.py` : tests isolés sans données de production.

En local, sans Docker :

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python server.py
```

Ouvrir http://localhost:3000. Le serveur de développement sert aux essais locaux ; Docker utilise Gunicorn.

Tests :

```bash
python -m unittest discover -s tests -v
```

## Sauvegarde

```bash
docker compose exec -T avent python backup.py
```

Le chemin du fichier produit est affiché, par exemple `/app/data/backups/avent-AAAAMMJJ-HHMMSS-ffffff.sqlite3`. La sauvegarde utilise l’API SQLite `backup`, inclut les écritures du journal WAL et vérifie son intégrité. Copier ensuite ce fichier hors du volume avec `docker compose cp` en reprenant le nom exact retourné. Conserver les sauvegardes dans un emplacement à accès limité : elles contiennent comptes et scores.

Pour restaurer, arrêter le service, préserver une copie de l’état actuel, puis remplacer la base par une sauvegarde cohérente ; ne pas réutiliser les anciens fichiers `-wal` et `-shm` avec une base restaurée. Redémarrer ensuite. Le schéma se prépare automatiquement au lancement ; cette livraison utilise la version de schéma 2 et migre automatiquement la version 1.

## Validation de cette livraison

- 24 tests serveur : authentification, droits et CSRF, dates, participation unique sans entraînement, nouveau barème dès la première seconde, reprise, pénalités idempotentes, signaux en retard, repli après interruption, suppression après désactivation, données supprimées en cascade, visite persistante et migration/sauvegarde.
- Parcours ordinateur : visite interactive et paquet de démonstration, annonce du cadeau de l’équipe gagnante, glisser-déposer des pièces à emboîter, annulation d’un départ, départ confirmé, reprise avec la même pièce verrouillée et une seule pénalité, deux puzzles terminés et animation finale.
- Vérification de la fenêtre de suppression et des restrictions serveur. Contrôles de syntaxe JavaScript et Python.

Le moteur Docker n’est pas disponible dans l’environnement de construction : le build de l’image n’a pas été exécuté ici. L’interface tactile utilise Pointer Events et un agencement responsive, mais n’a pas été testée sur smartphone physique. Vérifier ces deux points dans votre environnement avant l’ouverture aux équipes.

Références techniques pour le comportement des navigateurs : [sendBeacon](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/sendBeacon), [beforeunload](https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeunload_event). Le navigateur impose le texte de sa confirmation de fermeture et certains événements ne sont pas fiables sur mobile ; le serveur et les sauvegardes ne reposent pas uniquement sur ceux-ci.
