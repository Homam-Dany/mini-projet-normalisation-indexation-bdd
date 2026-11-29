from copy import deepcopy
from math import isqrt

from .couts import Trace
from .erreurs import ErreurSaisie, choix, cle_operation, doublon, entier, liste_cles, type_des_cles
from .fichier_sequentiel import paquets


def _manuel(texte, bacs, type_cle):
    if not isinstance(texte, str) or not texte.strip():
        raise ErreurSaisie("Saisissez les bacs imposés sous la forme a=1, b=2.")
    affectations = {}
    for ligne in texte.strip().replace("\r\n", "\n").replace("\n", ",").split(","):
        cle_brute, separateur, valeur = ligne.rpartition("=")
        if not separateur:
            raise ErreurSaisie("Écrivez une affectation par clé sous la forme a=1.")
        valeur_cle = cle_operation(cle_brute, type_cle)
        if str(valeur_cle) in affectations:
            raise ErreurSaisie(f"La clé {valeur_cle} a plusieurs bacs imposés. Gardez une seule affectation.")
        affectations[str(valeur_cle)] = entier(valeur, f"Le bac de {valeur_cle}", 0, bacs - 1)
    return affectations


def _bac(etat, valeur, trace):
    bacs, mode = etat["bacs"], etat["mode"]
    if mode == "entier":
        calcul = f"{valeur} modulo {len(bacs)}"
        indice = valeur % len(bacs)
    elif mode == "texte":
        somme = sum(map(ord, valeur))
        calcul = f"{somme}, la somme des codes des caractères, modulo {len(bacs)}"
        indice = somme % len(bacs)
    else:
        indice = etat["affectations"].get(str(valeur))
        if indice is None:
            raise ErreurSaisie(f"Aucun bac n’est imposé pour {valeur}. Ajoutez {valeur}=numéro dans les options, puis reconstruisez la table.")
        calcul = "la valeur imposée"
    trace.note(f"Calculer h({valeur}) : {calcul} donne le bac {indice}.")
    return bacs[indice]


def _lire(trace, bloc):
    trace.lire(bloc["id"], f"Lire {bloc['id']} et examiner ses clés.")


def _chercher(chaine, valeur, trace):
    for i, bloc in enumerate(chaine):
        _lire(trace, bloc)
        if valeur in bloc["cles"]:
            return i
    return None


def _inserer(etat, chaine, valeur, trace):
    if chaine[0]["cles"]:
        trace.note(f"Collision : d’autres clés se trouvent déjà dans le bac de {valeur}.")
    for bloc in chaine:
        if bloc["id"] not in trace.lectures:
            _lire(trace, bloc)
        if len(bloc["cles"]) < etat["capacite"]:
            bloc["cles"].append(valeur)
            trace.ecrire(bloc["id"])
            trace.issue("Place libre")
            trace.note(f"Placer {valeur} dans {bloc['id']}, le premier bloc avec de la place.")
            return
    suivant = f"{chaine[0]['id']}.{len(chaine)}"
    trace.ecrire(chaine[-1]["id"])
    chaine.append({"id": suivant, "cles": [valeur]})
    trace.ecrire(suivant)
    trace.issue("Bloc de dépassement", True)
    trace.note(f"Les blocs du bac sont pleins. Créer {suivant} et y placer {valeur}.")


def _supprimer(etat, chaine, i, valeur, trace):
    suite = chaine[i:]
    cles = []
    for bloc in suite:
        if bloc["id"] not in trace.lectures:
            _lire(trace, bloc)
        cles.extend(bloc["cles"])
    cles.remove(valeur)
    groupes = paquets(cles, etat["capacite"])
    if i == 0 and not groupes:
        groupes = [[]]
    trace.issue("Suppression simple")
    trace.note(f"Retirer {valeur} de {suite[0]['id']}.")
    for j, (bloc, groupe) in enumerate(zip(suite, groupes)):
        if bloc["cles"] != groupe or j == len(groupes) - 1 < len(suite) - 1:
            bloc["cles"] = groupe
            trace.ecrire(bloc["id"])
    if len(groupes) < len(suite):
        derniers = suite[len(groupes):]
        del chaine[i + len(groupes):]
        if not groupes:
            trace.ecrire(chaine[-1]["id"])
        trace.issue("Bloc de dépassement libéré", True)
        trace.note("Compacter le bac et libérer " + ", ".join(bloc["id"] for bloc in derniers) + ".")
    elif len(suite) > 1:
        trace.issue("Chaîne compactée", True)
        trace.note("Rapatrier les clés dans les blocs précédents.")


