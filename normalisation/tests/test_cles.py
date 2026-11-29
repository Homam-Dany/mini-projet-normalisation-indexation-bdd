from core.cles import cle_primaire, cles_candidates
from core.couverture import couverture_minimale
from core.dependances import Dependance, MVD, lire_dependances, lire_ensemble, lire_schema
from core.fermeture import Implications, fermeture, sous_ensembles


def attr(chaine):
    return frozenset(chaine)


def test_fermeture_en_chaine_et_trace():
    dfs = [Dependance(attr("B"), attr("C")), Dependance(attr("A"), attr("B"))]
    etapes = []
    assert fermeture(attr("A"), dfs, etapes) == attr("ABC")
    assert [ajout for _, ajout in etapes] == [attr("B"), attr("C")]


def test_couverture_atomique_equivalente_et_irreductible():
    relation = attr("ABCD")
    dfs = [
        Dependance(attr("A"), attr("BC")), Dependance(attr("B"), attr("C")),
        Dependance(attr("AC"), attr("D")), Dependance(attr("A"), attr("A")),
    ]
    couverture = couverture_minimale(dfs)
    assert set(couverture) == {
        Dependance(attr("A"), attr("B")), Dependance(attr("B"), attr("C")),
        Dependance(attr("A"), attr("D")),
    }
    for gauche in sous_ensembles(relation):
        assert fermeture(gauche, couverture) == fermeture(gauche, dfs)


def test_toutes_les_cles_candidates_composites():
    dfs = [Dependance(attr("AB"), attr("C")), Dependance(attr("C"), attr("B"))]
    relation = attr("ABCD")
    cles = cles_candidates(relation, Implications(relation, dfs))
    assert set(cles) == {attr("ABD"), attr("ACD")}
    assert cle_primaire(cles, "ACBD") == attr("ACD")


def test_cles_candidates_de_tailles_differentes():
    relation = attr("ABC")
    dfs = [Dependance(attr("A"), attr("BC")), Dependance(attr("BC"), attr("A"))]
    cles = cles_candidates(relation, Implications(relation, dfs))
    assert set(cles) == {attr("A"), attr("BC")}
    assert cle_primaire(cles, "BCA") == attr("A")


def test_cles_sans_df_et_avec_determinant_vide():
    relation = attr("AB")
    assert cles_candidates(relation, Implications(relation, [])) == [relation]
    implications = Implications(relation, [Dependance(attr(""), relation)])
    assert cles_candidates(relation, implications) == [attr("")]


def test_coalescence_df_et_dmv():
    relation = attr("ABCD")
    dfs = [Dependance(attr("B"), attr("C"))]
    dmvs = [MVD(attr("A"), attr("B"))]
    implications = Implications(relation, dfs, dmvs)
    etapes = []
    assert implications.fermeture(attr("A"), etapes) == attr("AC")
    assert [operation for operation, _, _ in etapes] == ["scinder", "fixer"]
    assert cles_candidates(relation, implications) == [attr("ABD")]


def test_analyse_syntaxique_unicode_et_compacte():
    attributs = lire_schema("A, B, prénom, Ville2")
    assert lire_ensemble("AB, prénom", attributs) == {"A", "B", "prénom"}
    dfs, erreurs = lire_dependances("AB → prénom\n{} -> Ville2", attributs)
    assert not erreurs
    assert dfs == [
        Dependance(attr("AB"), frozenset({"prénom"})),
        Dependance(attr(""), frozenset({"Ville2"})),
    ]


def test_analyse_indique_les_lignes_invalides():
    df, erreurs = lire_dependances("A -> B\nA ->> B\nA -> Z\nA ->\nB -> ∅", "AB")
    assert df == [Dependance(attr("A"), attr("B"))]
    assert len(erreurs) == 4
    assert "Ligne 2" in erreurs[0]
    assert "inconnu" in erreurs[1]
    assert "Ligne 5" in erreurs[-1]
