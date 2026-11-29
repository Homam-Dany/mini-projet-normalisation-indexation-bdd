export const id = (nom) => document.getElementById(nom);
const decimal = /^[+-]?[0-9]+$/;
const format = new Intl.NumberFormat('fr-FR');

export function nombre(valeur) {
    return format.format(typeof valeur === 'string' && decimal.test(valeur) ? BigInt(valeur) : valeur);
}

export function creer(balise, classe, texte) {
    const element = document.createElement(balise);
    if (classe) element.className = classe;
    if (texte !== undefined) element.textContent = texte;
    return element;
}

export function message(element, texte = '') {
    element.textContent = texte;
    element.hidden = !texte;
}

export function erreurChamp(champ, element, texte) {
    if (texte) champ.setAttribute('aria-invalid', 'true');
    else champ.removeAttribute('aria-invalid');
    if (element) message(element, texte);
}

export function formData(formulaire) {
    return Object.fromEntries(new FormData(formulaire));
}

export function remplir(formulaire, valeurs) {
    for (const [nom, valeur] of Object.entries(valeurs || {})) {
        const champ = formulaire.elements.namedItem(nom);
        if (!champ) continue;
        if (champ.type === 'checkbox') champ.checked = Boolean(valeur);
        else champ.value = valeur;
    }
}

export function validerNombres(formulaire) {
    const erreurs = {};
    for (const champ of formulaire.querySelectorAll('[data-min]')) {
        const valeur = champ.value.trim();
        const { min, max } = champ.dataset;
        if (champ.closest('[hidden]')) continue;
        if (!decimal.test(valeur) || valeur.length > 32 || !Number.isSafeInteger(Number(valeur))) {
            erreurs[champ.name] = 'Saisissez un entier.';
        } else if (Number(valeur) < Number(min) || Number(valeur) > Number(max)) {
            erreurs[champ.name] = 'Saisissez un entier entre ' + nombre(min) + ' et ' + nombre(max) + '.';
        }
    }
    return erreurs;
}

export function presenterErreurs(formulaire, erreurs) {
    for (const cible of formulaire.querySelectorAll('[data-erreur]')) {
        const nom = cible.dataset.erreur;
        erreurChamp(formulaire.elements.namedItem(nom), cible, erreurs[nom] || '');
    }
}

export function lireCle(saisie, attendu) {
    const texte = saisie.trim();
    if (!texte) throw new Error('Saisissez une clé.');
    const type = decimal.test(texte) ? 'entier' : 'texte';
    if (attendu && type !== attendu) {
        throw new Error(attendu === 'entier' ? 'Saisissez une clé entière.' : 'Saisissez une clé textuelle.');
    }
    const valeur = type === 'entier' ? Number(texte) : texte;
    if (type === 'entier' && (texte.length > 32 || !Number.isSafeInteger(valeur))) {
        throw new Error('Saisissez un entier compris entre −9 007 199 254 740 991 et 9 007 199 254 740 991.');
    }
    return { valeur, type };
}

export function lireCles(saisie) {
    const cles = [];
    const vues = new Set();
    let type;
    for (const fragment of saisie.trim().split(/\r?\n|,/)) {
        if (!fragment.trim()) throw new Error('Saisissez des clés séparées par une virgule, sans emplacement vide.');
        const cle = lireCle(fragment);
        if (type && cle.type !== type) throw new Error('Utilisez des clés toutes entières ou toutes textuelles.');
        if (vues.has(cle.valeur)) throw new Error('La valeur ' + cle.valeur + ' existe déjà. Retirez le doublon.');
        type = cle.type;
        vues.add(cle.valeur);
        cles.push(cle.valeur);
    }
    return { cles, type };
}

export function comparerCles(a, b) {
    if (typeof a === 'number') return Math.sign(a - b);
    const gauche = Array.from(a);
    const droite = Array.from(b);
    for (let i = 0; i < Math.min(gauche.length, droite.length); i++) {
        const ecart = gauche[i].codePointAt(0) - droite[i].codePointAt(0);
        if (ecart) return Math.sign(ecart);
    }
    return Math.sign(gauche.length - droite.length);
}

export function chargerSession(page) {
    try {
        return JSON.parse(sessionStorage.getItem('indexation.' + page)) || {};
    } catch {
        return {};
    }
}

export function sauverSession(page, donnees) {
    try {
        sessionStorage.setItem('indexation.' + page, JSON.stringify(donnees));
        return true;
    } catch {
        return false;
    }
}

export async function appeler(url, corps) {
    const reponse = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(corps),
    });
    const contenu = await reponse.json().catch(() => ({}));
    if (!reponse.ok) throw new Error(contenu.erreur || 'Le calcul a échoué. Réessayez.');
    return contenu;
}

function modele(nom) {
    return id('modele-' + nom).content.firstElementChild.cloneNode(true);
}

export function badge(texte, ton = 'info') {
    const element = modele('badge');
    element.className = 'badge badge-' + ton;
    element.textContent = texte;
    return element;
}

