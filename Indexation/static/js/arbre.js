import {
    appeler, comparerCles, creer, dessinerBloc, formData, id, lireCle, message,
    nombre, presenterErreurs, remplir, simulateur, validerNombres,
} from './commun.js';

const svgNS = 'http://www.w3.org/2000/svg';
let observateur;

function tracer(svg, etat, boites, base) {
    const origine = base.getBoundingClientRect();
    if (!origine.width || !origine.height) return;
    const zones = new Map();
    for (const [nom, boite] of boites) zones.set(nom, boite.getBoundingClientRect());
    svg.setAttribute('viewBox', '0 0 ' + origine.width + ' ' + origine.height);
    function trait(dessin, classe) {
        const path = document.createElementNS(svgNS, 'path');
        path.setAttribute('d', dessin);
        path.setAttribute('class', classe);
        return path;
    }
    const liaisons = [];
    for (const noeud of Object.values(etat.noeuds)) {
        const a = zones.get(noeud.id);
        const x = a.left + a.width / 2 - origine.left;
        const y = a.bottom - origine.top;
        for (const enfant of noeud.enfants || []) {
            const b = zones.get(enfant);
            const finX = b.left + b.width / 2 - origine.left;
            const finY = b.top - origine.top;
            const coude = (y + finY) / 2;
            liaisons.push(trait(['M', x, y, 'V', coude, 'H', finX, 'V', finY].join(' '), 'lien-parent'));
        }
        if (noeud.suivant) {
            const b = zones.get(noeud.suivant);
            const debut = a.right - origine.left;
            const fin = b.left - origine.left - 2;
            const milieu = a.top + a.height / 2 - origine.top;
            liaisons.push(trait(['M', debut, milieu, 'H', fin, 'M', fin - 5, milieu - 4,
                'L', fin, milieu, 'L', fin - 5, milieu + 4].join(' '), 'lien-feuille'));
        }
    }
    svg.replaceChildren(...liaisons);
}

function dessiner(zone, etat, inseree) {
    observateur?.disconnect();
    zone.replaceChildren();
    if (!etat.racine) {
        zone.append(creer('p', 'texte-secondaire structure-vide', 'L’arbre est vide.'));
        return;
    }
    const defilement = creer('div', 'defilement arbre-defilement');
    defilement.tabIndex = 0;
    defilement.setAttribute('role', 'region');
    defilement.setAttribute('aria-label', 'B+-arbre déroulable horizontalement');
    const base = creer('div', etat.ordre > 4 ? 'arbre-scene arbre-large' : 'arbre-scene');
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('class', 'liaisons-arbre');
    svg.setAttribute('aria-hidden', 'true');
    const tableau = creer('table', 'table-arbre');
    tableau.setAttribute('role', 'presentation');
    const corps = tableau.createTBody();
    const niveaux = [];
    const boites = new Map();

    function repartir(nom, profondeur) {
        const noeud = etat.noeuds[nom];
        const cellules = niveaux[profondeur] || (niveaux[profondeur] = []);
        const cellule = creer('td');
        cellules.push(cellule);
        const annotation = nom === etat.racine ? 'Racine' : noeud.feuille ? 'Feuille' : 'Interne';
        const boite = dessinerBloc(noeud, etat.ordre, { noeud: true, annotation, inseree: noeud.feuille ? inseree : undefined });
        boite.removeAttribute('role');
        if (noeud.enfants) boite.append(creer('span', 'lecteur-seul', 'Enfants · ' + noeud.enfants.join(', ')));
        if (noeud.suivant) boite.append(creer('span', 'lecteur-seul', 'Feuille suivante · ' + noeud.suivant));
        cellule.append(boite);
        boites.set(nom, boite);
        const taille = noeud.enfants?.reduce((total, enfant) => total + repartir(enfant, profondeur + 1), 0) || 1;
        cellule.colSpan = taille;
        return taille;
    }

    repartir(etat.racine, 0);
    for (const niveau of niveaux) corps.insertRow().append(...niveau);
    base.append(svg, tableau);
    defilement.append(base);
    zone.append(defilement);
    observateur = new ResizeObserver(() => tracer(svg, etat, boites, base));
    observateur.observe(base);
    requestAnimationFrame(() => tracer(svg, etat, boites, base));
}

const intervalle = id('intervalle');
const projection = id('projection');
const boutonIntervalle = intervalle.querySelector('button');

function saisieIntervalle() {
    const valeurs = formData(intervalle);
    return { ...valeurs, bas_inclus: Boolean(valeurs.bas_inclus), haut_inclus: Boolean(valeurs.haut_inclus) };
}

