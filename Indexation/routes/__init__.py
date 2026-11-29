from flask import jsonify, request

from core.erreurs import ErreurSaisie, MAX_JS, choix


def lire_requete(actions):
    corps = request.get_json(silent=True)
    if not isinstance(corps, dict):
        raise ErreurSaisie("La demande est illisible. Relancez l’action depuis la page.")
    action = choix(corps.get("action"), actions, "Choisissez une action proposée sur cette page.")
    return action, corps


def operer(fonction, corps, action, champs, **options):
    etat = corps.get("etat")
    message = "L’état de la structure est invalide. Reconstruisez la structure depuis le panneau Données."
    if not isinstance(etat, dict) or not champs <= etat.keys():
        raise ErreurSaisie(message)
    try:
        return fonction(etat, action, corps.get("cle"), **options)
    except ErreurSaisie:
        raise
    except (KeyError, TypeError, IndexError, StopIteration, ValueError, AttributeError) as erreur:
        raise ErreurSaisie(message) from erreur


def _entiers_exacts(objet):
    if type(objet) is int and abs(objet) > MAX_JS:
        return str(objet)
    if isinstance(objet, dict):
        return {cle: _entiers_exacts(valeur) for cle, valeur in objet.items()}
    if isinstance(objet, list):
        return [_entiers_exacts(valeur) for valeur in objet]
    return objet


def json_exact(**champs):
    return jsonify(_entiers_exacts(champs))