export function dessinerBloc(bloc, capacite, options = {}) {
    const element = modele(options.noeud ? 'noeud' : 'bloc');
    const cles = bloc.entrees || bloc.cles;
    element.dataset.adresse = bloc.id;
    element.querySelector('.adresse').textContent = bloc.id;
    element.querySelector('.annotation').textContent = options.annotation || (cles.length + ' / ' + capacite);
    element.classList.toggle('plein', cles.length === capacite);
    element.classList.toggle('depassement', Boolean(options.depassement));
    const cases = element.querySelector('.cases');
    for (const entree of cles) {
        const index = Array.isArray(entree);
        const valeur = index ? entree[0] : entree;
        const texte = index ? valeur + ' → ' + entree[1] : valeur;
        const carre = creer('span', 'case', texte);
        carre.title = String(texte);
        if (valeur === options.inseree) carre.classList.add('inseree');
        cases.append(carre);
    }
    if (!cles.length) cases.append(creer('span', 'case case-vide', 'Vide'));
    return element;
}

function surligner(zone, trace) {
    if (!trace) return;
    const acces = new Set([...trace.chemin, ...trace.modifies]);
    requestAnimationFrame(() => requestAnimationFrame(() => {
        for (const bloc of zone.querySelectorAll('[data-adresse]')) {
            bloc.classList.toggle('acces', acces.has(bloc.dataset.adresse));
        }
    }));
}

function afficherTrace(trace) {
    id('journal').hidden = !trace;
    if (!trace) return;
    const ton = trace.reorganise ? 'avertissement' : trace.cas.includes('introuvable') ? 'info' : 'succes';
    id('cas').replaceChildren(badge(trace.cas, ton));
    id('lus').textContent = nombre(trace.lectures);
    id('ecrits').textContent = nombre(trace.ecritures);
    message(id('chemin'), trace.chemin.length ? 'Blocs consultés · ' + trace.chemin.join(' → ') : '');
    message(id('valeurs-intervalle'), trace.valeurs ? 'Clés trouvées · ' + (trace.valeurs.join(', ') || 'aucune') : '');
    const comparaison = trace.comparaison;
    message(id('comparaison-chargement'), comparaison
        ? 'Séparations · ' + comparaison.masse + ' en masse, ' + comparaison.unitaire + ' une à une'
        : '');
    id('etapes').replaceChildren(...trace.etapes.map((etape) => creer('li', '', etape)));
}

function afficherHistorique(historique) {
    id('historique-vide').hidden = Boolean(historique.length);
    const lignes = historique.map(({ action, cas, lectures, ecritures }) => {
        const ligne = creer('li');
        const description = creer('div');
        description.append(creer('strong', '', action), creer('p', 'texte-secondaire', cas));
        const cout = creer('span', 'historique-cout', nombre(lectures) + ' lus · ' + nombre(ecritures) + ' écrits');
        ligne.append(description, cout);
        return ligne;
    });
    id('historique').replaceChildren(...lignes);
}

const libelles = { rechercher: 'Rechercher', inserer: 'Insérer', supprimer: 'Supprimer' };

