# Atelier d’indexation

Simulateur pédagogique en français pour construire un index, chercher une clé,
insérer ou supprimer un enregistrement et suivre les accès aux blocs.

## Installation et lancement

Python 3 et pip sont nécessaires. Depuis le dossier du projet, exécutez
les commandes suivantes.

```powershell
python -m pip install -r requirements.txt
python app.py
```

Ouvrez ensuite [l’atelier](http://127.0.0.1:5000/). Le serveur Flask traite
chaque demande séparément. L’onglet conserve les paramètres, la structure et
l’historique de chaque simulateur dans son stockage de session. La fermeture de
l’onglet termine cette session.

```powershell
python -m pytest
```

## Exemples

- **Index séquentiel.** Construisez l’index creux prérempli, puis recherchez
  28. Le repère 18 conduit à son bloc de données. Essayez ensuite de supprimer
  18 pour observer le remplacement du repère par 21.
- **B+-arbre.** Construisez l’arbre prérempli d’ordre 3. La racine contient
  [3, 24] et ses feuilles contiennent [1, 2], [3, 5, 12] et [24, 32, 123].
  Cherchez ensuite dans l’intervalle ]3, 24] pour retrouver 5, 12 et 24.
- **Hachage.** Chargez l’exemple des bacs imposés et construisez la table.
  Insérez e, cherchez e, puis supprimez e. Le bac 1 gagne puis perd un bloc
  de dépassement.
- **Coûts et conseil.** Comparez les paramètres préremplis par égalité, puis
  sélectionnez Jointure pour multiplier le coût d’une recherche sur T2 par le
  nombre de recherches effectuées par T1.

## Organisation du projet

| Emplacement | Rôle |
| --- | --- |
| app.py | Crée l’application Flask et enregistre les Blueprints. |
| core/fichier_sequentiel.py | Gère les blocs de données et leurs chaînes de dépassement. |
| core/index_sequentiel.py | Construit et parcourt les index denses, creux et multiniveaux. |
| core/b_arbre.py | Gère les nœuds, le chaînage des feuilles, les opérations et le chargement en masse. |
| core/hachage.py | Calcule la destination des clés, gère les collisions et compacte les bacs. |
| core/couts.py | Compte les accès simulés, compare les méthodes et projette la capacité du B+-arbre. |
| core/conseil.py | Applique les règles de choix d’index au contexte de la requête. |
| core/erreurs.py | Valide les clés, les entiers et les choix de paramètres. |
| routes/ | Un Blueprint par simulateur et un pour l’accueil et l’aide. Le module commun vérifie les demandes JSON. |
| templates/ | Gabarits des six pages et macros Jinja sous composants/. |
| static/css/ | Jetons et typographie dans base.css, grille et navigation dans mise-en-page.css, composants dans composants.css, dessins dans structures.css. |
| static/js/ | Un module par simulateur ou comparateur. commun.js regroupe la validation, le stockage, les appels API et le rendu commun. |
| tests/ | Tests du fichier séquentiel, du B+-arbre, du hachage et des modèles de coût. |

## Conventions

### Fichier séquentiel

Pour un index secondaire, l’ordre saisi représente le tri sur un autre
attribut. Sur un fichier primaire, les clés sont triées par valeur, ou selon
l’ordre Unicode pour les chaînes. Les clés sont du même type et uniques.
Un niveau d’index creux retient la première clé de chacun des blocs du niveau
inférieur. Avec une seule entrée par bloc, la construction multiniveau est
possible tant que le premier niveau tient dans un bloc.

L’insertion essaie de décaler une clé vers le voisin de droite, puis vers le
voisin de gauche. Si aucun décalage n’est possible, l’option sélectionnée
détermine la création d’un bloc principal ou le prolongement de la chaîne de
dépassement. Dans ce dernier cas, les clés de la chaîne suivent l’ordre de
tri et le repère est celui du bloc principal. La suppression retire les blocs
vides et garde le premier repère de chaque chaîne.

### B+-arbre

- Chaque nœud est un bloc et toutes les feuilles sont à la même profondeur.
  Les feuilles stockent les clés et se suivent dans l’ordre.
