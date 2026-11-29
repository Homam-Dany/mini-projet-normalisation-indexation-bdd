from flask import Blueprint, render_template

bp = Blueprint("accueil", __name__)


@bp.get("/")
def page():
    return render_template("accueil.html")


@bp.get("/aide")
def aide():
    return render_template("aide.html")

