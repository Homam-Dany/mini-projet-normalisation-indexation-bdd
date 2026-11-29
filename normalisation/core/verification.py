"""Chase et contrôle de la préservation des dépendances."""

from itertools import combinations

from .couverture import atomiser


def _action(tableaux, implications):
    for relation, lignes in tableaux.items():
        ordre = sorted(relation)
        for premiere, seconde in combinations(sorted(lignes), 2):
            accords = frozenset(a for a, x, y in zip(ordre, premiere, seconde) if x == y)
            fixes = (implications.fermeture(accords) & relation) - accords
            if fixes:
                indice = ordre.index(min(fixes))
                petite, grande = sorted((premiere[indice], seconde[indice]))
                return ("fusion", ordre[indice], petite, grande)
            blocs = implications.blocs_variables(accords, relation)
            if len(blocs) > 1:
                for bloc in blocs:
                    for source, autre in ((premiere, seconde), (seconde, premiere)):
                        ligne = tuple(x if a in bloc else y
                                      for a, x, y in zip(ordre, source, autre))
                        if ligne not in lignes:
                            return ("ajout", relation, ligne, None)
    return None


def _chase(tableaux, implications, objectif):
    remplacements = {}
    fusions = ajouts = 0
    while not objectif(tableaux, remplacements):
        action = _action(tableaux, implications)
        if action is None:
            return False, fusions, ajouts
        operation, portee, valeur, remplacee = action
        if operation == "ajout":
            tableaux[portee].add(valeur)
            ajouts += 1
        else:
            remplacements[portee, remplacee] = valeur
            for relation, lignes in tableaux.items():
                if portee in relation:
                    indice = sorted(relation).index(portee)
                    tableaux[relation] = {
                        ligne[:indice] + (valeur,) + ligne[indice + 1:]
                        if ligne[indice] == remplacee else ligne
                        for ligne in lignes
                    }
            fusions += 1
    return True, fusions, ajouts


def jointure_sans_perte(relation, decomposition, implications):
    ordre = sorted(relation)
    lignes = {
        tuple(0 if attribut in fragment else i for attribut in ordre)
        for i, fragment in enumerate(decomposition, 1)
    }
    distinguee = (0,) * len(ordre)
    return _chase(
        {relation: lignes}, implications,
        lambda tableaux, _: distinguee in tableaux[relation],
    )


def dfs_non_preservees(dependances, decomposition, implications):
    manque = []
    for df in atomiser(dependances):
        connus = set(df.gauche)
        while not df.droite <= connus:
            taille = len(connus)
            for relation in decomposition:
                connus.update(implications.fermeture(connus & relation) & relation)
            if len(connus) == taille:
                manque.append(df)
                break
    return manque


def _symbole_final(attribut, valeur, remplacements):
    while (attribut, valeur) in remplacements:
        valeur = remplacements[attribut, valeur]
    return valeur


def dmvs_non_preservees(dependances, decomposition, implications):
    """Vérifie les DMV sur la jointure de tables respectant les contraintes locales."""
    manque = []
    for dmv in dependances:
        tableaux = {
            relation: {(0,) * len(relation), tuple(int(a not in dmv.gauche) for a in sorted(relation))}
            for relation in decomposition
        }
        cote = dmv.gauche | dmv.droite

        def objectif(tables, remplacements):
            return all(
                tuple(_symbole_final(a, int(a not in cote), remplacements)
                      for a in sorted(relation)) in lignes
                for relation, lignes in tables.items()
            )

        preservee, _, _ = _chase(tableaux, implications, objectif)
        if not preservee:
            manque.append(dmv)
    return manque
