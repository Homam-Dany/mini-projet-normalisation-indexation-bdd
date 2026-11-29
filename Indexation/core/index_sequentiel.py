from bisect import bisect_right
from copy import deepcopy

from . import fichier_sequentiel as fichiers
from .couts import Trace
from .erreurs import ErreurSaisie, choix, cle_operation, doublon, entier, liste_cles, type_des_cles


def _pages(entrees, capacite, niveau):
    return [
        {"id": f"I{niveau}.{i}", "entrees": groupe}
        for i, groupe in enumerate(fichiers.paquets(entrees, capacite), 1)
    ]


def _niveaux(etat):
    blocs = etat["fichier"]["blocs"]
    if etat["mode"] == "dense":
        entrees = sorted(
            [[cle, bloc["id"]] for principal in blocs for bloc in fichiers.chaine(principal) for cle in bloc["cles"]]
        )
    else:
        entrees = [[bloc["cles"][0], bloc["id"]] for bloc in blocs]
    capacite = etat["capacite_index"]
    niveaux = [_pages(entrees, capacite, 1)]
    if etat["mode"] == "multi":
        if capacite == 1 and len(niveaux[0]) > 1:
            raise ErreurSaisie("Le niveau supérieur doit réduire le nombre de blocs. Reconstruisez avec au moins 2 entrées par bloc d’index.")
        while len(niveaux[-1]) > 1:
            reperes = [[page["entrees"][0][0], page["id"]] for page in niveaux[-1]]
            niveaux.append(_pages(reperes, capacite, len(niveaux) + 1))
    return niveaux if entrees else []


def _index_physique(niveaux):
    return {page["id"]: page["entrees"] for niveau in niveaux for page in niveau}


def _enregistrer(avant, apres, trace, index=False):
    for adresse, contenu in apres.items():
        if avant.get(adresse) == contenu:
            continue
        if adresse in avant and adresse not in trace.lectures:
            type_bloc = "d’index" if index else "de données"
            trace.lire(adresse, f"Lire le bloc {type_bloc} {adresse} avant de le modifier.")
        trace.ecrire(adresse)
    for adresse in avant.keys() - apres.keys():
        if index:
            trace.note(f"Libérer le bloc d’index {adresse}.")


def construire(valeurs, capacite, capacite_index, mode="creux", organisation="primaire", strategie="bloc"):
    cles = liste_cles(valeurs)
    capacite = entier(capacite, "Les enregistrements par bloc")
    capacite_index = entier(capacite_index, "Les entrées par bloc d’index")
    mode = choix(mode, ("dense", "creux", "multi"), "Choisissez un type d’index.")
    organisation = choix(organisation, ("primaire", "secondaire"), "Choisissez l’organisation du fichier.")
    strategie = choix(strategie, ("bloc", "depassement"), "Choisissez la gestion d’un bloc plein.")
    if organisation == "secondaire" and mode != "dense":
        raise ErreurSaisie("Le fichier secondaire suit un autre ordre. Choisissez l’index dense.")
    fichier = fichiers.construire_fichier(cles, capacite, organisation == "primaire")
    etat = {
        "mode": mode, "organisation": organisation, "strategie": strategie, "type_cle": type_des_cles(cles),
        "fichier": fichier, "capacite_index": capacite_index,
    }
    etat["niveaux"] = _niveaux(etat)
    trace = Trace(cas="Index construit")
    trace.note("Trier les clés et les répartir en blocs." if organisation == "primaire"
               else "Répartir les clés en blocs dans l’ordre saisi, puis trier les entrées de l’index.")
    trace.note(f"Construire {len(etat['niveaux'])} niveau(x) d’index.")
    _enregistrer({}, fichiers.physique(fichier), trace)
    _enregistrer({}, _index_physique(etat["niveaux"]), trace, index=True)
    return etat, trace.resultat()


def _predecesseur(entrees, valeur):
    rang = bisect_right([entree[0] for entree in entrees], valeur) - 1
    return entrees[rang] if rang >= 0 else None


def _lire_index(page, valeur, trace):
    trace.lire(page["id"], f"Lire {page['id']} et comparer {valeur} aux clés de ce bloc d’index.")
    return _predecesseur(page["entrees"], valeur)


