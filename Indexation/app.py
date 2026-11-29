from flask import Flask, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

from core.erreurs import ErreurSaisie
from routes import accueil, arbre, couts, hachage, sequentiel


def creer_app():
    application = Flask(__name__)
    application.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    for module in (accueil, sequentiel, arbre, hachage, couts):
        application.register_blueprint(module.bp)

    @application.errorhandler(ErreurSaisie)
    def saisie_invalide(erreur):
        return jsonify(erreur=str(erreur)), 400

    @application.errorhandler(RequestEntityTooLarge)
    def requete_trop_grande(_):
        return jsonify(erreur="La structure dépasse 2 Mio. Construisez un exemple plus petit."), 413

    return application


app = creer_app()

if __name__ == "__main__":
    app.run()

