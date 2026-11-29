from core.conseil import recommander
from core.couts import capacite_arbre, comparer


def calcul(**options):
    parametres = dict(n=10000, donnees=50, entrees=10, ordre=25, bacs=257,
                      requete="egalite", contexte="trie", externe=30)
    lignes = comparer(parametres | options)
    return {ligne["id"]: ligne["cout"] for ligne in lignes}


def test_couts_par_recherche():
    assert calcul() == {"scan": 200, "dense": 11, "creux": 6, "multi": 4, "arbre": 4, "hachage": 1}
    assert calcul(bacs=5)["hachage"] == 40
    assert calcul(entrees=1)["multi"] is None


def test_jointure():
    couts = calcul(requete="jointure")
    assert couts["scan"] == 30 * 200
    assert couts["hachage"] == 30
    assert couts["arbre"] == 30 * 4


def test_pour_un_intervalle_et_un_index_secondaire():
    assert calcul(requete="intervalle") == {
        "scan": 200, "dense": None, "creux": None, "multi": None, "arbre": 4, "hachage": None,
    }
    assert calcul(contexte="secondaire")["creux"] is None
    assert recommander([{"id": "arbre", "cout": 4}], "intervalle", "trie")[0] == "arbre"


def test_projection_fanout_133():
    resultat = capacite_arbre(200, 67, 2_352_637)
    assert resultat["fanout"] == 133
    assert resultat["hauteur"] == 3
    assert resultat["niveaux"] == [1, 133, 17_689]
    assert resultat["capacites"][2]["capacite"] == 2_352_637
    assert resultat["capacites"][3]["capacite"] == 312_900_721
    assert capacite_arbre(200, 67, 1)["hauteur"] == 0

