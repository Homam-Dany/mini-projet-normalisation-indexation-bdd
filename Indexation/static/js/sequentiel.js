import { creer, dessinerBloc, id, simulateur } from './commun.js';

function chaine(principal) {
    return [principal, ...principal.depassements];
}

function sectionStructure(titre, contenu) {
    const section = creer('section', 'groupe-structure');
    section.append(creer('h3', 'sous-titre-structure', titre), contenu);
    return section;
}

function dessiner(zone, etat, inseree) {
    zone.replaceChildren();
    const fichier = creer('div', 'groupes-blocs');
    for (const principal of etat.fichier.blocs) {
        const groupe = creer('div', 'chaine-blocs');
        chaine(principal).forEach((bloc, i) => {
            if (i) groupe.append(creer('span', 'liaison-bloc', '→'));
            groupe.append(dessinerBloc(bloc, etat.fichier.capacite, { depassement: i > 0, inseree }));
        });
        fichier.append(groupe);
    }
    if (!etat.fichier.blocs.length) fichier.append(creer('p', 'texte-secondaire', 'Le fichier est vide.'));
    zone.append(sectionStructure('Blocs de données', fichier));
    for (let i = etat.niveaux.length - 1; i >= 0; i--) {
        const ligne = creer('div', 'groupes-blocs');
        for (const page of etat.niveaux[i]) ligne.append(dessinerBloc(page, etat.capacite_index));
        zone.append(sectionStructure('Index · niveau ' + (i + 1), ligne));
    }
}

simulateur({
    dessiner,
    comparer: true,
    exemple: {
        cles: '48, 3, 9, 12, 28, 21, 34, 42, 50, 54, 59, 62, 65, 71, 75, 81, 90, 96',
        capacite: '2', capacite_index: '2', mode: 'multi',
    },
    contient: (etat, cle) => etat.fichier.blocs.some((bloc) => chaine(bloc).some((b) => b.cles.includes(cle))),
    resume(etat) {
        const type = { dense: 'Dense', creux: 'Creux', multi: 'Creux multiniveau' }[etat.mode];
        const niveaux = etat.niveaux.length;
        return type + ' · ' + niveaux + (niveaux === 1 ? ' niveau' : ' niveaux');
    },
    verifier(valeurs, resultat) {
        const secondaire = valeurs.organisation === 'secondaire';
        id('regle-secondaire').hidden = !secondaire;
        if (secondaire && valeurs.mode !== 'dense') return { mode: 'Choisissez l’index dense pour un fichier secondaire.' };
        if (valeurs.mode === 'multi' && Number(valeurs.capacite_index) === 1 &&
            resultat && resultat.cles.length > Number(valeurs.capacite)) {
            return { capacite_index: 'Saisissez au moins 2 entrées pour réduire le nombre de blocs à chaque niveau.' };
        }
        return {};
    },
});
