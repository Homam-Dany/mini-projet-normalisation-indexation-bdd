from copy import deepcopy

from .couts import Trace, plafond
from .erreurs import ErreurSaisie, cle_operation, doublon, entier, liste_cles, type_des_cles


def _nouveau(etat, trace, feuille, cles, enfants=None, suivant=None):
    identifiant = f"N{etat['prochain']}"
    etat["prochain"] += 1
    noeud = {"id": identifiant, "feuille": feuille, "cles": cles}
    if feuille:
        noeud["suivant"] = suivant
    else:
        noeud["enfants"] = enfants
    etat["noeuds"][identifiant] = noeud
    trace.ecrire(identifiant)
    return noeud


def _lire(etat, identifiant, trace):
    trace.lire(identifiant)
    return etat["noeuds"][identifiant]


def _position(cles, valeur, feuille):
    comparaisons = []
    for rang, cle in enumerate(cles):
        operateur = "<" if valeur < cle else "=" if valeur == cle else ">"
        comparaisons.append(f"{valeur} {operateur} {cle}")
        if operateur == "<":
            return rang, comparaisons
        if operateur == "=":
            return rang if feuille else rang + 1, comparaisons
    return len(cles), comparaisons


def _descendre(etat, valeur, trace):
    identifiant, chemin = etat["racine"], []
    visites = set()
    while identifiant:
        if identifiant in visites:
            raise ValueError("Cycle dans les pointeurs de l’arbre.")
        visites.add(identifiant)
        noeud = _lire(etat, identifiant, trace)
        rang, comparaisons = _position(noeud["cles"], valeur, noeud["feuille"])
        details = ", ".join(comparaisons)
        if noeud["feuille"]:
            trace.note(f"Comparer les clés dans la feuille {identifiant} ({details}).")
            return noeud, chemin, rang
        enfant = noeud["enfants"][rang]
        trace.note(f"Dans {identifiant}, comparer les clés ({details}), puis suivre le pointeur vers {enfant}.")
        chemin.append((noeud, rang))
        identifiant = enfant
    return None, chemin, 0


def _propager(etat, gauche, droite, repere, chemin, trace):
    separations = 0
    while chemin:
        parent, rang = chemin.pop()
        parent["cles"].insert(rang, repere)
        parent["enfants"].insert(rang + 1, droite["id"])
        trace.ecrire(parent["id"])
        if len(parent["cles"]) <= etat["ordre"]:
            trace.note(f"Ajouter le séparateur {repere} à {parent['id']}.")
            return separations
        milieu = len(parent["cles"]) // 2
        repere = parent["cles"][milieu]
        droite = _nouveau(etat, trace, False, parent["cles"][milieu + 1:], parent["enfants"][milieu + 1:])
        parent["cles"] = parent["cles"][:milieu]
        parent["enfants"] = parent["enfants"][:milieu + 1]
        gauche = parent
        separations += 1
        trace.issue("Séparation d’un nœud interne", True)
        trace.note(f"Séparer {gauche['id']} et {droite['id']}. La clé interne {repere} monte dans le parent.")
    racine = _nouveau(etat, trace, False, [repere], [gauche["id"], droite["id"]])
    etat["racine"] = racine["id"]
    trace.issue("Nouvelle racine", True)
    trace.note(f"Créer la racine {racine['id']} avec le séparateur {repere}.")
    return separations


def _inserer(etat, valeur, trace):
    feuille, chemin, rang = _descendre(etat, valeur, trace)
    if feuille is None:
        etat["racine"] = _nouveau(etat, trace, True, [valeur])["id"]
        trace.issue("Première feuille")
        trace.note(f"Créer une feuille racine contenant {valeur}.")
        return 0
    cles = feuille["cles"]
    if rang < len(cles) and cles[rang] == valeur:
        doublon(valeur)
    cles.insert(rang, valeur)
    trace.ecrire(feuille["id"])
    if len(cles) <= etat["ordre"]:
        trace.issue("Place libre")
        trace.note(f"Insérer {valeur} dans la feuille {feuille['id']}.")
        return 0
    milieu = plafond(len(cles), 2)
    droite = _nouveau(etat, trace, True, cles[milieu:], suivant=feuille["suivant"])
    feuille["cles"] = cles[:milieu]
    feuille["suivant"] = droite["id"]
    repere = droite["cles"][0]
    trace.issue("Séparation de feuille", True)
    trace.note(f"Séparer {feuille['id']} et {droite['id']}. Copier {repere} dans le parent et le garder dans la feuille.")
    return 1 + _propager(etat, feuille, droite, repere, chemin, trace)


def _etat_vide(ordre, cles):
    return {"ordre": ordre, "type_cle": type_des_cles(cles), "racine": None, "noeuds": {}, "prochain": 1}


