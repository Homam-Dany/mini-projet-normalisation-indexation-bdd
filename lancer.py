import os
import socket
import subprocess
import sys
import time
import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path


PORT_PORTAIL = 5000
PORT_NORMALISATION = 5001
PORT_INDEXATION = 5002
HOTE = "127.0.0.1"

RACINE = Path(__file__).resolve().parent
SERVEURS = (
    ("Portail", "portail", PORT_PORTAIL),
    ("Normalisation", "normalisation", PORT_NORMALISATION),
    ("Indexation", "Indexation", PORT_INDEXATION),
)
DELAI_DEMARRAGE = 15


def adresse(port):
    return f"http://{HOTE}:{port}/"


def repond(port):
    connexion = HTTPConnection(HOTE, port, timeout=0.8)
    try:
        connexion.request("HEAD", "/")
        return connexion.getresponse().status == 200
    except (OSError, HTTPException):
        return False
    finally:
        connexion.close()


def verifier_configuration():
    for nom, dossier, port in SERVEURS:
        if not (RACINE / dossier / "app.py").is_file():
            raise RuntimeError(f"{nom} est introuvable. Rétablissez le dossier {dossier} et son fichier app.py.")
        with socket.socket() as prise:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                prise.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                prise.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                prise.bind((HOTE, port))
            except OSError as erreur:
                raise RuntimeError(
                    f"Le port {port} est indisponible pour {nom}. "
                    "Fermez le serveur qui l’utilise, puis relancez python lancer.py."
                ) from erreur


def demarrer(dossier, port):
    options = {}
    if dossier == "portail":
        chemin_python = os.environ.get("PYTHONPATH")
        racine = str(RACINE)
        options["env"] = {
            **os.environ,
            "PYTHONPATH": racine + os.pathsep + chemin_python if chemin_python else racine,
        }
    return subprocess.Popen(
        [sys.executable, "-B", "-m", "flask", "--app", "app:app", "--no-debug", "run",
         "--host", HOTE, "--port", str(port), "--no-reload"],
        cwd=RACINE / dossier,
        **options,
    )


def verifier_processus(processus):
    for nom, port, serveur in processus:
        if serveur.poll() is not None:
            raise RuntimeError(
                f"{nom} s’est arrêté sur le port {port} (code {serveur.returncode}). "
                "Consultez les détails ci-dessus et vérifiez l’installation des dépendances."
            )


def attendre_demarrage(processus):
    en_attente = {port: nom for nom, port, _ in processus}
    limite = time.monotonic() + DELAI_DEMARRAGE
    while en_attente:
        verifier_processus(processus)
        for port, nom in list(en_attente.items()):
            if repond(port):
                print(f"{nom} répond sur {adresse(port)}", flush=True)
                del en_attente[port]
        if en_attente and time.monotonic() >= limite:
            noms = ", ".join(en_attente.values())
            raise RuntimeError(f"Délai de démarrage dépassé pour {noms}. Consultez les détails ci-dessus.")
        if en_attente:
            time.sleep(0.15)
    verifier_processus(processus)


def surveiller(processus):
    portail, *ateliers = processus
    while True:
        verifier_processus((portail,))
        for atelier in ateliers[:]:
            nom, port, serveur = atelier
            if serveur.poll() is not None:
                print(f"{nom} s’est arrêté sur le port {port} (code {serveur.returncode}).", flush=True)
                ateliers.remove(atelier)
        time.sleep(0.5)


def arreter(processus):
    for _, _, serveur in processus:
        if serveur.poll() is None:
            serveur.terminate()
    for _, _, serveur in processus:
        try:
            serveur.wait(timeout=3)
        except subprocess.TimeoutExpired:
            serveur.kill()
            serveur.wait()


def lancer():
    processus = []
    try:
        verifier_configuration()
        for nom, dossier, port in SERVEURS:
            print(f"Démarrage de {nom} sur le port {port}…", flush=True)
            processus.append((nom, port, demarrer(dossier, port)))
        attendre_demarrage(processus)
        url = adresse(PORT_PORTAIL)
        print(f"Portail disponible sur {url} Appuyez sur Ctrl+C pour arrêter les trois serveurs.", flush=True)
        try:
            ouvert = webbrowser.open(url)
        except (OSError, webbrowser.Error):
            ouvert = False
        if not ouvert:
            print(f"Ouvrez {url} dans votre navigateur.", flush=True)
        surveiller(processus)
    except KeyboardInterrupt:
        print("\nArrêt des serveurs.", flush=True)
        return 0
    except (OSError, RuntimeError) as erreur:
        print(f"Impossible de poursuivre. {erreur}", file=sys.stderr, flush=True)
        return 1
    finally:
        arreter(processus)


if __name__ == "__main__":
    raise SystemExit(lancer())
