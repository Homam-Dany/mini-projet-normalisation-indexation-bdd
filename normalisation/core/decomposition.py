"""Synthèse 3FN et décompositions binaires FNBC et 4FN."""

from .formes_normales import violations_4fn, violations_fnbc
from .dependances import Dependance


def synthetiser_3fn(relation, couverture, cle):
    groupes = {}
    for df in couverture:
        groupes.setdefault(df.gauche, set()).update(df.droite)
    candidates = list(dict.fromkeys(gauche | droite for gauche, droite in groupes.items()))
    relations = [r for r in candidates if not any(r < autre for autre in candidates)]
    etapes = [("grouper", gauche, frozenset(droite)) for gauche, droite in groupes.items()]
    etapes.extend(("incluse", r, next(autre for autre in relations if r < autre))
                  for r in candidates if r not in relations)
    if not any(cle <= r for r in relations):
        relations.append(cle)
        etapes.append(("cle", cle, None))
    return relations or [relation], etapes


def decomposer(relation, implications, forme):
    relations = []
    etapes = []
    a_traiter = [relation]
    while a_traiter:
        courante = a_traiter.pop()
        if forme == "4FN":
            violation = next(violations_4fn(courante, implications, toutes=False), None)
        else:
            violation = next(violations_fnbc(courante, implications), None)
            if violation is not None:
                droite = (implications.fermeture(violation.gauche) & courante) - violation.gauche
                violation = Dependance(violation.gauche, droite)
        if violation is None:
            if courante not in relations:
                relations.append(courante)
            continue
        gauche = violation.gauche | violation.droite
        droite = courante - violation.droite
        etapes.append((courante, violation, gauche, droite))
        a_traiter.extend((droite, gauche))
    return relations, etapes
