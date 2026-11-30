# Mini-projet de bases de données

Le dossier [normalisation](normalisation/) contient une application Flask pour analyser et décomposer un schéma relationnel.

[Voir comment lancer le projet](normalisation/README.md#lancer-le-projet).

## Lancer le portail

Depuis la racine du dépôt, avec Python 3.10 ou une version plus récente, installez les dépendances puis démarrez le portail et les deux ateliers.

```sh
python -m pip install -r requirements.txt
python lancer.py
```

Le lanceur ouvre le portail dans le navigateur une fois les trois serveurs disponibles.

| Serveur | Adresse locale |
| --- | --- |
| Portail | [http://127.0.0.1:5000/](http://127.0.0.1:5000/) |
| Normalisation | [http://127.0.0.1:5001/](http://127.0.0.1:5001/) |
| Indexation | [http://127.0.0.1:5002/](http://127.0.0.1:5002/) |

Appuyez sur **Ctrl+C** dans le terminal du lanceur pour arrêter les trois serveurs.
Si un port est occupé, arrêtez le serveur qui l’utilise, puis relancez `python lancer.py`.
Un atelier lancé seul avec `python app.py` utilise le port 5000. Arrêtez-le avant de démarrer le portail.

Pour tester le portail, exécutez `python -m pytest tests/test_portail.py` depuis la racine.
Pour tester un atelier, exécutez `python -m pytest` depuis son propre dossier.