export function simulateur(configuration) {
    const atelier = id('atelier');
    const formulaire = id('construction');
    const champCle = id('cle-operation');
    const boutonsConstruction = Array.from(formulaire.querySelectorAll('button[type="submit"]'));
    const boutonsOperations = Array.from(id('actions-cles').querySelectorAll('button'));
    const page = atelier.dataset.page;
    const api = atelier.dataset.api;
    const defaut = formData(formulaire);
    let donnees = { historique: [], ...chargerSession(page) };
    let occupe = false;
    remplir(formulaire, donnees.formulaire);
    champCle.value = donnees.saisie || '';

    function sauvegarder() {
        donnees.formulaire = formData(formulaire);
        donnees.saisie = champCle.value;
        if (!sauverSession(page, donnees)) {
            id('annonce').textContent = 'Le stockage de la page est plein ou indisponible. Gardez cette page ouverte.';
        }
    }

    function verifierConstruction() {
        const valeurs = formData(formulaire);
        const erreurs = validerNombres(formulaire);
        let resultat;
        try {
            resultat = lireCles(valeurs.cles);
        } catch (erreur) {
            erreurs.cles = erreur.message;
        }
        Object.assign(erreurs, configuration.verifier?.(valeurs, resultat) || {});
        presenterErreurs(formulaire, erreurs);
        const raison = Object.values(erreurs)[0];
        message(id('raison-construction'), raison || '');
        for (const bouton of boutonsConstruction) {
            bouton.disabled = occupe || Boolean(raison);
            bouton.setAttribute('aria-describedby', 'raison-construction');
        }
        return !raison;
    }

    function verifierOperation() {
        const etat = donnees.etat;
        const saisie = champCle.value.trim();
        let cle, raison, doublon;
        if (etat && saisie) {
            try {
                cle = lireCle(saisie, etat.type_cle).valeur;
                raison = configuration.verifierCle?.(etat, cle);
                if (!raison && configuration.contient(etat, cle)) {
                    doublon = 'La valeur ' + cle + ' existe déjà. Saisissez une autre clé pour l’insérer.';
                }
            } catch (erreur) {
                raison = erreur.message;
            }
        }
        for (const bouton of boutonsOperations) {
            bouton.textContent = libelles[bouton.dataset.action] + (saisie ? ' ' + saisie : '');
            bouton.disabled = occupe || !etat || !saisie || Boolean(raison) || (bouton.dataset.action === 'inserer' && Boolean(doublon));
            bouton.setAttribute('aria-describedby', 'aide-operation erreur-cle-operation');
        }
        erreurChamp(champCle, id('erreur-cle-operation'), raison || '');
        const indication = doublon || 'Saisissez une clé, puis choisissez une opération.';
        message(id('aide-operation'), raison ? '' : indication);
        return raison ? undefined : cle;
    }

    function afficher() {
        const { etat, trace, avant, derniere } = donnees;
        id('attente').hidden = Boolean(etat);
        id('resultats').hidden = !etat;
        message(id('resume'), etat ? (avant ? 'Après l’opération · ' : '') + configuration.resume(etat) : '');
        if (etat) {
            const zone = id('structure');
            configuration.dessiner(zone, etat, derniere === 'inserer' ? donnees.inseree : undefined);
            surligner(zone, trace);
            afficherTrace(trace);
        }
        const comparaison = id('avant');
        if (comparaison) {
            comparaison.hidden = !avant;
            comparaison.open = Boolean(avant && derniere !== 'rechercher');
            if (avant) {
                configuration.dessiner(id('structure-avant'), avant);
                surligner(id('structure-avant'), trace);
            }
        }
        configuration.actualiser?.(donnees, occupe);
        afficherHistorique(donnees.historique);
        verifierOperation();
        verifierConstruction();
    }

    async function executer(action, corps, libelle, construction = false) {
        if (occupe) return;
        if (construction && donnees.etat && !window.confirm('Remplacer la structure actuelle par cette construction ?')) return;
        const erreur = id(construction ? 'erreur-construction' : 'erreur-operation');
        message(erreur);
        occupe = true;
        verifierOperation();
        verifierConstruction();
        configuration.actualiser?.(donnees, occupe);
        try {
            const precedent = donnees.etat;
            const contenu = construction ? corps : { ...corps, etat: precedent };
            const reponse = await appeler(api, { action, ...contenu });
            Object.assign(donnees, reponse, {
                avant: configuration.comparer && !construction ? precedent : null,
                derniere: action,
                inseree: action === 'inserer' ? lireCle(corps.cle).valeur : undefined,
            });
            const { cas, lectures, ecritures } = reponse.trace;
            donnees.historique.unshift({ action: libelle, cas, lectures, ecritures });
            id('annonce').textContent = cas + '. ' + nombre(lectures) + ' blocs lus, ' + nombre(ecritures) + ' blocs écrits.';
            sauvegarder();
        } catch (incident) {
            message(erreur, incident.message || 'Réessayez après avoir vérifié votre saisie.');
        } finally {
            occupe = false;
            afficher();
        }
    }

    formulaire.addEventListener('input', () => {
        message(id('erreur-construction'));
        verifierConstruction();
        sauvegarder();
    });
    formulaire.addEventListener('submit', (event) => {
        event.preventDefault();
        if (!verifierConstruction()) return;
        const action = event.submitter?.value || 'construire';
        executer(action, formData(formulaire), event.submitter?.textContent || boutonsConstruction[0].textContent, true);
    });
    champCle.addEventListener('input', () => {
        message(id('erreur-operation'));
        verifierOperation();
        sauvegarder();
    });
    for (const bouton of boutonsOperations) {
        bouton.addEventListener('click', () => {
            const cle = verifierOperation();
            if (cle !== undefined && !bouton.disabled) {
                executer(bouton.dataset.action, { cle: champCle.value.trim() }, bouton.textContent);
            }
        });
    }

    id('exemple').addEventListener('click', () => {
        if (occupe) return;
        if (JSON.stringify(formData(formulaire)) !== JSON.stringify(defaut) &&
            !window.confirm('Remplacer la saisie du panneau Données par un exemple ?')) return;
        remplir(formulaire, { ...defaut, ...configuration.exemple });
        message(id('erreur-construction'));
        verifierConstruction();
        sauvegarder();
    });
    id('reinitialiser').addEventListener('click', () => {
        if (occupe || !window.confirm('Effacer la structure, les opérations et la saisie de cette page ?')) return;
        donnees = { historique: [] };
        formulaire.reset();
        champCle.value = '';
        message(id('erreur-construction'));
        message(id('erreur-operation'));
        configuration.reinitialiser?.();
        afficher();
        sauvegarder();
    });

    afficher();
    return {
        executer, api,
        etat: () => donnees.etat,
        lire: (cle) => donnees[cle],
        memoriser(cle, valeur) {
            donnees[cle] = valeur;
            sauvegarder();
        },
    };
}

