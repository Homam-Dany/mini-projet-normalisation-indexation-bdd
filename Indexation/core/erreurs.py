import re

ENTIER = re.compile(r"[+-]?[0-9]+")
MAX_JS = 9_007_199_254_740_991


class ErreurSaisie(ValueError):
    pass


def entier(valeur, libelle, minimum=1, maximum=MAX_JS):
    if type(valeur) is int:
        nombre = valeur
    elif isinstance(valeur, str) and ENTIER.fullmatch(valeur.strip()) and len(valeur.strip()) <= 32:
        nombre = int(valeur)
    else:
        raise ErreurSaisie(f"{libelle} doit être un entier. Saisissez un nombre sans décimales.")
    if not minimum <= nombre <= maximum:
        raise ErreurSaisie(f"{libelle} doit être compris entre {minimum} et {maximum}.")
    return nombre


def cle(valeur):
    if type(valeur) is int:
        return entier(valeur, "La clé", -MAX_JS)
    if isinstance(valeur, str) and valeur.strip():
        valeur = valeur.strip()
        if ENTIER.fullmatch(valeur):
            return entier(valeur, "La clé", -MAX_JS)
        return valeur
    raise ErreurSaisie("Saisissez une clé entière ou une chaîne non vide.")


def liste_cles(valeurs, vide=False, type_attendu=None):
    if isinstance(valeurs, str):
        valeurs = re.split(r"\r?\n|,", valeurs.strip()) if valeurs.strip() else []
    if not isinstance(valeurs, list) or (not valeurs and not vide):
        raise ErreurSaisie("Saisissez au moins une clé, séparée des autres par une virgule ou un retour à la ligne.")
    resultat, vues = [], set()
    for valeur in valeurs:
        valeur = cle(valeur)
        if valeur in vues:
            raise ErreurSaisie(f"La valeur {valeur} existe déjà. Retirez le doublon.")
        if type_attendu is None:
            type_attendu = type(valeur)
        if type(valeur) is not type_attendu:
            raise ErreurSaisie("Utilisez des clés toutes entières ou toutes textuelles.")
        resultat.append(valeur)
        vues.add(valeur)
    return resultat


def cle_operation(valeur, type_cle):
    return liste_cles([valeur], type_attendu={"entier": int, "texte": str}.get(type_cle))[0]


def type_des_cles(cles):
    if cles:
        return "entier" if type(cles[0]) is int else "texte"
    return None


def choix(valeur, autorises, message):
    if valeur not in autorises:
        raise ErreurSaisie(message)
    return valeur


def doublon(valeur):
    raise ErreurSaisie(f"La valeur {valeur} existe déjà. Choisissez une autre clé.")

