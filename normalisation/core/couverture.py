"""Réduction d’un ensemble de dépendances fonctionnelles."""

from .dependances import Dependance
from .fermeture import fermeture


def atomiser(dependances):
    return list(dict.fromkeys(
        Dependance(df.gauche, frozenset({attribut}))
        for df in dependances
        for attribut in sorted(df.droite - df.gauche)
    ))


def couverture_minimale(dependances, etapes=None):
    dependances = list(dependances)
    couverture = atomiser(dependances)
    if etapes is not None:
        etapes.append(("atomiser", tuple(couverture), None))

    for index, df in enumerate(couverture):
        for attribut in sorted(df.gauche):
            gauche = df.gauche - {attribut}
            if df.droite <= fermeture(gauche, couverture):
                reduite = Dependance(gauche, df.droite)
                if etapes is not None:
                    etapes.append(("reduire", df, reduite))
                couverture[index] = df = reduite

    index = 0
    while index < len(couverture):
        df = couverture[index]
        autres = couverture[:index] + couverture[index + 1:]
        if df.droite <= fermeture(df.gauche, autres):
            if etapes is not None:
                etapes.append(("supprimer", df, None))
            couverture = autres
        else:
            index += 1
    return couverture
