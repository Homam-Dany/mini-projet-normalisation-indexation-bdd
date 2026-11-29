"use strict";

const element = (id) => document.getElementById(id);
const champs = ["attributs", "df", "dmv"];
const boutonsEtapes = [...document.querySelectorAll("[data-etape]")];
const exemple = JSON.parse(element("donnees-exemple").textContent);
const vuesRemplies = new Set();
let schemaAnalyse = null;
let analyseCourante = null;
let etapeCourante = 0;
let revision = 0;

function echapper(valeur) {
    return String(valeur).replace(/[&<>"']/g, (caractere) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[caractere]);
}

function ensemble(attributs) {
    return attributs.length ? `{ ${attributs.join(", ")} }` : "∅";
}

function jeton(valeur) {
    return `<code class="token">${echapper(valeur)}</code>`;
}

function jetons(valeurs, vide = "Aucun") {
    if (!valeurs.length) return `<span class="muted">${echapper(vide)}</span>`;
    return `<div class="tokens">${valeurs.map(jeton).join("")}</div>`;
}

function trace(titre, etapes, note = "") {
    const introduction = note ? `<p class="trace-note">${echapper(note)}</p>` : "";
    return `<details class="disclosure trace"><summary>${echapper(titre)}</summary>
        <div class="disclosure-body">${introduction}<ol>
            ${etapes.map((etape) => `<li>${echapper(etape)}</li>`).join("")}
        </ol></div></details>`;
}

function badge(texte, type = "neutral") {
    return `<span class="badge badge-${type}">${echapper(texte)}</span>`;
}

function equation(fermeture) {
    const depart = fermeture.ensemble === "∅" ? "∅" : ensemble([fermeture.ensemble]);
    return `${depart}⁺ = ${ensemble(fermeture.resultat)}`;
}

function montrerFermeture(fermeture) {
    const contenu = element("contenu-fermeture");
    const ouverte = contenu.querySelector("details")?.open;
    contenu.innerHTML = `<div class="closure-result">
        <code>${echapper(equation(fermeture))}</code>
        ${fermeture.supercle ? badge("Superclé", "success") : ""}
        </div>${trace("Voir le calcul", fermeture.etapes)}`;
    contenu.querySelector("details").open = Boolean(ouverte);
}

function montrerCouverture(couverture) {
    const effectives = couverture.df_effectives
        ? `<h2 class="sub-label">DF utilisées après prise en compte des DMV</h2>${jetons(couverture.df_effectives)}`
        : "";
    element("contenu-couverture").innerHTML = `
        <h2 class="sub-label">Dépendances retenues</h2>
        ${jetons(couverture.df, "Aucune DF non triviale.")}
        ${effectives}${trace("Voir les étapes de réduction", couverture.etapes)}`;
}

function rechercheCles(cles) {
    const obligatoires = cles.obligatoires.length
        ? `Attributs obligatoires : ${cles.obligatoires.join(", ")}. Retirer l’un d’eux empêche de déterminer toute la relation.`
        : "Aucun attribut n’est obligatoire dans toutes les clés candidates.";
    return [obligatoires,
        "Les ensembles sont essayés par taille croissante. Ceux qui déterminent tous les attributs sont retenus si aucune clé déjà trouvée n’y est incluse."];
}

function montrerCles(cles) {
    element("contenu-cles").innerHTML = `
        <div class="key-grid">
            <div class="key-cell feature"><h2>Clé primaire proposée</h2>${jeton(ensemble(cles.primaire))}
                <p>La clé la plus courte, puis la première selon l’ordre de saisie des attributs.</p></div>
            <div class="key-cell"><h2>Clés candidates</h2>${jetons(cles.candidates.map(ensemble))}</div>
            <div class="key-cell"><h2>Attributs premiers</h2>${jetons(cles.premiers)}</div>
            <div class="key-cell"><h2>Attributs non premiers</h2>${jetons(cles.non_premiers)}</div>
        </div>
        <p class="key-note"><strong>Superclés.</strong> Tout ensemble contenant au moins une clé candidate est une superclé.</p>
        ${trace("Voir la recherche des clés", rechercheCles(cles))}`;
}

function plusHauteForme(formes) {
    return formes.filter((forme) => forme.respectee).at(-1).nom;
}

function verdictForme(forme) {
    return forme.respectee ? "Respectée" : "Non respectée";
}

function montrerFormes(formes) {
    const liste = formes.map((forme) => {
        const total = forme.violations.length;
        const decompte = total
            ? `<span class="form-count">${total} ${total === 1 ? "dépendance en cause" : "dépendances en cause"}</span>`
            : "";
        const violations = total ? `<ul class="violations">${forme.violations.map(({dependance, raison}) =>
            `<li>${jeton(dependance)}<span>${echapper(raison)}</span></li>`
        ).join("")}</ul>` : "";
        return `<details class="disclosure" name="formes">
            <summary><span class="form-title">${echapper(forme.nom)}</span>
                ${badge(verdictForme(forme), forme.respectee ? "success" : "warning")}${decompte}</summary>
            <div class="disclosure-body"><p>${echapper(forme.regle)}</p>${violations}</div>
            </details>`;
    }).join("");
    element("contenu-formes").innerHTML = `
        <div class="summary-strip"><strong>Forme la plus élevée atteinte</strong>
            ${badge(plusHauteForme(formes))}</div>
        <div class="forms-list">${liste}</div>`;
}

function conclusionJointure(jointure) {
    return jointure.sans_perte ? "Jointure sans perte" : "Jointure avec perte";
}

function detailChase({sans_perte: sansPerte, fusions, ajouts}) {
    const constat = sansPerte
        ? "Une ligne entièrement distinguée a été obtenue."
        : "Le tableau se stabilise sans ligne entièrement distinguée.";
    return [constat, `Fusions de symboles : ${fusions}. Ajouts de lignes : ${ajouts}.`];
}

function verdictDependances(nom, perdues) {
    return `${nom} · ${perdues.length ? "non préservées" : "préservées"}`;
}

function resultatDependances(nom, perdues) {
    return `<div class="check-line">${badge(verdictDependances(nom, perdues), perdues.length ? "warning" : "success")}
        ${perdues.length ? jetons(perdues) : ""}</div>`;
}

function references(relation) {
    return relation.etrangeres.map((cle) => `${ensemble(cle.attributs)} → ${cle.cible}`);
}

function montrerPlan(plan) {
    const lignes = plan.relations.map((relation) => `
        <tr><th scope="row">${echapper(relation.nom)}</th>
            <td><span class="cell-label" aria-hidden="true">Attributs</span>${jeton(ensemble(relation.attributs))}</td>
            <td><span class="cell-label" aria-hidden="true">Clé primaire</span>${jeton(ensemble(relation.primaire))}</td>
            <td><span class="cell-label" aria-hidden="true">Niveau</span><span>${echapper(relation.niveau)}</span></td>
            <td><span class="cell-label" aria-hidden="true">Clés étrangères suggérées</span>${jetons(references(relation), "—")}</td></tr>`).join("");
    const nombre = plan.relations.length;
    element("contenu-decomposition").innerHTML = `
        <div class="plan-head"><h2>Relations après décomposition en ${echapper(plan.nom)}</h2>
            <p>${nombre} ${nombre === 1 ? "relation" : "relations"}</p></div>
        <div class="table-scroll" tabindex="0" role="region" aria-label="Relations après décomposition">
            <table role="table"><thead><tr><th scope="col">Relation</th><th scope="col">Attributs</th>
                <th scope="col">Clé primaire</th><th scope="col">Niveau</th>
                <th scope="col">Clés étrangères suggérées</th></tr></thead><tbody>${lignes}</tbody></table>
        </div>
        <div class="checks">
            ${badge(conclusionJointure(plan.jointure), plan.jointure.sans_perte ? "success" : "warning")}
            ${resultatDependances("DF", plan.df_perdues)}
            ${plan.dmv_perdues === null ? "" : resultatDependances("DMV au remontage", plan.dmv_perdues)}
        </div>
        ${trace("Voir les étapes de décomposition", plan.etapes)}
        ${trace("Voir la vérification de la jointure", detailChase(plan.jointure), "Chase du tableau initial.")}`;
}

function montrerDecompositions(analyse) {
    element("resume-decomposition").innerHTML = `<div class="summary-strip">
        <strong>Schéma de départ</strong><code>${echapper(relationInitiale(analyse))}</code>
        ${badge(plusHauteForme(analyse.formes))}</div>`;
    element("choisir-plan").innerHTML = analyse.decompositions.map((plan, index) => `
        <button class="button button-secondary" type="button" data-plan="${index}"
            aria-controls="contenu-decomposition" aria-pressed="${index === 0}">${echapper(plan.nom)}</button>
    `).join("");
    montrerPlan(analyse.decompositions[0]);
}

function relationInitiale(analyse) {
    return `R(${analyse.attributs.join(", ")})`;
}

function nomEtape(index) {
    return boutonsEtapes[index].lastElementChild.textContent;
}

function afficherEtape(index, deplacerFocus = true) {
    const bouton = boutonsEtapes[index];
    if (!bouton || (index > 0 && !analyseCourante)) return;
    etapeCourante = index;

    for (const [position, navigation] of boutonsEtapes.entries()) {
        navigation.disabled = position > 0 && !analyseCourante;
        if (position === index) navigation.setAttribute("aria-current", "step");
        else navigation.removeAttribute("aria-current");
        element(`etape-${position}`).hidden = position !== index;
    }
    element("titre-etape").textContent = bouton.dataset.titre;
    element("description-etape").textContent = bouton.dataset.description;
    element("position-etape").textContent = `Étape ${index + 1} sur ${boutonsEtapes.length}`;
    element("choisir-etape").value = String(index);
    element("navigation-mobile").hidden = !analyseCourante;
    element("aide-parcours").hidden = Boolean(analyseCourante);
    element("copier").hidden = !analyseCourante;
    element("copie-statut").textContent = "";

    element("schema-actif").hidden = index === 0 || index === boutonsEtapes.length - 1;
    if (analyseCourante) element("schema-actif").textContent = relationInitiale(analyseCourante);
    element("navigation-etapes").hidden = index === 0;
    if (index > 0) {
        element("texte-precedent").textContent = index === 1
            ? "Modifier le schéma" : nomEtape(index - 1);
        element("suivant").hidden = index === boutonsEtapes.length - 1;
        if (!element("suivant").hidden) element("texte-suivant").textContent = nomEtape(index + 1);
        remplirEtape(index);
    }
    if (deplacerFocus) {
        window.scrollTo(0, 0);
        element("titre-etape").focus({preventScroll: true});
    }
}

function remplirEtape(index) {
    if (vuesRemplies.has(index)) return;
    const {fermeture, couverture, cles, formes} = analyseCourante;
    const rendus = [
        () => montrerFermeture(fermeture),
        () => montrerCouverture(couverture),
        () => montrerCles(cles),
        () => montrerFormes(formes),
        () => montrerDecompositions(analyseCourante),
    ];
    rendus[index - 1]();
    vuesRemplies.add(index);
}

function afficherErreurs(erreurs = {}, noms = [...champs, "ensemble"]) {
    for (const nom of noms) {
        const messages = erreurs[nom] || [];
        const zone = element(`erreur-${nom}`);
        zone.replaceChildren(...messages.map((message) => {
            const ligne = document.createElement("p");
            ligne.textContent = message;
            return ligne;
        }));
        element(nom).setAttribute("aria-invalid", String(messages.length > 0));
    }
    if (erreurs.dmv) element("saisie-dmv").open = true;
}

function invaliderAnalyse() {
    revision += 1;
    schemaAnalyse = null;
    analyseCourante = null;
    vuesRemplies.clear();
    element("contenu-fermeture").replaceChildren();
    element("analyser").disabled = false;
    element("calculer").disabled = false;
    element("statut").textContent = "";
    afficherEtape(0, false);
}

async function envoyer(adresse, donnees) {
    const reponse = await fetch(adresse, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(donnees),
    });
    if (reponse.status === 400 || reponse.ok) return reponse.json();
    throw new Error("Réponse inattendue du serveur.");
}

async function analyser() {
    invaliderAnalyse();
    const demande = revision;
    const donnees = Object.fromEntries(champs.map((nom) => [nom, element(nom).value]));
    afficherErreurs();
    element("analyser").disabled = true;
    element("statut").textContent = "Analyse en cours…";
    try {
        const analyse = await envoyer("/api/analyser", donnees);
        if (demande !== revision) return;
        if (analyse.erreurs) {
            afficherErreurs(analyse.erreurs);
            element("statut").textContent = "Corrigez les champs signalés.";
            element(Object.keys(analyse.erreurs)[0]).focus();
            return;
        }
        schemaAnalyse = donnees;
        analyseCourante = analyse;
        element("ensemble").value = analyse.fermeture.ensemble;
        element("statut").textContent = "";
        afficherEtape(1);
    } catch {
        if (demande === revision) element("statut").textContent = "Impossible de terminer l’analyse. Réessayez.";
    } finally {
        if (demande === revision) element("analyser").disabled = false;
    }
}

element("schema-form").addEventListener("submit", (evenement) => {
    evenement.preventDefault();
    analyser();
});

element("fermeture-form").addEventListener("submit", async (evenement) => {
    evenement.preventDefault();
    if (!schemaAnalyse) return;
    const demande = revision;
    afficherErreurs({}, ["ensemble"]);
    element("calculer").disabled = true;
    try {
        const resultat = await envoyer("/api/fermeture", {...schemaAnalyse, ensemble: element("ensemble").value});
        if (demande !== revision) return;
        if (resultat.erreurs) {
            afficherErreurs(resultat.erreurs, ["ensemble"]);
            if (etapeCourante === 1) element("ensemble").focus();
        } else {
            analyseCourante.fermeture = resultat;
            montrerFermeture(resultat);
        }
    } catch {
        if (demande === revision) {
            afficherErreurs({ensemble: ["Impossible de calculer la fermeture. Réessayez."]}, ["ensemble"]);
        }
    } finally {
        if (demande === revision) element("calculer").disabled = false;
    }
});

for (const nom of champs) {
    element(nom).addEventListener("input", () => {
        if (analyseCourante || element("analyser").disabled) invaliderAnalyse();
        element("statut").textContent = "";
        afficherErreurs({}, [nom]);
    });
}

function activerClavierDf() {
    const champ = element("df");
    const zone = element("saisie-df");
    const clavier = element("clavier-df");
    const majuscules = clavier.querySelector('[data-action="majuscules"]');
    const lettres = clavier.querySelectorAll("[data-lettre]");
    const rangees = [...clavier.querySelectorAll(".clavier-rangee")].map((rangee) => [...rangee.children]);
    const saisies = {fleche: " -> ", ligne: "\n", effacer: ""};
    const directions = {ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0]};

    let clicExterieurEnCours = false;
    const afficher = () => { clavier.hidden = false; };
    const fermer = () => {
        clavier.hidden = true;
        clicExterieurEnCours = false;
    };
    champ.addEventListener("focus", afficher);
    champ.addEventListener("click", afficher);
    zone.addEventListener("focusout", (evenement) => {
        const cible = evenement.relatedTarget;
        if (!clicExterieurEnCours && !zone.contains(cible)) fermer();
    });
    zone.addEventListener("keydown", (evenement) => {
        if (evenement.key !== "Escape" || clavier.hidden) return;
        evenement.preventDefault();
        champ.focus({preventScroll: true});
        fermer();
    });

    // Garder les boutons du formulaire en place jusqu’à la fin du clic.
    document.addEventListener("pointerdown", (evenement) => {
        clicExterieurEnCours = !clavier.hidden && !zone.contains(evenement.target);
    });
    document.addEventListener("click", (evenement) => {
        if (!clavier.hidden && !zone.contains(evenement.target)) fermer();
        clicExterieurEnCours = false;
    });
    document.addEventListener("pointercancel", () => {
        clicExterieurEnCours = false;
        if (!zone.contains(document.activeElement)) fermer();
    });
    clavier.addEventListener("pointerdown", (evenement) => evenement.preventDefault());
    clavier.addEventListener("keydown", (evenement) => {
        const direction = directions[evenement.key];
        if (!direction) return;
        const touche = evenement.target;
        const index = rangees.findIndex((rangee) => rangee.includes(touche));
        if (index === -1) return;
        evenement.preventDefault();
        const [vertical, horizontal] = direction;
        const colonne = rangees[index].indexOf(touche);
        const rangee = rangees[index + vertical];
        if (!rangee) return;
        const suivante = rangee[Math.min(colonne + horizontal, rangee.length - 1)];
        if (!suivante || suivante === touche) return;
        touche.tabIndex = -1;
        suivante.tabIndex = 0;
        suivante.focus();
    });
    clavier.addEventListener("click", (evenement) => {
        const touche = evenement.target.closest("button");
        if (!touche) return;
        if (evenement.detail > 0) champ.focus({preventScroll: true});
        const action = touche.dataset.action;
        if (action === "majuscules") {
            const actives = majuscules.getAttribute("aria-pressed") !== "true";
            majuscules.setAttribute("aria-pressed", String(actives));
            for (const lettre of lettres) {
                lettre.textContent = actives ? lettre.dataset.lettre : lettre.dataset.lettre.toLowerCase();
            }
            return;
        }
        const texte = touche.dataset.lettre ? touche.textContent : saisies[action];
        let debut = champ.selectionStart;
        const fin = champ.selectionEnd;
        if (action === "effacer" && debut === fin && debut > 0) {
            debut -= Array.from(champ.value.slice(0, debut)).at(-1).length;
        }
        if (!texte && debut === fin) return;
        champ.setRangeText(texte, debut, fin, "end");
        champ.dispatchEvent(new Event("input", {bubbles: true}));
    });
}

