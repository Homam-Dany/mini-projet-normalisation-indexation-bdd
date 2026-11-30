# Atelier de bases de données

Un atelier interactif pour apprendre à **normaliser un schéma relationnel** et à **indexer un fichier de données**. Les deux simulateurs partent d’exemples prêts à l’emploi et expliquent les résultats étape par étape.

## Lancer le portail

Installez Python 3.10 ou une version plus récente. Depuis la racine du dépôt, exécutez les commandes suivantes.

```sh
python -m pip install -r requirements.txt
python lancer.py
```

Une fois les trois serveurs prêts, le lanceur ouvre l’accueil dans votre navigateur. Vous pouvez aussi y accéder directement. [Ouvrir le portail](http://127.0.0.1:5000/)

## Essayer les ateliers

- **Normalisation.** Cliquez sur **Charger un exemple**, puis sur **Analyser le schéma**. Examinez les clés candidates et les formes normales, puis vérifiez si les décompositions permettent de retrouver les données par jointure et de préserver les dépendances.
- **Indexation.** Ouvrez **B+-arbre**, construisez l’arbre avec les clés préremplies, puis recherchez la clé `24` pour suivre le parcours jusqu’à sa feuille. Explorez ensuite l’index séquentiel et le hachage, puis comparez les coûts en accès aux blocs.

Vous pouvez saisir vos propres données dans les deux ateliers. Le lien **Ouvrir dans un onglet** permet d’utiliser un atelier seul dans le navigateur.

## Serveurs locaux

Le lanceur démarre chaque serveur dans un processus distinct, depuis son propre dossier.

| Serveur | Dossier | Adresse locale |
| --- | --- | --- |
| Portail | [`portail/`](portail/) | [127.0.0.1:5000](http://127.0.0.1:5000/) |
| Normalisation | [`normalisation/`](normalisation/README.md) | [127.0.0.1:5001](http://127.0.0.1:5001/) |
| Indexation | [`Indexation/`](Indexation/README.md) | [127.0.0.1:5002](http://127.0.0.1:5002/) |

Appuyez sur **Ctrl+C** dans le terminal du lanceur pour arrêter les trois serveurs. Si un port est occupé, arrêtez l’application qui l’utilise, puis relancez `python lancer.py`. Les ateliers démarrés séparément avec `python app.py` utilisent le port 5000.

## Lancer les tests

Exécutez chaque suite depuis le dossier indiqué.

| Suite | Dossier de travail | Commande |
| --- | --- | --- |
| Portail | Racine du dépôt | `python -m pytest tests/test_portail.py` |
| Normalisation | `normalisation/` | `python -m pytest` |
| Indexation | `Indexation/` | `python -m pytest` |
