from app import app
from core.cles import cles_candidates
from core.couverture import couverture_minimale
from core.decomposition import decomposer, synthetiser_3fn
from core.dependances import Dependance, MVD
from core.fermeture import Implications
from core.formes_normales import violations_4fn, violations_fnbc
from core.verification import dfs_non_preservees, dmvs_non_preservees, jointure_sans_perte


def attr(chaine):
    return frozenset(chaine)


def test_synthese_3fn_ajoute_une_relation_contenant_une_cle():
    relation = attr("ABCD")
    dfs = [Dependance(attr("A"), attr("B")), Dependance(attr("B"), attr("C"))]
    contexte = Implications(relation, dfs)
    cle, = cles_candidates(relation, contexte)
    fragments, etapes = synthetiser_3fn(relation, couverture_minimale(dfs), cle)
    assert set(fragments) == {attr("AB"), attr("BC"), attr("AD")}
    assert any(operation == "cle" for operation, _, _ in etapes)
    assert jointure_sans_perte(relation, fragments, contexte)[0]
    assert not dfs_non_preservees(dfs, fragments, contexte)


def test_fnbc_perd_une_df_mais_pas_la_jointure():
    relation = attr("ABC")
    dfs = [Dependance(attr("AB"), attr("C")), Dependance(attr("C"), attr("B"))]
    contexte = Implications(relation, dfs)
    fragments, _ = decomposer(relation, contexte, "FNBC")
    assert set(fragments) == {attr("AC"), attr("BC")}
    assert all(not list(violations_fnbc(fragment, contexte)) for fragment in fragments)
    assert jointure_sans_perte(relation, fragments, contexte)[0]
    assert dfs_non_preservees(dfs, fragments, contexte) == [dfs[0]]


def test_fnbc_tient_compte_des_df_projetees():
    relation = attr("ABCD")
    dfs = [Dependance(attr("A"), attr("B")), Dependance(attr("B"), attr("C"))]
    contexte = Implications(relation, dfs)
    assert Dependance(attr("A"), attr("C")) in contexte.projeter_df(attr("ACD"))
    fragments, etapes = decomposer(relation, contexte, "FNBC")
    assert len(etapes) > 1
    assert all(not list(violations_fnbc(fragment, contexte)) for fragment in fragments)
    assert jointure_sans_perte(relation, fragments, contexte)[0]


def test_chase_detecte_une_decomposition_avec_perte():
    relation = attr("ABC")
    contexte = Implications(relation, [Dependance(attr("A"), attr("B"))])
    assert not jointure_sans_perte(relation, [attr("AB"), attr("BC")], contexte)[0]


def test_decomposition_4fn_et_chase_ajoutent_une_ligne():
    relation = attr("ABC")
    dmvs = [MVD(attr("A"), attr("B"))]
    contexte = Implications(relation, [], dmvs)
    fragments, _ = decomposer(relation, contexte, "4FN")
    assert set(fragments) == {attr("AB"), attr("AC")}
    assert all(not list(violations_4fn(fragment, contexte)) for fragment in fragments)
    sans_perte, fusions, ajouts = jointure_sans_perte(relation, fragments, contexte)
    assert sans_perte and not fusions and ajouts
    assert not dmvs_non_preservees(dmvs, fragments, contexte)


def test_une_dmv_peut_etre_perdue_avec_jointure_sans_perte():
    relation = attr("ABC")
    dmvs = [MVD(attr("A"), attr("B")), MVD(attr("B"), attr("A"))]
    contexte = Implications(relation, [], dmvs)
    fragments = [attr("AB"), attr("AC")]
    assert jointure_sans_perte(relation, fragments, contexte)[0]
    assert dmvs_non_preservees(dmvs, fragments, contexte) == [dmvs[1]]


def test_api_analyse_et_fermeture():
    client = app.test_client()
    assert client.get("/").status_code == 200
    saisie = {"attributs": "A, B, C", "df": "AB -> C\nC -> B", "dmv": ""}
    reponse = client.post("/api/analyser", json=saisie)
    assert reponse.status_code == 200
    resultat = reponse.get_json()
    assert resultat["cles"]["candidates"] == [["A", "B"], ["A", "C"]]
    assert resultat["formes"][2]["respectee"]
    assert not resultat["formes"][3]["respectee"]
    assert all(plan["jointure"]["sans_perte"] for plan in resultat["decompositions"])
    assert client.post("/api/fermeture", json={**saisie, "ensemble": "AC"}).get_json()["supercle"]
    assert client.post("/api/fermeture", json={**saisie, "ensemble": "X"}).status_code == 400


def test_api_signale_les_erreurs_par_champ():
    client = app.test_client()
    reponse = client.post("/api/analyser", json={"attributs": "A, B", "df": "A -> Z", "dmv": "A -> B"})
    assert reponse.status_code == 400
    assert set(reponse.get_json()["erreurs"]) == {"df", "dmv"}
    assert client.post("/api/analyser", json={"attributs": " "}).status_code == 400


def test_api_decomposition_4fn_avec_deux_relations():
    client = app.test_client()
    analyse = client.post("/api/analyser", json={"attributs": "A B C", "dmv": "A ->> B"}).get_json()
    plan = analyse["decompositions"][-1]
    assert plan["nom"] == "4FN"
    assert len(plan["relations"]) == 2
    assert plan["jointure"]["sans_perte"]
    assert plan["dmv_perdues"] == []
