# Mini-projet de normalisation

Cette application web Flask analyse le schéma d’une base de données à partir de ses attributs et de ses dépendances. Elle trouve les clés candidates, vérifie les formes normales et propose des décompositions en indiquant si la jointure est sans perte et si les dépendances sont préservées.

## Lancer le projet

Installez Python 3.10 ou une version plus récente. Depuis la racine du dépôt, exécutez les commandes suivantes.

```bash
cd normalisation
python -m pip install -r requirements.txt
python app.py
```

Ouvrez [http://127.0.0.1:5000](http://127.0.0.1:5000) dans votre navigateur.

## Essayer l’application

Cliquez sur **Charger un exemple**, puis sur **Analyser le schéma**. Le menu vous permet de parcourir la fermeture, la couverture minimale, les clés, les formes normales et les décompositions.

Pour saisir votre schéma, séparez les attributs par des virgules. Écrivez une dépendance par ligne, par exemple `AB -> C` pour une dépendance fonctionnelle ou `A ->> B` pour une dépendance multivaluée.

## Lancer les tests

Dans le dossier `normalisation`, exécutez `python -m pytest`.
