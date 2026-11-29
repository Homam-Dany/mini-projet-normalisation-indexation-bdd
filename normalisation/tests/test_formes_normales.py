from core.cles import cles_candidates
from core.dependances import Dependance, MVD
from core.fermeture import Implications
from core.formes_normales import verifier_formes, violations_4fn


def attr(chaine):
    return frozenset(chaine)


def formes(attributs, dfs=(), dmvs=()):
    contexte = Implications(attributs, dfs, dmvs)
    return verifier_formes(attributs, contexte, cles_candidates(attributs, contexte), dmvs)


def test_dependance_partielle_sur_une_cle_composee():
    df = Dependance(attr("A"), attr("D"))
    deux, trois, fnbc, quatre = formes(attr("ABCD"), [df, Dependance(attr("AB"), attr("C"))])
    assert deux == [(df, attr("AB"))]
    assert (df, attr("AB")) in trois
    assert df in fnbc
    assert quatre


def test_dependance_transitive():
    df = Dependance(attr("B"), attr("C"))
    deux, trois, fnbc, quatre = formes(
        attr("ABC"), [Dependance(attr("A"), attr("B")), df]
    )
    assert not deux
    assert (df, None) in trois
    assert df in fnbc
    assert quatre


def test_3fn_respectee_mais_pas_fnbc():
    df = Dependance(attr("C"), attr("B"))
    deux, trois, fnbc, quatre = formes(attr("ABC"), [Dependance(attr("AB"), attr("C")), df])
    assert not deux
    assert not trois
    assert fnbc == [df]
    assert quatre


def test_fnbc_avec_dmv_non_triviale_violant_la_4fn():
    dmv = MVD(attr("A"), attr("B"))
    deux, trois, fnbc, quatre = formes(attr("ABC"), dmvs=[dmv])
    assert not (deux or trois or fnbc)
    assert quatre == [dmv]


def test_dmv_triviales_ou_determinants_supercles():
    relation = attr("ABC")
    dmvs = [MVD(attr("A"), attr("BC")), MVD(attr("A"), attr("A")), MVD(attr("A"), attr("B"))]
    assert formes(relation, [Dependance(attr("A"), attr("BC"))], dmvs) == ([], [], [], [])


def test_projection_dune_dmv_a_droite_composee():
    relation = attr("ABCD")
    contexte = Implications(relation, [], [MVD(attr("A"), attr("BC"))])
    violations = list(violations_4fn(attr("ABD"), contexte))
    assert any(dmv.gauche == attr("A") and dmv.droite in [attr("B"), attr("D")] for dmv in violations)
