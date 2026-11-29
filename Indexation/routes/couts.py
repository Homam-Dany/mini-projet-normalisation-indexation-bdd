from flask import Blueprint, render_template

from core.conseil import recommander
from core.couts import comparer
from . import json_exact, lire_requete

bp = Blueprint("couts", __name__)


@bp.get("/couts")
def page():
    return render_template("couts.html")


@bp.post("/api/couts")
def api():
    _, corps = lire_requete(("comparer",))
    lignes = comparer(corps)
    meilleur, conseil = recommander(lignes, corps["requete"], corps["contexte"])
    return json_exact(lignes=lignes, meilleur=meilleur, conseil=conseil, requete=corps["requete"])

