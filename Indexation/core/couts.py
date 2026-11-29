from dataclasses import dataclass, field

from .erreurs import ErreurSaisie, choix, entier


def plafond(numerateur, denominateur):
    return -(-numerateur // denominateur)


@dataclass
class Trace:
    etapes: list = field(default_factory=list)
    lectures: list = field(default_factory=list)
    ecritures: list = field(default_factory=list)
    cas: str = ""
    reorganise: bool = False

    def lire(self, adresse, explication=None):
        if adresse not in self.lectures:
            self.lectures.append(adresse)
        if explication:
            self.etapes.append(explication)

    def ecrire(self, adresse):
        if adresse not in self.ecritures:
            self.ecritures.append(adresse)

    def note(self, texte):
        self.etapes.append(texte)

    def issue(self, cas, reorganise=False):
        self.cas = cas
        self.reorganise |= reorganise

    def resultat(self):
        return {
            "cas": self.cas,
            "reorganise": self.reorganise,
            "etapes": self.etapes,
            "lectures": len(self.lectures),
            "ecritures": len(self.ecritures),
            "chemin": self.lectures,
            "modifies": self.ecritures,
        }


def capacite_arbre(ordre, taux, n):
    ordre = entier(ordre, "L’ordre", 2)
    taux = entier(taux, "Le remplissage", 1, 100)
    n = entier(n, "Le nombre d’enregistrements", 0)
    fanout = (ordre - 1) * taux // 100
    if fanout < 2:
        raise ErreurSaisie("Le fanout moyen doit atteindre 2. Augmentez l’ordre ou le remplissage.")
    blocs = plafond(n, fanout)
    niveaux = [blocs] if n else []
    while blocs > 1:
        blocs = plafond(blocs, fanout)
        niveaux.append(blocs)
    capacites = [
        {"profondeur": d, "capacite": fanout ** d, "blocs": niveaux[d - 1] if d <= len(niveaux) else 0}
        for d in range(1, max(5, len(niveaux) + 1))
    ]
    return {"fanout": fanout, "hauteur": len(niveaux) if n > 1 else 0, "niveaux": list(reversed(niveaux)), "capacites": capacites}


def _hauteur(n, ordre):
    blocs = plafond(n, ordre)
    hauteur = int(blocs > 0)
    while blocs > 1:
        blocs = plafond(blocs, ordre + 1)
        hauteur += 1
    return hauteur


def _niveaux_creux(blocs, entrees):
    if entrees == 1 and blocs > 1:
        return None
    niveaux = 0
    while blocs:
        niveaux += 1
        blocs = plafond(blocs, entrees) if blocs > 1 else 0
    return niveaux


def comparer(parametres):
    n = entier(parametres.get("n"), "Le nombre d’enregistrements", 0)
    donnees = entier(parametres.get("donnees"), "Les enregistrements par bloc")
    entrees = entier(parametres.get("entrees"), "Les entrées par bloc")
    ordre = entier(parametres.get("ordre"), "L’ordre du B+-arbre", 2)
    bacs = entier(parametres.get("bacs"), "Le nombre de bacs")
    requete = choix(parametres.get("requete"), ("egalite", "intervalle", "jointure"), "Choisissez un type de requête.")
    contexte = choix(parametres.get("contexte"), ("trie", "secondaire", "memoire"), "Choisissez une organisation du fichier.")
    externe = entier(parametres.get("externe"), "Le nombre de recherches de T1", 0) if requete == "jointure" else 1
    blocs = plafond(n, donnees)
    dense = plafond(n, entrees)
    creux = plafond(blocs, entrees)
    niveaux = _niveaux_creux(creux, entrees)
    hauteur = _hauteur(n, ordre)
    bloc_resultat = int(n > 0)
    cout_hachage = max(1, plafond(plafond(n, bacs), donnees))
    unite_hachage = "bloc" if cout_hachage == 1 else "blocs"
    lignes = [
        ("scan", "Parcours complet", blocs, f"{blocs} blocs de données"),
        ("dense", "Index dense", dense.bit_length() + bloc_resultat, f"{dense} blocs d’index"),
        ("creux", "Index creux", creux.bit_length() + bloc_resultat, f"{creux} blocs d’index"),
        ("multi", "Index creux multiniveau", None if niveaux is None else niveaux + bloc_resultat,
         "La capacité doit être supérieure à 1." if niveaux is None else f"{niveaux} niveaux d’index"),
        ("arbre", "B+-arbre", hauteur + bloc_resultat, f"{hauteur} blocs du chemin, puis {bloc_resultat} bloc de données"),
        ("hachage", "Hachage", cout_hachage, f"{cout_hachage} {unite_hachage} par bac, sous répartition uniforme"),
    ]
    resultat = []
    reference = blocs * externe
    for identifiant, nom, cout, detail in lignes:
        if requete == "intervalle" and identifiant not in ("scan", "arbre"):
            cout, detail = None, "Le comparateur réserve les intervalles au parcours et au B+-arbre."
        elif contexte == "secondaire" and identifiant in ("creux", "multi"):
            cout, detail = None, "Le fichier doit être trié sur la clé."
        elif requete == "intervalle" and identifiant == "arbre":
            detail += " pour démarrer, puis lecture des blocs de la plage."
        if cout is not None:
            if requete == "jointure":
                detail = f"{externe} recherches × {cout} blocs. {detail}."
            cout *= externe
        gain = round((reference - cout) * 100 / reference, 1) if cout is not None and reference else None
        if requete == "intervalle" and identifiant == "arbre":
            gain = None
        resultat.append({"id": identifiant, "nom": nom, "cout": cout, "detail": detail, "gain": gain})
    return resultat