activerClavierDf();

element("exemple").addEventListener("click", () => {
    invaliderAnalyse();
    afficherErreurs();
    for (const nom of champs) element(nom).value = exemple[nom];
    element("saisie-dmv").open = Boolean(exemple.dmv);
    element("statut").textContent = "Exemple chargé. Lancez l’analyse pour consulter les résultats.";
});

element("reinitialiser").addEventListener("click", () => {
    invaliderAnalyse();
    for (const nom of [...champs, "ensemble"]) element(nom).value = "";
    afficherErreurs();
    element("saisie-dmv").open = false;
    element("statut").textContent = "Formulaire réinitialisé.";
    element("attributs").focus();
});

for (const bouton of boutonsEtapes) {
    bouton.addEventListener("click", () => afficherEtape(Number(bouton.dataset.etape)));
}

element("choisir-etape").addEventListener("change", (evenement) =>
    afficherEtape(Number(evenement.currentTarget.value)));
element("precedent").addEventListener("click", () => afficherEtape(etapeCourante - 1));
element("suivant").addEventListener("click", () => afficherEtape(etapeCourante + 1));

element("choisir-plan").addEventListener("click", (evenement) => {
    const choix = evenement.target.closest("[data-plan]");
    if (!choix || choix.getAttribute("aria-pressed") === "true") return;
    for (const bouton of evenement.currentTarget.querySelectorAll("[data-plan]")) {
        bouton.setAttribute("aria-pressed", String(bouton === choix));
    }
    montrerPlan(analyseCourante.decompositions[Number(choix.dataset.plan)]);
});

