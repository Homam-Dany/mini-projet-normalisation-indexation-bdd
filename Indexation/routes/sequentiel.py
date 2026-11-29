from flask import Blueprint, jsonify, render_template

from core import index_sequentiel
from . import lire_requete, operer

bp = Blueprint("sequentiel", __name__)


@bp.get("/sequentiel")
def page():
    return render_template("sequentiel.html")


@bp.post("/api/sequentiel")
def api():
    action, corps = lire_requete(("construire", "rechercher", "inserer", "supprimer"))
    if action == "construire":
        etat, trace = index_sequentiel.construire(
            corps.get("cles"), corps.get("capacite"), corps.get("capacite_index"),
            corps.get("mode"), corps.get("organisation"), corps.get("strategie"),
        )
    else:
        etat, trace = operer(index_sequentiel.operer, corps, action,
                            {"fichier", "niveaux", "capacite_index", "mode", "organisation", "strategie", "type_cle"})
    return jsonify(etat=etat, trace=trace)