function verifierIntervalle(etat, occupe) {
    let erreur = '';
    const valeurs = saisieIntervalle();
    try {
        const bas = lireCle(valeurs.bas, etat?.type_cle);
        const haut = lireCle(valeurs.haut, etat?.type_cle);
        if (bas.type !== haut.type || comparerCles(bas.valeur, haut.valeur) > 0) {
            erreur = 'Utilisez deux bornes du même type, dans l’ordre croissant.';
        }
    } catch (incident) {
        erreur = 'Vérifiez les bornes. ' + incident.message;
    }
    boutonIntervalle.disabled = occupe || Boolean(erreur);
    message(id('erreur-intervalle'), erreur);
    return !erreur;
}

function afficherProjection(resultat) {
    const zone = id('projection-resultat');
    zone.hidden = !resultat;
    zone.replaceChildren();
    if (!resultat) return;
    zone.append(creer('p', 'projection-resume', 'Fanout moyen ' + nombre(resultat.fanout) +
        ' · Hauteur estimée ' + nombre(resultat.hauteur)));
    zone.append(creer('p', 'texte-secondaire', resultat.niveaux.length
        ? 'Blocs de la racine aux feuilles · ' + resultat.niveaux.map(nombre).join(' → ')
        : 'Aucun bloc pour zéro enregistrement.'));
    const conteneur = creer('div', 'defilement tableau-zone');
    conteneur.tabIndex = 0;
    conteneur.setAttribute('role', 'region');
    conteneur.setAttribute('aria-label', 'Capacité par profondeur');
    const tableau = creer('table');
    const titre = tableau.createTHead().insertRow();
    ['Profondeur', 'Capacité (enregistrements)'].forEach((libelle) => {
        const cellule = creer('th', 'chiffre', libelle);
        cellule.scope = 'col';
        titre.append(cellule);
    });
    const corps = tableau.createTBody();
    for (const ligne of resultat.capacites) {
        corps.insertRow().append(creer('td', 'chiffre', nombre(ligne.profondeur)), creer('td', 'chiffre', nombre(ligne.capacite)));
    }
    conteneur.append(tableau);
    zone.append(conteneur);
}

const simulation = simulateur({
    dessiner,
    exemple: { cles: '17, 4, 31, 26, 45, 5, 12, 8, 36, 23, 2, 11, 41, 29, 50, 10, 19' },
    contient: (etat, cle) => Object.values(etat.noeuds).some((noeud) => noeud.feuille && noeud.cles.includes(cle)),
    resume: (etat) => {
        const blocs = Object.keys(etat.noeuds).length;
        return 'Maximum de ' + etat.ordre + ' clés par nœud · ' + blocs + (blocs === 1 ? ' bloc' : ' blocs');
    },
    actualiser: (donnees, occupe) => verifierIntervalle(donnees.etat, occupe),
    reinitialiser() {
        intervalle.reset();
        projection.reset();
        afficherProjection();
        message(id('erreur-projection'));
        verifierProjection();
    },
});
remplir(intervalle, simulation.lire('filtre'));
remplir(projection, simulation.lire('projectionSaisie'));
afficherProjection(simulation.lire('projectionResultat'));
verifierIntervalle(simulation.etat(), false);

intervalle.addEventListener('input', () => {
    verifierIntervalle(simulation.etat(), false);
    simulation.memoriser('filtre', saisieIntervalle());
});
intervalle.addEventListener('submit', (event) => {
    event.preventDefault();
    if (!verifierIntervalle(simulation.etat(), false)) return;
    const filtre = saisieIntervalle();
    const libelle = 'Rechercher ' + (filtre.bas_inclus ? '[' : ']') + filtre.bas.trim() + ', ' +
        filtre.haut.trim() + (filtre.haut_inclus ? ']' : '[');
    simulation.executer('intervalle', { filtre }, libelle);
});

let calculEnCours = false;

function verifierProjection() {
    const erreurs = validerNombres(projection);
    const valeurs = formData(projection);
    if (!erreurs['ordre-projection'] && !erreurs.taux &&
        (BigInt(valeurs['ordre-projection']) - 1n) * BigInt(valeurs.taux) < 200n) {
        erreurs.taux = 'Augmentez l’ordre ou le remplissage pour obtenir un fanout moyen d’au moins 2.';
    }
    presenterErreurs(projection, erreurs);
    projection.querySelector('button').disabled = calculEnCours || Boolean(Object.keys(erreurs).length);
    return !Object.keys(erreurs).length;
}

verifierProjection();
projection.addEventListener('input', () => {
    message(id('erreur-projection'));
    verifierProjection();
    simulation.memoriser('projectionSaisie', formData(projection));
});
projection.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (calculEnCours || !verifierProjection()) return;
    const valeurs = formData(projection);
    calculEnCours = true;
    verifierProjection();
    try {
        const reponse = await appeler(simulation.api, { action: 'capacite', ...valeurs, ordre: valeurs['ordre-projection'] });
        afficherProjection(reponse.projection);
        simulation.memoriser('projectionResultat', reponse.projection);
    } catch (incident) {
        message(id('erreur-projection'), incident.message);
    } finally {
        calculEnCours = false;
        verifierProjection();
    }
});

