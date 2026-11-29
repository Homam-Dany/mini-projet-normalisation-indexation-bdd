from flask import Flask, jsonify, render_template, request

from core.cles import cle_primaire, cles_candidates
from core.couverture import couverture_minimale
from core.decomposition import decomposer, synthetiser_3fn
from core.dependances import (
    MVD, lire_dependances, lire_ensemble, lire_schema, texte_attributs, texte_dependance,
)
from core.fermeture import Implications, fermeture
from core.formes_normales import verifier_formes, violations_4fn, violations_fnbc
from core.verification import dfs_non_preservees, dmvs_non_preservees, jointure_sans_perte


app = Flask(__name__)
EXEMPLE = {
    "attributs": "A, B, C, D, E",
    "df": "AB -> C\nC -> B\nA -> D\nD -> E",
    "dmv": "",
}


@app.get("/")
def accueil():
    return render_template("index.html", exemple=EXEMPLE)


def lire_requete(avec_ensemble=False):
    donnees = request.get_json(silent=True)
    if not isinstance(donnees, dict):
        return None, {"attributs": ["Envoyez les données du formulaire au format JSON."]}
    erreurs = {}
    champs = ["attributs", "df", "dmv"]
    if avec_ensemble:
        champs.append("ensemble")
    for champ in champs:
        if not isinstance(donnees.get(champ, ""), str):
            erreurs[champ] = ["Ce champ doit contenir du texte."]
    if erreurs:
        return None, erreurs
    try:
        ordre = lire_schema(donnees.get("attributs", ""))
    except ValueError as erreur:
        return None, {"attributs": [str(erreur)]}
    dfs, erreurs_df = lire_dependances(donnees.get("df", ""), ordre)
    dmvs, erreurs_dmv = lire_dependances(donnees.get("dmv", ""), ordre, MVD)
    if erreurs_df:
        erreurs["df"] = erreurs_df
    if erreurs_dmv:
        erreurs["dmv"] = erreurs_dmv
    ensemble = frozenset({ordre[0]})
    if avec_ensemble:
        try:
            ensemble = lire_ensemble(donnees.get("ensemble", ""), ordre)
        except ValueError as erreur:
            erreurs["ensemble"] = [str(erreur)]
    return (ordre, dfs, dmvs, ensemble), erreurs


def _resultat_fermeture(ensemble, implications, ordre):
    etapes = []
    df_seules = fermeture(ensemble, implications.dfs, etapes)
    etapes_mixtes = []
    resultat = implications.fermeture(ensemble, etapes_mixtes)
    trace = [
        f"{texte_dependance(df, ordre)} ajoute {texte_attributs(ajouts, ordre)}."
        for df, ajouts in etapes
    ]
    if resultat != df_seules:
        for operation, dependance, parties in etapes_mixtes:
            notation = texte_dependance(dependance, ordre)
            if operation == "scinder":
                blocs = " et ".join(texte_attributs(bloc, ordre) for bloc in parties)
                trace.append(f"La DMV {notation} permet de faire varier séparément les groupes {blocs}.")
            else:
                bloc, ajouts = (texte_attributs(partie, ordre) for partie in parties)
                trace.append(
                    f"Dans le groupe {bloc}, la DF {notation} impose l’égalité sur {ajouts}. "
                    "Ces attributs rejoignent la fermeture."
                )
    if not trace:
        trace.append("Aucune dépendance n’ajoute d’attribut à l’ensemble de départ.")
    return {
        "ensemble": texte_attributs(ensemble, ordre),
        "resultat": [a for a in ordre if a in resultat],
        "supercle": resultat == implications.attributs,
        "etapes": trace,
    }


@app.post("/api/fermeture")
def calculer_fermeture():
    valeurs, erreurs = lire_requete(avec_ensemble=True)
    if erreurs:
        return jsonify(erreurs=erreurs), 400
    ordre, dfs, dmvs, ensemble = valeurs
    return jsonify(_resultat_fermeture(ensemble, Implications(ordre, dfs, dmvs), ordre))


