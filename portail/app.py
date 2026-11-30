from flask import Flask, abort, render_template, send_from_directory

from lancer import PORT_INDEXATION, PORT_NORMALISATION, RACINE, adresse, repond


app = Flask(__name__)
APPLICATIONS = {
    "normalisation": ("Normalisation", PORT_NORMALISATION),
    "indexation": ("Indexation", PORT_INDEXATION),
}


@app.get("/")
def accueil():
    return render_template("accueil.html")


@app.get("/normalisation", defaults={"identifiant": "normalisation"})
@app.get("/indexation", defaults={"identifiant": "indexation"})
def application(identifiant):
    nom, port = APPLICATIONS[identifiant]
    return render_template("application.html", identifiant=identifiant, nom=nom, adresse=adresse(port))


@app.get("/disponibilite/<identifiant>")
def disponibilite(identifiant):
    if identifiant not in APPLICATIONS:
        abort(404)
    _, port = APPLICATIONS[identifiant]
    statut = 204 if repond(port) else 503
    return "", statut, {"Cache-Control": "no-store"}


@app.get("/polices/InterVariable.woff2")
def police_inter():
    return send_from_directory(RACINE / "Indexation" / "static" / "fonts", "InterVariable.woff2")