def _insertion_unitaire(etat, cles):
    total = Trace(cas="Insertions une à une")
    for valeur in cles:
        trace = Trace()
        etat["separations"] += _inserer(etat, valeur, trace)
        total.lectures.extend(trace.lectures)
        total.ecritures.extend(trace.ecritures)
        total.note(f"{valeur} — {trace.cas}. {' '.join(trace.etapes)}")
    total.reorganise = etat["separations"] > 0
    return total


def _charger(etat, cles, trace):
    ordre = etat["ordre"]
    cles = sorted(cles)
    trace.note("Trier les valeurs, puis remplir et chaîner les feuilles de gauche à droite.")
    groupes = [cles[i:i + ordre] for i in range(0, len(cles), ordre)]
    minimum = (ordre + 1) // 2
    if len(groupes) > 1 and len(groupes[-1]) < minimum:
        manque = minimum - len(groupes[-1])
        groupes[-1][:0] = groupes[-2][-manque:]
        del groupes[-2][-manque:]
        trace.note("Répartir les dernières clés entre les deux dernières feuilles pour respecter leur minimum.")
    gauche = _nouveau(etat, trace, True, groupes[0])
    etat["racine"] = gauche["id"]
    for groupe in groupes[1:]:
        droite = _nouveau(etat, trace, True, groupe)
        gauche["suivant"] = droite["id"]
        chemin = []
        courant = etat["noeuds"][etat["racine"]]
        while not courant["feuille"]:
            rang = len(courant["enfants"]) - 1
            chemin.append((courant, rang))
            courant = etat["noeuds"][courant["enfants"][rang]]
        trace.note(f"Rattacher la feuille {droite['id']} à l’extrémité droite.")
        etat["separations"] += _propager(etat, gauche, droite, groupe[0], chemin, trace)
        gauche = droite


def construire(valeurs, ordre, masse=False):
    cles = liste_cles(valeurs)
    ordre = entier(ordre, "Le maximum de clés par nœud", 2, 8)
    etat = _etat_vide(ordre, cles)
    etat["separations"] = 0
    if not masse:
        return etat, _insertion_unitaire(etat, cles).resultat()
    reference = _etat_vide(ordre, cles)
    reference["separations"] = 0
    _insertion_unitaire(reference, cles)
    trace = Trace()
    _charger(etat, cles, trace)
    trace.issue("Chargement en masse", etat["separations"] > 0)
    trace.note("Le remplissage direct des feuilles évite les séparations de feuilles lors du chargement en masse.")
    resultat = trace.resultat()
    resultat["comparaison"] = {"masse": etat["separations"], "unitaire": reference["separations"]}
    return etat, resultat


def _actualiser_minimum(chemin, valeur, trace):
    for parent, rang in reversed(chemin):
        if rang:
            if parent["cles"][rang - 1] != valeur:
                parent["cles"][rang - 1] = valeur
                trace.ecrire(parent["id"])
                trace.note(f"Mettre à jour le séparateur de {parent['id']} avec {valeur}.")
            return


def _redistribuer(gauche, droite, parent, pivot, trace):
    if gauche["feuille"]:
        cles = gauche["cles"] + droite["cles"]
        milieu = plafond(len(cles), 2)
        gauche["cles"], droite["cles"] = cles[:milieu], cles[milieu:]
        parent["cles"][pivot] = droite["cles"][0]
    else:
        enfants = gauche["enfants"] + droite["enfants"]
        cles = gauche["cles"] + [parent["cles"][pivot]] + droite["cles"]
        milieu = plafond(len(enfants), 2)
        gauche["enfants"], droite["enfants"] = enfants[:milieu], enfants[milieu:]
        gauche["cles"], droite["cles"] = cles[:milieu - 1], cles[milieu:]
        parent["cles"][pivot] = cles[milieu - 1]
    for noeud in (gauche, droite, parent):
        trace.ecrire(noeud["id"])
    trace.issue("Redistribution", True)
    trace.note(f"Répartir équitablement le contenu de {gauche['id']} et {droite['id']}, puis ajuster le séparateur.")


def _fusionner(etat, gauche, droite, parent, pivot, trace):
    separateur = parent["cles"].pop(pivot)
    parent["enfants"].pop(pivot + 1)
    if gauche["feuille"]:
        gauche["suivant"] = droite["suivant"]
    else:
        gauche["cles"].append(separateur)
        gauche["enfants"].extend(droite["enfants"])
    gauche["cles"].extend(droite["cles"])
    del etat["noeuds"][droite["id"]]
    if droite["id"] in trace.ecritures:
        trace.ecritures.remove(droite["id"])
    trace.ecrire(gauche["id"])
    trace.ecrire(parent["id"])
    trace.issue("Fusion", True)
    trace.note(f"Fusionner {gauche['id']} et {droite['id']}, libérer {droite['id']} et retirer son pointeur.")


