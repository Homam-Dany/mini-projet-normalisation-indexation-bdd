import pytest

from core.erreurs import ErreurSaisie
from core.index_sequentiel import construire, operer


def bases(etat):
    return [bloc["cles"] for bloc in etat["fichier"]["blocs"]]


def entrees(etat):
    return [entree for page in etat["niveaux"][0] for entree in page["entrees"]]


@pytest.mark.parametrize(
    "valeur, cas, cles, reperes",
    [
        (2, "Clé absente de l’index", [[1], [3]], [1, 3]),
        (1, "Repère remplacé", [[2], [3]], [2, 3]),
        (3, "Repère supprimé", [[1, 2]], [1]),
    ],
)
def test_regles_de_suppression(valeur, cas, cles, reperes):
    etat, _ = construire([1, 2, 3], 2, 2)
    if valeur == 3:
        etat, _ = construire([1, 2, 3, 4, 5], 2, 2)
        etat, _ = operer(etat, "supprimer", 4)
        cles, reperes = [[1, 2], [5]], [1, 5]
    apres, trace = operer(etat, "supprimer", valeur)
    assert trace["cas"] == cas
    assert bases(apres) == cles
    assert [repere for repere, _ in entrees(apres)] == reperes
    assert any(valeur in bloc for bloc in bases(etat))


def test_insertion_place_libre_et_decalage():
    etat, _ = construire([1, 3, 5], 2, 2)
    libre, trace = operer(etat, "inserer", 6)
    assert trace["cas"] == "Place libre"
    assert bases(libre) == [[1, 3], [5, 6]]
    decale, trace = operer(etat, "inserer", 2)
    assert trace["cas"] == "Décalage vers un voisin"
    assert bases(decale) == [[1, 2], [3, 5]]
    assert [cle for cle, _ in entrees(decale)] == [1, 3]


def test_insertion_avec_nouveau_bloc():
    etat, _ = construire([1, 3, 5, 7], 2, 2)
    apres, trace = operer(etat, "inserer", 2)
    assert trace["cas"] == "Nouveau bloc"
    assert bases(apres) == [[1, 2], [3], [5, 7]]
    assert operer(apres, "rechercher", 3)[1]["cas"] == "Clé trouvée"


def test_insertion_avec_depassement_et_recherche():
    etat, _ = construire([1, 3, 5, 7], 2, 2, strategie="depassement")
    apres, trace = operer(etat, "inserer", 2)
    principal = apres["fichier"]["blocs"][0]
    assert trace["cas"] == "Bloc de dépassement"
    assert principal["depassements"][0]["cles"] == [3]
    _, trace = operer(apres, "rechercher", 3)
    assert trace["chemin"] == ["I1.1", "D1", principal["depassements"][0]["id"]]
    assert (trace["lectures"], trace["ecritures"]) == (3, 0)


def test_secondaire_dense_conserve_l_ordre_et_ignore_les_absences():
    with pytest.raises(ErreurSaisie, match="dense"):
        construire(["u", "a", "t"], 2, 2, organisation="secondaire")
    etat, _ = construire(["u", "a", "t"], 2, 2, mode="dense", organisation="secondaire")
    assert bases(etat) == [["u", "a"], ["t"]]
    assert entrees(etat) == [["a", "D1"], ["t", "D2"], ["u", "D1"]]
    _, trace = operer(etat, "rechercher", "w")
    assert all(adresse.startswith("I") for adresse in trace["chemin"])
    etat, _ = operer(etat, "inserer", "b")
    etat, _ = operer(etat, "supprimer", "a")
    assert entrees(etat) == [["b", "D2"], ["t", "D2"], ["u", "D1"]]


def test_multiniveau_descend_un_bloc_par_niveau():
    etat, _ = construire(list(range(1, 33)), 2, 2, mode="multi")
    assert [len(niveau) for niveau in etat["niveaux"]] == [8, 4, 2, 1]
    _, trace = operer(etat, "rechercher", 25)
    assert trace["lectures"] == 5
    assert trace["chemin"] == ["I4.1", "I3.2", "I2.4", "I1.7", "D13"]
    with pytest.raises(ErreurSaisie, match="au moins 2"):
        construire([1, 2], 1, 1, mode="multi")