- Un nœud interne de m clés a m + 1 pointeurs. Un séparateur est égal à la
  plus petite clé du sous-arbre situé à sa droite. L’égalité descend à droite.
- Pour un maximum de n clés par nœud, une feuille non racine contient au moins
  ⌊(n + 1)/2⌋ clés. Un nœud interne non racine possède au moins ⌈(n + 1)/2⌉
  pointeurs. Une racine interne peut avoir une seule clé.
- Une feuille déborde à n + 1 clés. La première feuille garde ⌈(n + 1)/2⌉ clés.
  Le minimum de la nouvelle feuille est copié dans le parent. Dans un nœud
  interne qui déborde, la clé d’indice ⌊(n + 1)/2⌋, compté à partir de zéro,
  monte dans le parent et est retirée des deux nœuds issus de la division.
- À la suppression, les voisins admissibles partagent le même parent. On
  examine d’abord le voisin de gauche, puis celui de droite. Quand une paire
  peut redistribuer, la moitié arrondie vers le haut va à gauche.
- Le chargement en masse prépare des feuilles pleines de gauche à droite et
  équilibre les deux dernières si nécessaire. Il ajoute ensuite les feuilles
  par la branche de droite. La comparaison compte les séparations des feuilles
  et des nœuds internes lors des insertions unitaires, et les séparations
  internes lors du chargement en masse. Les feuilles y sont créées directement.
- La projection de cours utilise f = ⌊(ordre − 1) × remplissage / 100⌋ comme
  fanout moyen, y compris pour la capacité estimée d’une feuille. La hauteur
  estimée pour N ≥ 1 est ⌈log_f(N)⌉. Le nombre de blocs est calculé par arrondis
  supérieurs successifs, depuis les feuilles. Avec un seul enregistrement,
  cette profondeur vaut zéro et la racine occupe un bloc. Avec ordre 200 et
  remplissage 67 %, f vaut 133. Les capacités à profondeurs 3 et 4 sont
  respectivement 2 352 637 et 312 900 721.

### Accès disque simulés et comparaison

Une opération lit chaque bloc consulté au plus une fois et écrit chaque bloc
créé ou modifié encore présent à la fin de l’opération. Une modification de
pointeur compte comme une écriture. La gestion des espaces libérés est hors
modèle. Pour le séquentiel, les adresses d’index suivent le rang physique de
leurs pages. Une page existante dont le contenu change est lue puis écrite.
La construction séquentielle, le chargement en masse et la construction de la
table de hachage préparent le contenu en mémoire et écrivent les blocs finaux.
La construction du B+-arbre par insertions additionne les accès de chaque
insertion. Les lectures et écritures peuvent alors reprendre la même adresse
entre deux insertions.

Le comparateur calcule les coûts en blocs lus. Le parcours complet lit tous
les blocs de données. Pour p pages d’index, une dichotomie lit au plus
⌊log₂(p)⌋ + 1 pages lorsque p est positif, puis un bloc de données en cas de
succès. Le multiniveau lit une page par niveau, puis le bloc de données. Pour
le B+-arbre, la hauteur du comparateur compte les nœuds de la racine à la
feuille, en supposant des nœuds pleins, puis ajoute un bloc de données. Le
simulateur du B+-arbre compte uniquement les nœuds consultés.

En hachage, le modèle répartit les clés uniformément, puis estime le nombre
de blocs du bac consulté, avec un minimum d’un bloc. Dans le simulateur, une
collision est chaque clé en plus de la première dans un bac. La distribution
est dite homogène lorsque deux bacs diffèrent d’au plus une clé.

Pour un intervalle, le coût indiqué pour le B+-arbre est celui du démarrage.
La taille de l’intervalle détermine les lectures restantes. Pour une jointure,
|T1| désigne le nombre de recherches et |T2| le nombre de blocs du fichier
examiné par une recherche exhaustive. Le coût sans index est |T1| × |T2|.
Avec un index, il est |T1| × le coût d’une recherche sur T2.

Les entiers saisis doivent être représentables exactement dans le navigateur,
entre −9 007 199 254 740 991 et 9 007 199 254 740 991. Les listes de clés acceptent
les virgules et les retours à la ligne. Le simulateur de hachage affiche
jusqu’à 2 000 bacs par table.