def _reparer(etat, noeud, chemin, trace):
    ordre = etat["ordre"]
    while chemin:
        feuille = noeud["feuille"]
        champ = "cles" if feuille else "enfants"
        minimum = (ordre + 1) // 2 if feuille else plafond(ordre + 1, 2)
        if len(noeud[champ]) >= minimum:
            return
        parent, rang = chemin.pop()
        voisins = []
        for i in (rang - 1, rang + 1):
            if not 0 <= i < len(parent["enfants"]):
                continue
            voisin = _lire(etat, parent["enfants"][i], trace)
            trace.note(f"Examiner le voisin {voisin['id']} pour réparer le sous-effectif de {noeud['id']}.")
            pivot = min(i, rang)
            paire = (voisin, noeud) if i < rang else (noeud, voisin)
            voisins.append((paire, pivot))
            if len(voisin[champ]) > minimum:
                _redistribuer(*paire, parent, pivot, trace)
                if feuille and paire[0] is noeud:
                    _actualiser_minimum([*chemin, (parent, pivot)], noeud["cles"][0], trace)
                return
        (gauche, droite), pivot = voisins[0]
        _fusionner(etat, gauche, droite, parent, pivot, trace)
        if feuille and gauche is noeud:
            _actualiser_minimum([*chemin, (parent, pivot)], gauche["cles"][0], trace)
        noeud = parent
    if not noeud["feuille"] and len(noeud["enfants"]) == 1:
        etat["racine"] = noeud["enfants"][0]
        del etat["noeuds"][noeud["id"]]
        trace.ecritures.remove(noeud["id"])
        trace.issue("Racine réduite", True)
        trace.note(f"Libérer la racine {noeud['id']}. {etat['racine']} devient la racine.")


def _supprimer(etat, feuille, chemin, valeur, trace):
    feuille["cles"].remove(valeur)
    trace.note(f"Retirer {valeur} de la feuille {feuille['id']}.")
    if not chemin and not feuille["cles"]:
        del etat["noeuds"][feuille["id"]]
        etat["racine"] = None
        trace.issue("Arbre devenu vide", True)
        trace.note(f"Libérer la feuille racine {feuille['id']}.")
        return
    trace.ecrire(feuille["id"])
    trace.issue("Suppression simple")
    if feuille["cles"]:
        _actualiser_minimum(chemin, feuille["cles"][0], trace)
    _reparer(etat, feuille, chemin, trace)


def _intervalle(etat, filtre, trace):
    bas = cle_operation(filtre.get("bas"), etat["type_cle"])
    haut = cle_operation(filtre.get("haut"), etat["type_cle"])
    bas_inclus = filtre.get("bas_inclus") is True
    haut_inclus = filtre.get("haut_inclus") is True
    if type(bas) is not type(haut) or bas > haut:
        raise ErreurSaisie("Saisissez deux bornes du même type et une borne basse inférieure ou égale à la borne haute.")
    feuille, _, debut = _descendre(etat, bas, trace)
    resultat = []
    while feuille:
        for valeur in feuille["cles"][debut:]:
            if valeur > haut or (valeur == haut and not haut_inclus):
                return resultat
            if valeur > bas or (valeur == bas and bas_inclus):
                resultat.append(valeur)
        if feuille["cles"][-1] == haut or not feuille["suivant"]:
            break
        suivante = feuille["suivant"]
        if suivante in trace.lectures:
            raise ValueError("Cycle dans le chaînage des feuilles.")
        trace.note(f"Suivre le chaînage de {feuille['id']} vers {suivante}.")
        feuille = _lire(etat, suivante, trace)
        debut = 0
    return resultat


def operer(etat, action, valeur=None, filtre=None):
    etat = deepcopy(etat)
    trace = Trace()
    if action == "intervalle":
        valeurs = _intervalle(etat, filtre or {}, trace)
        trace.issue("Intervalle parcouru")
        trace.note(f"Trouver {len(valeurs)} clé(s) dans cet intervalle.")
        return etat, {**trace.resultat(), "valeurs": valeurs}
    valeur = cle_operation(valeur, etat["type_cle"])
    if action == "inserer":
        etat["separations"] += _inserer(etat, valeur, trace)
        etat["type_cle"] = etat["type_cle"] or type_des_cles([valeur])
    elif action in ("rechercher", "supprimer"):
        feuille, chemin, rang = _descendre(etat, valeur, trace)
        trouve = feuille is not None and rang < len(feuille["cles"]) and valeur == feuille["cles"][rang]
        if action == "supprimer" and trouve:
            _supprimer(etat, feuille, chemin, valeur, trace)
        elif trouve:
            trace.issue("Clé trouvée")
            trace.note(f"La clé {valeur} se trouve dans {feuille['id']}.")
        else:
            trace.issue("Clé introuvable")
            trace.note(f"La clé {valeur} est absente de l’arbre.")
    else:
        raise ErreurSaisie("Choisissez une opération sur le B+-arbre.")
    return etat, trace.resultat()

