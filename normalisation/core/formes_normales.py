"""Critères des formes normales sur les dépendances impliquées."""

from itertools import combinations

from .dependances import Dependance, MVD
from .fermeture import sous_ensembles


def violations_fnbc(relation, implications):
    if implications.dfs:
        for gauche in sous_ensembles(relation):
            fermeture = implications.fermeture(gauche) & relation
            if fermeture != relation:
                for attribut in sorted(fermeture - gauche):
                    yield Dependance(gauche, frozenset({attribut}))


def violations_4fn(relation, implications, toutes=True):
    if not (implications.dfs or implications.dmvs):
        return
    for gauche in sous_ensembles(relation):
        if relation <= implications.fermeture(gauche):
            continue
        blocs = implications.blocs_dmv(gauche, relation)
        if len(blocs) < 2:
            continue
        if not toutes:
            yield MVD(gauche, blocs[0])
            return
        # Une seule orientation par paire de DMV complémentaires.
        for taille in range(len(blocs) - 1):
            for choix in combinations(blocs[1:], taille):
                yield MVD(gauche, blocs[0].union(*choix))


def verifier_formes(relation, implications, cles, dmvs_saisies=()):
    premiers = frozenset().union(*cles)
    fnbc = list(violations_fnbc(relation, implications))
    deuxieme = []
    troisieme = []
    for df in fnbc:
        if df.droite <= premiers:
            continue
        cle = next((cle for cle in cles if df.gauche < cle), None)
        troisieme.append((df, cle))
        if cle is not None:
            deuxieme.append((df, cle))
    quatrieme = list(violations_4fn(relation, implications))
    if dmvs_saisies:
        saisies = []
        for dmv in dmvs_saisies:
            droite = dmv.droite - dmv.gauche
            reste = relation - (dmv.gauche | droite)
            if droite and reste and not relation <= implications.fermeture(dmv.gauche):
                if MVD(dmv.gauche, droite) not in saisies and MVD(dmv.gauche, reste) not in saisies:
                    saisies.append(MVD(dmv.gauche, droite))
        complements = {MVD(d.gauche, relation - (d.gauche | d.droite)) for d in saisies}
        quatrieme = list(dict.fromkeys(saisies + [d for d in quatrieme if d not in complements]))
    return deuxieme, troisieme, fnbc, quatrieme
