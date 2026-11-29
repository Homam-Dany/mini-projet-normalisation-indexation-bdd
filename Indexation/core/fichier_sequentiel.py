from .couts import plafond


def paquets(elements, capacite):
    return [elements[i:i + capacite] for i in range(0, len(elements), capacite)]


def nouveau_bloc(fichier, cles, depassement=False):
    identifiant = f"D{fichier['prochain']}"
    fichier["prochain"] += 1
    bloc = {"id": identifiant, "cles": list(cles)}
    if not depassement:
        bloc["depassements"] = []
    return bloc


def construire_fichier(cles, capacite, trie):
    fichier = {"capacite": capacite, "blocs": [], "prochain": 1}
    for groupe in paquets(sorted(cles) if trie else cles, capacite):
        fichier["blocs"].append(nouveau_bloc(fichier, groupe))
    return fichier


def chaine(bloc):
    return [bloc, *bloc["depassements"]]


def physique(fichier):
    blocs = {}
    for principal in fichier["blocs"]:
        suite = chaine(principal)
        for i, bloc in enumerate(suite):
            suivant = suite[i + 1]["id"] if i + 1 < len(suite) else None
            blocs[bloc["id"]] = (tuple(bloc["cles"]), suivant)
    return blocs


def lire_donnees(trace, bloc):
    if bloc["id"] not in trace.lectures:
        trace.lire(bloc["id"], f"Lire le bloc de données {bloc['id']}.")


def inserer(fichier, principal, valeur, trie, strategie, trace):
    blocs = fichier["blocs"]
    capacite = fichier["capacite"]
    if not blocs:
        blocs.append(nouveau_bloc(fichier, [valeur]))
        trace.issue("Premier bloc")
        trace.note(f"Créer le premier bloc de données pour {valeur}.")
        return
    if not trie:
        dernier = blocs[-1]
        lire_donnees(trace, dernier)
        if len(dernier["cles"]) < capacite:
            dernier["cles"].append(valeur)
            trace.issue("Place libre")
            trace.note(f"Ajouter {valeur} à la fin de {dernier['id']}.")
        else:
            blocs.append(nouveau_bloc(fichier, [valeur]))
            trace.issue("Nouveau bloc", True)
            trace.note(f"Créer {blocs[-1]['id']} à la fin du fichier.")
        return
    principal = principal or blocs[0]
    suite = chaine(principal)
    position = next(
        (i for i, bloc in enumerate(suite) if valeur <= bloc["cles"][-1]), len(suite) - 1
    )
    for bloc in suite[:position + 1]:
        lire_donnees(trace, bloc)
    cible = suite[position]
    if len(cible["cles"]) < capacite:
        cible["cles"] = sorted([*cible["cles"], valeur])
        trace.issue("Place libre")
        trace.note(f"Insérer {valeur} à sa place dans {cible['id']}.")
        return
    indice = blocs.index(principal)
    cles = sorted([*cible["cles"], valeur])
    if len(suite) == 1:
        for deplacement in (1, -1):
            voisin = indice + deplacement
            if not 0 <= voisin < len(blocs):
                continue
            autre = blocs[voisin]
            lire_donnees(trace, autre)
            if len(autre["cles"]) == capacite or autre["depassements"]:
                continue
            decalee = cles.pop(-1 if deplacement == 1 else 0)
            cible["cles"] = cles
            autre["cles"] = sorted([*autre["cles"], decalee])
            trace.issue("Décalage vers un voisin", True)
            trace.note(f"Déplacer {decalee} de {cible['id']} vers {autre['id']} pour libérer une place.")
            return
    if strategie == "bloc":
        milieu = plafond(len(cles), 2)
        cible["cles"] = cles[:milieu]
        nouveau = nouveau_bloc(fichier, cles[milieu:])
        blocs.insert(indice + 1, nouveau)
        trace.issue("Nouveau bloc", True)
        trace.note(f"Partager les clés entre {cible['id']} et le nouveau bloc {nouveau['id']}.")
        return
    report = valeur
    for bloc in suite[position:]:
        lire_donnees(trace, bloc)
        groupe = sorted([*bloc["cles"], report])
        bloc["cles"] = groupe[:capacite]
        if len(groupe) <= capacite:
            trace.issue("Place libre dans le dépassement", True)
            trace.note(f"Décaler les clés dans la chaîne de {principal['id']} jusqu’à {bloc['id']}.")
            return
        report = groupe[-1]
    nouveau = nouveau_bloc(fichier, [report], depassement=True)
    principal["depassements"].append(nouveau)
    trace.issue("Bloc de dépassement", True)
    trace.note(f"Relier {nouveau['id']} à la chaîne de {principal['id']} et y placer {report}.")


def supprimer(fichier, principal, cible, valeur, trace):
    cible["cles"].remove(valeur)
    trace.note(f"Retirer {valeur} du bloc {cible['id']}.")
    if cible["cles"]:
        return
    if cible is principal and principal["depassements"]:
        suivant = principal["depassements"].pop(0)
        lire_donnees(trace, suivant)
        principal["cles"] = suivant["cles"]
        trace.note(f"Rapatrier les clés de {suivant['id']} dans {principal['id']} et libérer {suivant['id']}.")
    elif cible is principal:
        fichier["blocs"].remove(principal)
        trace.note(f"Libérer le bloc vide {principal['id']}.")
    else:
        principal["depassements"].remove(cible)
        trace.note(f"Retirer le bloc vide {cible['id']} de la chaîne de {principal['id']}.")
    trace.reorganise = True

