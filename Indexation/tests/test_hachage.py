from core.hachage import construire, operer


def test_exemple_depassement_impose():
    etat, _ = construire("a, b, c, d", 3, 2, "manuel", "a=1, b=2, c=1, d=0, e=1")
    etat, trace = operer(etat, "inserer", "e")
    assert trace["cas"] == "Bloc de dépassement"
    assert [b["cles"] for b in etat["bacs"][1]] == [["a", "c"], ["e"]]
    assert etat["bilan"]["collisions"] == 2
    assert etat["bilan"]["max_depassement"] == 1
    assert operer(etat, "rechercher", "e")[1]["lectures"] == 2
    etat, trace = operer(etat, "supprimer", "e")
    assert trace["cas"] == "Bloc de dépassement libéré"
    assert [b["cles"] for b in etat["bacs"][1]] == [["a", "c"]]
    assert operer(etat, "rechercher", "a")[1]["lectures"] == 1


def test_compacter_et_lire_absent():
    etat, _ = construire([0, 3, 6, 9, 12], 3, 2, "entier")
    etat, trace = operer(etat, "supprimer", 3)
    assert trace["lectures"] == 3
    assert trace["ecritures"] == 2
    assert [bloc["cles"] for bloc in etat["bacs"][0]] == [[0, 6], [9, 12]]
    _, trace = operer(etat, "rechercher", 3)
    assert trace["cas"] == "Clé introuvable"
    assert trace["lectures"] == 2


def test_codes_des_caracteres_et_refus_intervalle():
    etat, _ = construire("abc, é, enfant", 7, 2, "texte")
    assert "é" in etat["bacs"][ord("é") % 7][0]["cles"]
    _, trace = operer(etat, "intervalle")
    assert "B+-arbre" in trace["etapes"][0]
    assert trace["lectures"] == 0

