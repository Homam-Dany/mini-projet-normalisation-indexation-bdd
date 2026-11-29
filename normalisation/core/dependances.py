"""Lecture et représentation des dépendances."""

from dataclasses import dataclass
import re


IDENTIFIANT = re.compile(r"[^\W\d]\w*")
SEPARATEUR = re.compile(r"(->>|↠|->|→)")


@dataclass(frozen=True)
class Dependance:
    gauche: frozenset[str]
    droite: frozenset[str]


@dataclass(frozen=True)
class MVD:
    gauche: frozenset[str]
    droite: frozenset[str]


def texte_attributs(attributs, ordre=None):
    valeurs = sorted(attributs) if ordre is None else [a for a in ordre if a in attributs]
    return ", ".join(valeurs) if valeurs else "∅"


def texte_dependance(dependance, ordre=None):
    fleche = "↠" if isinstance(dependance, MVD) else "→"
    return f"{texte_attributs(dependance.gauche, ordre)} {fleche} {texte_attributs(dependance.droite, ordre)}"


def _mots(texte):
    texte = texte.strip()
    if not texte:
        raise ValueError("Indiquez au moins un attribut.")
    groupes = texte.split(",")
    if any(not groupe.strip() for groupe in groupes):
        raise ValueError("Une virgule doit séparer deux noms d’attributs.")
    mots = [mot for groupe in groupes for mot in groupe.split()]
    for mot in mots:
        if not IDENTIFIANT.fullmatch(mot):
            raise ValueError(f"Nom d’attribut invalide « {mot} ».")
    return mots


def lire_schema(texte):
    attributs = _mots(texte)
    for i, attribut in enumerate(attributs):
        if attribut in attributs[:i]:
            raise ValueError(f"L’attribut « {attribut} » apparaît plusieurs fois.")
    return tuple(attributs)


def lire_ensemble(texte, attributs):
    if texte.strip() in {"∅", "{}"}:
        return frozenset()
    resultat = set()
    for mot in _mots(texte):
        if mot in attributs:
            resultat.add(mot)
        elif len(mot) > 1 and all(lettre in attributs for lettre in mot):
            resultat.update(mot)
        else:
            raise ValueError(f"Attribut inconnu « {mot} ».")
    return frozenset(resultat)


def lire_dependances(texte, attributs, type_dependance=Dependance):
    dependances = []
    erreurs = []
    multivaluee = type_dependance is MVD
    fleches = {"->>", "↠"} if multivaluee else {"->", "→"}
    exemple = "A ->> B" if multivaluee else "A -> B"
    for numero, ligne in enumerate(texte.splitlines(), 1):
        if not ligne.strip():
            continue
        try:
            parties = SEPARATEUR.split(ligne.strip())
            if len(parties) != 3 or parties[1] not in fleches:
                raise ValueError(f"Utilisez une seule flèche, par exemple {exemple}.")
            gauche, _, droite = parties
            if not gauche.strip() or not droite.strip():
                raise ValueError("Renseignez les deux côtés de la flèche. Écrivez ∅ pour un déterminant vide.")
            resultat_droite = lire_ensemble(droite, attributs)
            if not resultat_droite:
                raise ValueError("La partie droite doit contenir au moins un attribut.")
            dependance = type_dependance(lire_ensemble(gauche, attributs), resultat_droite)
            if dependance not in dependances:
                dependances.append(dependance)
        except ValueError as erreur:
            erreurs.append(f"Ligne {numero} · {erreur}")
    return dependances, erreurs
