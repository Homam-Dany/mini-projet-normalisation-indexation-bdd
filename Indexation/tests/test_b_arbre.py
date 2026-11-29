from random import Random

import pytest

from core.b_arbre import construire, operer
from core.couts import plafond


def verifier(etat, valeurs):
    if not valeurs:
        assert etat["racine"] is None
        assert not etat["noeuds"]
        return []
    feuilles, profondeurs, visites = [], set(), set()
    n = etat["ordre"]

    def parcourir(nom, profondeur):
        assert nom not in visites
        visites.add(nom)
        noeud = etat["noeuds"][nom]
        cles = noeud["cles"]
        assert 1 <= len(cles) <= n
        assert cles == sorted(cles)
        if noeud["feuille"]:
            assert nom == etat["racine"] or len(cles) >= (n + 1) // 2
            profondeurs.add(profondeur)
            feuilles.append(noeud)
            return cles
        assert len(noeud["enfants"]) == len(cles) + 1
        assert nom == etat["racine"] or len(noeud["enfants"]) >= plafond(n + 1, 2)
        enfants = [parcourir(i, profondeur + 1) for i in noeud["enfants"]]
        assert cles == [groupe[0] for groupe in enfants[1:]]
        return [cle for groupe in enfants for cle in groupe]

    assert parcourir(etat["racine"], 0) == sorted(valeurs)
    assert visites == etat["noeuds"].keys()
    assert len(profondeurs) == 1
    assert [f["suivant"] for f in feuilles] == [f["id"] for f in feuilles[1:]] + [None]
    return [f["cles"] for f in feuilles]


def test_exemple_demande():
    valeurs = [24, 123, 3, 12, 32, 1, 2, 5]
    etat, _ = construire(valeurs, 3)
    assert etat["noeuds"][etat["racine"]]["cles"] == [3, 24]
    assert verifier(etat, valeurs) == [[1, 2], [3, 5, 12], [24, 32, 123]]


def test_separation_feuille_et_nouvelle_racine():
    etat, _ = construire([1, 2, 3], 3)
    etat, trace = operer(etat, "inserer", 4)
    assert trace["cas"] == "Nouvelle racine"
    assert any("Copier 3" in etape for etape in trace["etapes"])
    assert trace["lectures"] == 1 and trace["ecritures"] == 3
    assert verifier(etat, [1, 2, 3, 4]) == [[1, 2], [3, 4]]


def test_redistribution_fusion_et_reduction_de_la_racine():
    etat, _ = construire([1, 2, 3, 4, 5], 3)
    etat, trace = operer(etat, "supprimer", 1)
    assert trace["cas"] == "Redistribution"
    assert verifier(etat, [2, 3, 4, 5]) == [[2, 3], [4, 5]]
    etat, trace = operer(etat, "supprimer", 2)
    assert trace["cas"] == "Racine réduite"
    assert any("Fusionner" in etape for etape in trace["etapes"])
    assert verifier(etat, [3, 4, 5]) == [[3, 4, 5]]
    for cle in (3, 4, 5):
        etat, trace = operer(etat, "supprimer", cle)
    assert trace["cas"] == "Arbre devenu vide"
    verifier(etat, [])


def test_intervalle_utilise_les_feuilles_chainees():
    etat, _ = construire([24, 123, 3, 12, 32, 1, 2, 5], 3)
    _, trace = operer(etat, "intervalle", filtre={"bas": 2, "haut": 24, "haut_inclus": True})
    assert trace["valeurs"] == [3, 5, 12, 24]
    assert trace["lectures"] == 4
    assert trace["ecritures"] == 0


@pytest.mark.parametrize("n", range(2, 9))
@pytest.mark.parametrize("masse", [False, True])
def test_invariants_et_suppression_en_cascade(n, masse):
    hasard = Random(n)
    valeurs = list(range(75))
    hasard.shuffle(valeurs)
    etat, trace = construire(valeurs, n, masse=masse)
    if masse:
        assert trace["comparaison"]["masse"] <= trace["comparaison"]["unitaire"]
    verifier(etat, valeurs)
    restantes = set(valeurs)
    hasard.shuffle(valeurs)
    for cle in valeurs:
        etat, _ = operer(etat, "supprimer", cle)
        restantes.remove(cle)
        verifier(etat, restantes)

