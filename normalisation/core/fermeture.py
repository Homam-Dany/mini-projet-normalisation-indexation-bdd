"""Fermeture fonctionnelle et implication des dépendances projetées."""

from itertools import combinations

from .dependances import Dependance


def sous_ensembles(attributs):
    ordre = sorted(attributs)
    for taille in range(len(ordre) + 1):
        for combinaison in combinations(ordre, taille):
            yield frozenset(combinaison)


def fermeture(attributs, dependances, etapes=None):
    resultat = set(attributs)
    while True:
        taille = len(resultat)
        for dependence in dependances:
            ajouts = dependence.droite - resultat
            if ajouts and dependence.gauche <= resultat:
                resultat.update(ajouts)
                if etapes is not None:
                    etapes.append((dependence, frozenset(ajouts)))
        if len(resultat) == taille:
            return frozenset(resultat)


class Implications:
    def __init__(self, attributs, dfs, dmvs=()):
        self.attributs = frozenset(attributs)
        self.dfs = tuple(df for df in dfs if df.droite - df.gauche)
        self.dmvs = tuple(
            dmv for dmv in dmvs
            if dmv.droite - dmv.gauche and dmv.gauche | dmv.droite != self.attributs
        )
        self._bases = {}
        self._projections = {}

    def _base(self, gauche, etapes=None):
        gauche = frozenset(gauche)
        if gauche not in self._bases or etapes is not None:
            fixes = fermeture(gauche, self.dfs)
            reste = self.attributs - fixes
            blocs = (reste,) if reste else ()
            while self.dmvs:
                suivants = []
                nouveaux_fixes = set(fixes)
                # Deux lignes qui ne diffèrent que sur un bloc permettent de le scinder.
                for bloc in blocs:
                    variables = set(bloc)
                    for df in self.dfs:
                        if df.gauche.isdisjoint(bloc):
                            retraits = frozenset(variables & df.droite)
                            variables.difference_update(retraits)
                            if retraits and etapes is not None:
                                etapes.append(("fixer", df, (bloc, retraits)))
                    nouveaux_fixes.update(bloc - variables)
                    fragments = [frozenset(variables)] if variables else []
                    for dmv in self.dmvs:
                        if dmv.gauche.isdisjoint(bloc):
                            nouveaux = [
                                partie for fragment in fragments
                                for partie in (fragment & dmv.droite, fragment - dmv.droite)
                                if partie
                            ]
                            if len(nouveaux) > len(fragments) and etapes is not None:
                                etapes.append(("scinder", dmv, tuple(nouveaux)))
                            fragments = nouveaux
                    suivants.extend(fragments)
                if tuple(suivants) == blocs:
                    break
                fixes, blocs = frozenset(nouveaux_fixes), tuple(suivants)
            self._bases[gauche] = fixes, blocs
        return self._bases[gauche]

    def fermeture(self, gauche, etapes=None):
        return self._base(gauche, etapes)[0]

    def blocs_variables(self, gauche, relation):
        return tuple(bloc & relation for bloc in self._base(gauche)[1] if bloc & relation)

    def blocs_dmv(self, gauche, relation):
        fixes = (self.fermeture(gauche) & relation) - gauche
        return self.blocs_variables(gauche, relation) + tuple(
            frozenset({attribut}) for attribut in sorted(fixes)
        )

    def projeter_df(self, relation):
        relation = frozenset(relation)
        if relation not in self._projections:
            resultats = []
            if self.dfs:
                determinants = {a: [] for a in relation}
                for gauche in sous_ensembles(relation):
                    droite = (self.fermeture(gauche) & relation) - gauche
                    for attribut in sorted(droite):
                        if not any(minimal <= gauche for minimal in determinants[attribut]):
                            determinants[attribut].append(gauche)
                            resultats.append(Dependance(gauche, frozenset({attribut})))
            self._projections[relation] = tuple(resultats)
        return self._projections[relation]
