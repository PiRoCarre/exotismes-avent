# Images du puzzle

Deux images originales utilisées, produites en amont avec l’outil intégré de génération d’images, dans des appels distincts. Les fichiers livrés sont des conversions WebP des images finales, sans modification de leur composition. Aucun compte IA ni clé API n’est nécessaire sur le serveur du calendrier.

| Fichier | Sujet | Utilisation |
| --- | --- | --- |
| `static/assets/puzzles/puzzle-1.webp` | Sapin et cadeaux, salon chaleureux | Puzzle 3 × 3 |
| `static/assets/puzzles/puzzle-2.webp` | Village de Noël enneigé | Puzzle 4 × 4 |

## Prompt commun

> Use case: illustration-story. Asset type: image de puzzle pour un jeu web de Noël. Créer UNE illustration carrée 1024x1024, bord à bord, sans cadre, sans grille, sans texte, sans lettres et sans filigrane. Sujet : [SUJET CI-DESSOUS]. Même direction artistique pour les trois images : illustration numérique peinte raffinée, détails nets, chaleureuse et moderne, Noël français élégant, rouge profond #a42432, vert sapin #274b3f, crème et doré, belles textures, lumières ambrées, ombres douces, couleurs assez contrastées. Aucun aplat uniforme large : chaque zone doit avoir des repères pour assembler des pièces. Image finale originale et soignée, pas une maquette d’interface.

## Sujets

1. Un sapin de Noël décoré, étoile dorée, boules rouges et guirlandes, cadeaux rouges verts et crème, petit salon chaleureux simple avec fenêtre enneigée, composition simple adaptée à un puzzle facile 3x3.
2. Un village de Noël enneigé, plusieurs chalets illuminés à colombages, place centrale avec sapin décoré, pont et ruisseau, lanternes, petits personnages en manteaux, ciel au crépuscule, éléments distincts répartis sur tout le carré, puzzle intermédiaire 4x4.
La troisième image précédemment créée pour l’atelier du Père Noël a été retirée du jeu et des ressources de cette livraison, conformément au passage à deux puzzles.

Les images finales sont carrées, 1254 × 1254 pixels. Elles sont découpées uniquement à l’affichage ; les originaux restent entiers pour les miniatures. Le décor du calendrier et ses sprites viennent de la maquette approuvée. Les anciens bitmaps embarqués en base64 ont été extraits à l’identique dans `static/assets/decor-*.png` pour les mettre en cache séparément. Les SVG existants, paysages et easter eggs sont conservés.
