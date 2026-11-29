from flask import Blueprint, jsonify, render_template

from core import b_arbre
from core.couts import capacite_arbre
from . import json_exact, lire_requete, operer

bp = Blueprint("arbre", __name__)


@bp.get("/arbre")
def page():
    return render_template("arbre.html")


@bp.post("/api/arbre")
def api():
    action, corps = lire_requete(("construire", "masse", "rechercher", "inserer", "supprimer", "intervalle", "capacite"))
    if action == "capacite":
        return json_exact(projection=capacite_arbre(corps.get("ordre"), corps.get("taux"), corps.get("n")))
    if action in ("construire", "masse"):
        etat, trace = b_arbre.construire(corps.get("cles"), corps.get("ordre"), masse=action == "masse")
    else:
        etat, trace = operer(b_arbre.operer, corps, action,
                            {"racine", "ordre", "noeuds", "prochain", "type_cle", "separations"},
                            filtre=corps.get("filtre"))
    return jsonify(etat=etat, trace=trace)

