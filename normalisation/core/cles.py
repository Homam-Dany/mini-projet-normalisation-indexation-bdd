"""Recherche des superclés minimales par inclusion."""

from .fermeture import sous_ensembles


def cles_candidates(relation, implications):
    relation = frozenset(relation)
    obligatoires = frozenset(
        attribut for attribut in relation
        if attribut not in implications.fermeture(relation - {attribut})
    )
    cles = []
    for ajout in sous_ensembles(relation - obligatoires):
        candidate = obligatoires | ajout
        if any(cle <= candidate for cle in cles):
            continue
        if relation <= implications.fermeture(candidate):
            cles.append(candidate)
            if candidate == obligatoires:
                break
    return cles


def cle_primaire(cles, ordre):
    positions = {attribut: i for i, attribut in enumerate(ordre)}
    return min(cles, key=lambda cle: (len(cle), sorted(positions[a] for a in cle)))