def _premier(n):
    return n >= 2 and all(n % i for i in range(2, isqrt(n) + 1))


def _bilan(etat):
    tailles = [sum(len(bloc["cles"]) for bloc in chaine) for chaine in etat["bacs"]]
    alertes = []
    if not _premier(len(tailles)):
        alertes.append("Choisissez de préférence un nombre premier de bacs.")
    if len(tailles) <= sum(tailles):
        alertes.append("Prévoyez plus de bacs que d’enregistrements pour limiter les collisions.")
    return {
        "tailles": tailles,
        "collisions": sum(max(0, taille - 1) for taille in tailles),
        "max_depassement": max(len(chaine) - 1 for chaine in etat["bacs"]),
        "homogene": max(tailles) - min(tailles) <= 1,
        "alertes": alertes,
    }


def construire(valeurs, bacs, capacite, mode, affectations=""):
    cles = liste_cles(valeurs)
    bacs = entier(bacs, "Le nombre de bacs", 1, 2000)
    capacite = entier(capacite, "Les enregistrements par bloc")
    mode = choix(mode, ("entier", "texte", "manuel"), "Choisissez une fonction de hachage.")
    type_cle = type_des_cles(cles)
    if mode != "manuel" and mode != type_cle:
        raise ErreurSaisie("Choisissez la fonction « Entiers » pour des nombres ou « Chaînes » pour du texte.")
    etat = {
        "capacite": capacite, "type_cle": type_cle, "mode": mode,
        "affectations": _manuel(affectations, bacs, type_cle) if mode == "manuel" else {},
        "bacs": [[{"id": f"B{i}", "cles": []}] for i in range(bacs)],
    }
    trace = Trace(cas="Table construite")
    trace.note(f"Créer {bacs} bacs avec un bloc principal par bac.")
    for chaine in etat["bacs"]:
        trace.ecrire(chaine[0]["id"])
    # Les bacs de la construction restent en mémoire jusqu’à l’écriture finale.
    for valeur in cles:
        insertion = Trace()
        chaine = _bac(etat, valeur, insertion)
        _inserer(etat, chaine, valeur, insertion)
        trace.etapes.extend(etape for etape in insertion.etapes if not etape.startswith("Lire "))
        for adresse in insertion.ecritures:
            trace.ecrire(adresse)
        trace.reorganise |= insertion.reorganise
    etat["bilan"] = _bilan(etat)
    return etat, trace.resultat()


def operer(etat, action, valeur=None):
    etat = deepcopy(etat)
    trace = Trace()
    if action == "intervalle":
        trace.issue("Intervalle indisponible")
        trace.note("Les clés sont réparties par hachage. Utilisez le B+-arbre pour lire une plage de valeurs dans l’ordre.")
        return etat, trace.resultat()
    valeur = cle_operation(valeur, etat["type_cle"])
    chaine = _bac(etat, valeur, trace)
    i = _chercher(chaine, valeur, trace)
    if action == "inserer":
        if i is not None:
            doublon(valeur)
        _inserer(etat, chaine, valeur, trace)
    elif action == "supprimer" and i is not None:
        _supprimer(etat, chaine, i, valeur, trace)
    elif action in ("rechercher", "supprimer"):
        trace.issue("Clé introuvable" if i is None else "Clé trouvée")
        trace.note(f"La clé {valeur} est absente du bac." if i is None else f"La clé {valeur} se trouve dans {chaine[i]['id']}.")
    else:
        raise ErreurSaisie("Choisissez une opération sur la table de hachage.")
    etat["bilan"] = _bilan(etat)
    return etat, trace.resultat()

