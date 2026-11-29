def recommander(lignes, requete, contexte):
    possibles = {ligne["id"]: ligne for ligne in lignes if ligne["cout"] is not None}
    if requete == "intervalle":
        return "arbre", "Choisissez le B+-arbre pour un intervalle. Il trouve la première clé de la plage, puis suit les feuilles chaînées."
    if contexte == "memoire":
        return "hachage", "Pour une relation temporaire en mémoire, choisissez une table de hachage pour accéder directement au bac."
    preference = ("hachage", "arbre", "multi", "creux", "dense", "scan")
    meilleur = min((possibles[nom] for nom in preference if nom in possibles), key=lambda ligne: ligne["cout"])
    principe = {
        "scan": "Le parcours complet est le plus économique pour la taille de fichier donnée.",
        "hachage": "Le hachage atteint directement le bac pour une recherche par égalité.",
        "arbre": "Le B+-arbre limite la recherche au chemin de la racine à la feuille.",
        "multi": "Le fichier est trié sur la clé. Un bloc par niveau suffit pour descendre dans l’index creux.",
        "creux": "Le fichier est trié sur la clé. Une entrée par bloc de données suffit.",
        "dense": "La recherche dichotomique ramène rapidement à l’entrée de la clé.",
    }[meilleur["id"]]
    if contexte == "secondaire":
        principe += " Sur cet attribut, un index séquentiel doit être dense."
    elif requete == "jointure":
        principe += " Utilisez cette méthode pour chaque recherche sur T2."
    return meilleur["id"], principe

