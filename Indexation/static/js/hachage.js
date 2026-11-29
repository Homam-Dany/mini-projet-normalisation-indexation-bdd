import { badge, creer, dessinerBloc, id, lireCle, nombre, simulateur } from './commun.js';

function dessiner(zone, etat, inseree) {
    const { collisions, max_depassement, homogene, alertes, tailles } = etat.bilan;
    const bilan = creer('div', 'bilan-hachage');
    bilan.append(
        badge(nombre(collisions) + (collisions === 1 ? ' collision' : ' collisions')),
        badge('Dépassement maximal · ' + max_depassement),
        badge(homogene ? 'Répartition homogène' : 'Répartition inégale'),
    );
    zone.replaceChildren(bilan);
    for (const texte of alertes) zone.append(creer('p', 'message message-avertissement', texte));
    const liste = creer('div', 'liste-bacs');
    etat.bacs.forEach((chaine, i) => {
        const ligne = creer('div', 'bac');
        const description = creer('div', 'bac-description');
        const depassements = chaine.length - 1;
        const cles = nombre(tailles[i]) + (tailles[i] > 1 ? ' clés' : ' clé');
        const chaineResume = nombre(depassements) + (depassements > 1 ? ' dépassements' : ' dépassement');
        description.append(creer('strong', '', 'Bac ' + i),
            creer('small', 'texte-secondaire', cles + ' · ' + chaineResume));
        const blocs = creer('div', 'chaine-blocs');
        chaine.forEach((bloc, j) => {
            if (j) blocs.append(creer('span', 'liaison-bloc', '→'));
            blocs.append(dessinerBloc(bloc, etat.capacite, { depassement: j > 0, inseree }));
        });
        ligne.append(description, blocs);
        liste.append(ligne);
    });
    zone.append(liste);
}

function verifierAffectations(valeurs, resultat) {
    if (!valeurs.affectations.trim()) return 'Saisissez les bacs imposés sous la forme a=1, b=2.';
    const affectations = new Set();
    const bacs = Number(valeurs.bacs);
    for (const ligne of valeurs.affectations.trim().split(/\r?\n|,/)) {
        const separateur = ligne.lastIndexOf('=');
        if (separateur < 1) return 'Écrivez une affectation par clé sous la forme a=1.';
        try {
            const { valeur } = lireCle(ligne.slice(0, separateur), resultat?.type);
            if (affectations.has(valeur)) return 'Gardez une seule affectation pour ' + valeur + '.';
            affectations.add(valeur);
        } catch (erreur) {
            return erreur.message;
        }
        const numero = ligne.slice(separateur + 1).trim();
        if (!/^[+-]?[0-9]+$/.test(numero) || numero.length > 32 || !Number.isSafeInteger(Number(numero)) || Number(numero) < 0 || Number(numero) >= bacs) {
            return 'Saisissez un numéro de bac entre 0 et ' + Math.max(0, bacs - 1) + '.';
        }
    }
    const manquante = resultat?.cles.find((valeur) => !affectations.has(valeur));
    return manquante === undefined ? '' : 'Ajoutez une affectation pour ' + manquante + '.';
}

const simulation = simulateur({
    dessiner,
    exemple: { cles: 'a, b, c, d', bacs: '3', mode: 'manuel', affectations: 'a=1, b=2, c=1, d=0, e=1' },
    contient: (etat, cle) => etat.bacs.some((chaine) => chaine.some((bloc) => bloc.cles.includes(cle))),
    resume: (etat) => nombre(etat.bacs.length) + (etat.bacs.length === 1 ? ' bac' : ' bacs'),
    verifier(valeurs, resultat) {
        if (valeurs.mode === 'manuel') {
            const erreur = verifierAffectations(valeurs, resultat);
            if (erreur) {
                id('options-hachage').open = true;
                return { affectations: erreur };
            }
        } else if (resultat && valeurs.mode !== resultat.type) {
            return { mode: 'Choisissez une fonction adaptée au type de vos clés.' };
        }
        return {};
    },
    verifierCle(etat, cle) {
        if (etat.mode === 'manuel' && !Object.hasOwn(etat.affectations, String(cle))) {
            return 'Ajoutez une affectation pour ' + cle + ' dans les options, puis reconstruisez la table.';
        }
        return '';
    },
    actualiser(donnees, occupe) {
        id('intervalle-hachage').disabled = occupe;
        id('suggestion-arbre').hidden = donnees.derniere !== 'intervalle';
    },
});

id('intervalle-hachage').addEventListener('click', () => {
    simulation.executer('intervalle', {}, 'Vérifier la recherche par intervalle');
});