def _chercher_entree(etat, valeur, trace):
    niveaux = etat["niveaux"]
    if not niveaux:
        return None
    if etat["mode"] == "multi":
        page = niveaux[-1][0]
        for niveau in reversed(niveaux[:-1]):
            repere = _lire_index(page, valeur, trace)
            if repere is None:
                return None
            page = next(bloc for bloc in niveau if bloc["id"] == repere[1])
        return _lire_index(page, valeur, trace)
    pages = niveaux[0]
    gauche, droite = 0, len(pages) - 1
    candidat = None
    while gauche <= droite:
        milieu = (gauche + droite) // 2
        page = pages[milieu]
        repere = _lire_index(page, valeur, trace)
        if repere is None:
            droite = milieu - 1
        else:
            candidat = repere
            if valeur <= page["entrees"][-1][0]:
                break
            gauche = milieu + 1
    return candidat


def _localiser(etat, valeur, trace):
    repere = _chercher_entree(etat, valeur, trace)
    if repere is None:
        trace.note(f"Aucune entrée d’index ne précède {valeur}.")
        return None, None
    cle_repere, adresse = repere
    principal, cible = next(
        (bloc, cible) for bloc in etat["fichier"]["blocs"]
        for cible in fichiers.chaine(bloc) if cible["id"] == adresse
    )
    trace.note(f"L’entrée {cle_repere} pointe vers {adresse}.")
    if etat["mode"] == "dense":
        if cle_repere == valeur:
            fichiers.lire_donnees(trace, cible)
            return principal, cible
        return principal, None
    for bloc in fichiers.chaine(principal):
        fichiers.lire_donnees(trace, bloc)
        if valeur in bloc["cles"]:
            return principal, bloc
        if valeur < bloc["cles"][-1]:
            break
    return principal, None


def _regle_suppression(etat, principal, valeur, trace):
    if etat["mode"] == "dense":
        trace.issue("Entrée dense supprimée")
        trace.note(f"Retirer de l’index l’entrée de {valeur}.")
    elif valeur != principal["cles"][0]:
        trace.issue("Clé absente de l’index")
        trace.note("La clé ne figure pas dans l’index creux. Son entrée repère reste la même.")
    elif len(principal["cles"]) > 1 or principal["depassements"]:
        suite = fichiers.chaine(principal)
        suivante = principal["cles"][1] if len(principal["cles"]) > 1 else suite[1]["cles"][0]
        trace.issue("Repère remplacé")
        trace.note(f"Remplacer le repère {valeur} par la clé suivante du bloc ou de sa chaîne, {suivante}.")
    else:
        trace.issue("Repère supprimé")
        indice = etat["fichier"]["blocs"].index(principal)
        autre = etat["fichier"]["blocs"][indice + 1:]
        if autre:
            trace.note(f"La clé suivante {autre[0]['cles'][0]} a déjà son entrée. Retirer le repère {valeur}.")
        else:
            trace.note(f"Le dernier bloc devient vide. Retirer le repère {valeur}.")


def operer(etat, action, valeur):
    etat = deepcopy(etat)
    valeur = cle_operation(valeur, etat["type_cle"])
    trace = Trace()
    principal, cible = _localiser(etat, valeur, trace)
    if action == "rechercher" or (action == "supprimer" and cible is None):
        trace.issue("Clé trouvée" if cible else "Clé introuvable")
        trace.note(f"{valeur} se trouve dans {cible['id']}." if cible else f"La clé {valeur} est absente du fichier.")
        return etat, trace.resultat()
    fichier = etat["fichier"]
    avant = fichiers.physique(fichier)
    index_avant = _index_physique(etat["niveaux"])
    if action == "inserer":
        if cible:
            doublon(valeur)
        fichiers.inserer(fichier, principal, valeur, etat["organisation"] == "primaire", etat["strategie"], trace)
        etat["type_cle"] = etat["type_cle"] or type_des_cles([valeur])
    elif action == "supprimer":
        _regle_suppression(etat, principal, valeur, trace)
        fichiers.supprimer(fichier, principal, cible, valeur, trace)
    else:
        raise ErreurSaisie("Choisissez une opération sur l’index.")
    etat["niveaux"] = _niveaux(etat)
    index_apres = _index_physique(etat["niveaux"])
    if action == "inserer":
        trace.note("Mettre à jour les entrées d’index." if index_avant != index_apres
                   else "Les repères de l’index restent valides.")
    _enregistrer(avant, fichiers.physique(fichier), trace)
    _enregistrer(index_avant, index_apres, trace, index=True)
    return etat, trace.resultat()