def _resultat_couverture(couverture_saisie, etapes, couverture, ordre):
    trace = []
    for operation, avant, apres in etapes:
        if operation == "atomiser":
            details = ", ".join(texte_dependance(df, ordre) for df in avant)
            trace.append(f"Parties droites atomiques et DF triviales écartées. {details or 'Aucune DF.'}")
        elif operation == "reduire":
            retire = texte_attributs(avant.gauche - apres.gauche, ordre)
            trace.append(
                f"{texte_dependance(avant, ordre)} devient {texte_dependance(apres, ordre)}. "
                f"La fermeture permet de retirer {retire} du déterminant."
            )
        else:
            trace.append(f"{texte_dependance(avant, ordre)} découle des autres DF et est supprimée.")
    ajustee = set(couverture) != set(couverture_saisie)
    return {
        "df": [texte_dependance(df, ordre) for df in couverture_saisie],
        "df_effectives": [texte_dependance(df, ordre) for df in couverture] if ajustee else None,
        "etapes": trace,
    }


def _serie_formes(relation, implications, cles, dmvs, ordre):
    deux, trois, fnbc, quatre = verifier_formes(relation, implications, cles, dmvs)

    def element(df, raison):
        return {"dependance": texte_dependance(df, ordre), "raison": raison}

    def partielle(cle):
        return f"Le déterminant est une partie stricte de la clé candidate {{{texte_attributs(cle, ordre)}}}."

    def transitive(df):
        cle = texte_attributs(cle_primaire(cles, ordre), ordre)
        gauche = texte_attributs(df.gauche, ordre)
        droite = texte_attributs(df.droite, ordre)
        return f"Dépendance transitive {{{cle}}} → {{{gauche}}} → {droite}. {droite} est non premier."

    def forme(nom, regle, violations=()):
        return {"nom": nom, "regle": regle, "respectee": not violations, "violations": list(violations)}

    return [
        forme("1FN", "On suppose les valeurs atomiques. Il faudrait des lignes de données pour le vérifier."),
        forme("2FN", "Un attribut non premier doit dépendre entièrement de chaque clé candidate.",
              [element(df, partielle(cle)) for df, cle in deux]),
        forme("3FN", "Toute DF non triviale a un déterminant superclé ou un attribut droit premier.",
              [element(df, partielle(cle) if cle is not None else transitive(df)) for df, cle in trois]),
        forme("FNBC", "Toute DF non triviale a une superclé pour déterminant.",
              [element(df, "Le déterminant ne fixe pas tous les attributs de la relation.") for df in fnbc]),
        forme("4FN", "Toute DMV non triviale a une superclé pour déterminant. Les DF induisent aussi des DMV.",
              [element(dmv, "La DMV sépare deux groupes non vides et son déterminant n’est pas une superclé.")
               for dmv in quatre]),
    ]


def _niveau(relation, implications, cles):
    violation = next(violations_fnbc(relation, implications), None)
    if violation is None:
        return "FNBC" if next(violations_4fn(relation, implications, toutes=False), None) else "4FN"
    premiers = frozenset().union(*cles)
    non_premiers = [df for df in violations_fnbc(relation, implications) if not df.droite <= premiers]
    if not non_premiers:
        return "3FN"
    return "1FN" if any(df.gauche < cle for df in non_premiers for cle in cles) else "2FN"


