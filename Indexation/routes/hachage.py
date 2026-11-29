from flask import Blueprint, jsonify, render_template

from core import hachage
from . import lire_requete, operer

bp = Blueprint("hachage", __name__)


@bp.get("/hachage")
def page():
    return render_template("hachage.html")


@bp.post("/api/hachage")
def api():
    action, corps = lire_requete(("construire", "rechercher", "inserer", "supprimer", "intervalle"))
    if action == "construire":
        etat, trace = hachage.construire(
            corps.get("cles"), corps.get("bacs"), corps.get("capacite"), corps.get("mode"), corps.get("affectations"),
        )
    else:
        etat, trace = operer(hachage.operer, corps, action, {"bacs", "capacite", "type_cle", "mode", "affectations"})
    return jsonify(etat=etat, trace=trace)