function listeTexte(lignes, vide = "Aucune") {
    return lignes.length ? lignes.map((ligne) => `- ${ligne}`).join("\n") : vide;
}

function texteAnalyse(analyse) {
    const {fermeture, couverture, cles, formes, decompositions} = analyse;
    const verification = formes.map((forme) => [
        `${forme.nom} · ${verdictForme(forme)}`, forme.regle,
        ...forme.violations.map(({dependance, raison}) => `- ${dependance} · ${raison}`),
    ].join("\n")).join("\n\n");
    const plans = decompositions.map((plan) => {
        const relations = plan.relations.map((relation) =>
            `${relation.nom} ${ensemble(relation.attributs)} · ${relation.niveau} · Clé primaire ${ensemble(relation.primaire)} · Clés étrangères suggérées : ${references(relation).join(" | ") || "aucune"}`);
        const conservation = verdictDependances("DF", plan.df_perdues);
        const dmvs = plan.dmv_perdues === null ? [] : [
            verdictDependances("DMV au remontage", plan.dmv_perdues),
            ...plan.dmv_perdues.map((dmv) => `- ${dmv}`),
        ];
        return [`Plan ${plan.nom}`, ...relations, conclusionJointure(plan.jointure), ...detailChase(plan.jointure),
            conservation, ...plan.df_perdues.map((df) => `- ${df}`), ...dmvs, listeTexte(plan.etapes)].join("\n");
    }).join("\n\n");
    const sections = [
        `Atelier BDD · Analyse de ${relationInitiale(analyse)}`,
        `Fermeture\n${equation(fermeture)}${fermeture.supercle ? " · Superclé" : ""}\n${listeTexte(fermeture.etapes)}`,
        `Couverture minimale\n${listeTexte(couverture.df)}\n${listeTexte(couverture.etapes)}`,
    ];
    if (couverture.df_effectives) {
        sections.push(`DF utilisées après prise en compte des DMV\n${listeTexte(couverture.df_effectives)}`);
    }
    return [...sections,
        ["Clés", `Clé primaire proposée : ${ensemble(cles.primaire)}`,
            `Clés candidates : ${cles.candidates.map(ensemble).join(", ")}`,
            `Attributs premiers : ${cles.premiers.join(", ") || "aucun"}`,
            `Attributs non premiers : ${cles.non_premiers.join(", ") || "aucun"}`,
            "Une superclé contient au moins une clé candidate.", listeTexte(rechercheCles(cles))].join("\n"),
        `Formes normales\nForme la plus élevée atteinte : ${plusHauteForme(formes)}\n\n${verification}`,
        `Décompositions\nSchéma de départ : ${relationInitiale(analyse)} · ${plusHauteForme(formes)}\n\n${plans}`,
    ].join("\n\n");
}

async function copierTexte(texte) {
    if (navigator.clipboard && window.isSecureContext) {
        try {
            await navigator.clipboard.writeText(texte);
            return true;
        } catch {
            // Certains navigateurs réservent l’API aux pages autorisées.
        }
    }
    const zone = document.createElement("textarea");
    zone.className = "copy-source";
    zone.value = texte;
    document.body.append(zone);
    try {
        zone.select();
        return document.execCommand("copy");
    } finally {
        zone.remove();
        element("copier").focus();
    }
}

element("copier").addEventListener("click", async () => {
    const analyse = analyseCourante;
    if (!analyse) return;
    let copie = false;
    try {
        copie = await copierTexte(texteAnalyse(analyse));
    } catch {
        // La copie peut être bloquée par le navigateur.
    }
    if (analyse === analyseCourante) {
        element("copie-statut").textContent = copie ? "Analyse copiée." : "La copie a été bloquée par le navigateur.";
    }
});
