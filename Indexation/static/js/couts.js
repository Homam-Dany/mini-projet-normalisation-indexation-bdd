import {
    appeler, badge, chargerSession, creer, formData, id, message, nombre,
    presenterErreurs, remplir, sauverSession, validerNombres,
} from './commun.js';

const formulaire = id('parametres');
const bouton = formulaire.querySelector('button[type="submit"]');
const defaut = formData(formulaire);
let donnees = chargerSession('couts');
let occupe = false;

function sauvegarder() {
    donnees.formulaire = formData(formulaire);
    if (!sauverSession('couts', donnees)) {
        id('annonce-couts').textContent = 'Le stockage de la page est indisponible.';
    }
}

function verifier() {
    id('parametre-jointure').hidden = formulaire.elements.requete.value !== 'jointure';
    const erreurs = validerNombres(formulaire);
    presenterErreurs(formulaire, erreurs);
    const raison = Object.values(erreurs)[0];
    message(id('raison-couts'), raison || '');
    bouton.disabled = occupe || Boolean(raison);
    bouton.setAttribute('aria-describedby', 'raison-couts');
    return !raison;
}

function afficher() {
    const { resultat } = donnees;
    id('attente-couts').hidden = Boolean(resultat);
    id('resultat-couts').hidden = !resultat;
    if (!resultat) return;
    id('conseil-couts').textContent = resultat.conseil;
    const notes = {
        egalite: 'Estimations pour une recherche ponctuelle. Le gain est calculé par rapport au parcours complet.',
        intervalle: 'Pour le B+-arbre, le tableau donne le coût pour atteindre le début de la plage. Les lectures suivantes dépendent des clés demandées.',
        jointure: 'Le parcours complet lit T2 à chaque recherche de T1. Un index réduit le coût de chacune de ces recherches.',
    };
    id('note-couts').textContent = notes[resultat.requete];
    const lignes = resultat.lignes.map((ligne) => {
        const recommande = ligne.id === resultat.meilleur;
        const tr = creer('tr', recommande ? 'recommande' : '');
        const methode = creer('th');
        methode.scope = 'row';
        const titre = creer('div', 'methode-cout');
        titre.append(creer('span', '', ligne.nom));
        if (recommande) titre.append(badge('Recommandé'));
        methode.append(titre, creer('p', 'texte-secondaire', ligne.detail));
        const cout = ligne.cout === null ? '—' : nombre(ligne.cout);
        const gain = ligne.gain === null ? '—' : nombre(ligne.gain) + ' %';
        tr.append(methode, creer('td', 'chiffre', cout), creer('td', 'chiffre', gain));
        return tr;
    });
    id('lignes-couts').replaceChildren(...lignes);
}

remplir(formulaire, donnees.formulaire);
verifier();
afficher();

formulaire.addEventListener('input', () => {
    verifier();
    message(id('erreur-couts'));
    sauvegarder();
});
formulaire.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (occupe || !verifier()) return;
    occupe = true;
    verifier();
    message(id('erreur-couts'));
    try {
        donnees.resultat = await appeler(formulaire.dataset.api, { action: 'comparer', ...formData(formulaire) });
        afficher();
        id('annonce-couts').textContent = 'Comparaison terminée. ' + donnees.resultat.conseil;
        sauvegarder();
    } catch (incident) {
        message(id('erreur-couts'), incident.message);
    } finally {
        occupe = false;
        verifier();
    }
});
id('exemple-couts').addEventListener('click', () => {
    if (occupe) return;
    if (JSON.stringify(formData(formulaire)) !== JSON.stringify(defaut) &&
        !window.confirm('Remplacer la saisie du panneau Données par un exemple ?')) return;
    remplir(formulaire, { ...defaut, n: '12000', donnees: '40', entrees: '60', requete: 'jointure', externe: '25', ordre: '50' });
    message(id('erreur-couts'));
    verifier();
    sauvegarder();
});
id('reset-couts').addEventListener('click', () => {
    if (occupe || !window.confirm('Effacer la comparaison et la saisie de cette page ?')) return;
    donnees = {};
    formulaire.reset();
    message(id('erreur-couts'));
    verifier();
    afficher();
    sauvegarder();
});