def _resume_decomposition(nom, fragments, etapes, relation, implications, dfs, dmvs, ordre):
    def en_ordre(attributs):
        return [a for a in ordre if a in attributs]

    def ensemble(attributs):
        return "{" + texte_attributs(attributs, ordre) + "}" if attributs else "∅"

    if nom == "3FN":
        trace = []
        for operation, gauche, droite in etapes:
            if operation == "grouper":
                trace.append(f"Regrouper les DF de déterminant {ensemble(gauche)} dans {ensemble(gauche | droite)}.")
            elif operation == "incluse":
                trace.append(f"Retirer {ensemble(gauche)}, incluse dans {ensemble(droite)}.")
            else:
                trace.append(f"Ajouter {ensemble(gauche)} pour qu’une relation contienne une clé candidate.")
    else:
        trace = [
            f"Dans {ensemble(source)}, {texte_dependance(dep, ordre)} viole la {nom}. "
            f"Scinder en {ensemble(gauche)} et {ensemble(droite)}."
            for source, dep, gauche, droite in etapes
        ]
    if not trace:
        trace = [f"Le schéma est conservé en une seule relation pour la {nom}."]

    relations = []
    for index, fragment in enumerate(fragments, 1):
        cles = cles_candidates(fragment, implications)
        relations.append({
            "nom": f"R{index}",
            "attributs": en_ordre(fragment),
            "primaire": en_ordre(cle_primaire(cles, ordre)),
            "niveau": _niveau(fragment, implications, cles),
            "etrangeres": [],
        })
    for source in relations:
        for cible in relations:
            if source is not cible and cible["primaire"] and set(cible["primaire"]) <= set(source["attributs"]):
                source["etrangeres"].append({"attributs": cible["primaire"], "cible": cible["nom"]})

    sans_perte, fusions, ajouts = jointure_sans_perte(relation, fragments, implications)
    df_perdues = dfs_non_preservees(dfs, fragments, implications)
    dmv_perdues = dmvs_non_preservees(dmvs, fragments, implications)
    return {
        "nom": nom,
        "relations": relations,
        "etapes": trace,
        "jointure": {"sans_perte": sans_perte, "fusions": fusions, "ajouts": ajouts},
        "df_perdues": [texte_dependance(df, ordre) for df in df_perdues],
        "dmv_perdues": [texte_dependance(dmv, ordre) for dmv in dmv_perdues] if dmvs else None,
    }


@app.post("/api/analyser")
def analyser():
    valeurs, erreurs = lire_requete()
    if erreurs:
        return jsonify(erreurs=erreurs), 400
    ordre, dfs, dmvs, ensemble = valeurs
    relation = frozenset(ordre)
    implications = Implications(relation, dfs, dmvs)

    fermeture_initiale = _resultat_fermeture(ensemble, implications, ordre)
    etapes = []
    couverture_saisie = couverture_minimale(dfs, etapes)
    contexte_df = Implications(relation, couverture_saisie)
    if implications.dmvs and any(
        df.droite - contexte_df.fermeture(df.gauche) for df in implications.projeter_df(relation)
    ):
        couverture = couverture_minimale(implications.projeter_df(relation))
    else:
        couverture = couverture_saisie
    resultat_couverture = _resultat_couverture(couverture_saisie, etapes, couverture, ordre)

    cles = cles_candidates(relation, implications)
    primaire = cle_primaire(cles, ordre)
    premiers = frozenset().union(*cles)
    formes = _serie_formes(relation, implications, cles, dmvs, ordre)

    analyses = [("3FN", synthetiser_3fn(relation, couverture, primaire)),
                ("FNBC", decomposer(relation, implications, "FNBC"))]
    if dmvs:
        analyses.append(("4FN", decomposer(relation, implications, "4FN")))
    return jsonify(
        attributs=list(ordre),
        fermeture=fermeture_initiale,
        couverture=resultat_couverture,
        cles={
            "candidates": [[a for a in ordre if a in cle] for cle in cles],
            "primaire": [a for a in ordre if a in primaire],
            "obligatoires": [a for a in ordre if a in frozenset.intersection(*cles)],
            "premiers": [a for a in ordre if a in premiers],
            "non_premiers": [a for a in ordre if a not in premiers],
        },
        formes=formes,
        decompositions=[
            _resume_decomposition(nom, fragments, trace, relation, implications,
                                  [*dfs, *couverture], dmvs, ordre)
            for nom, (fragments, trace) in analyses
        ],
    )


if __name__ == "__main__":
    app.run()
