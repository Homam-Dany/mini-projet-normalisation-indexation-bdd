const coque = document.querySelector(".coque");
const modeleCadre = document.querySelector("#cadre-application");
const etat = document.querySelector("#etat");
const chargement = document.querySelector("#chargement");
const indisponible = document.querySelector("#indisponible");
const annonce = document.querySelector("#annonce");
const intervalle = 4000;

let cadre;
let cadreCharge = false;
let disponible;

function actualiserAffichage() {
    const afficherCadre = disponible && cadreCharge;
    const cadreAvaitFocus = cadre && document.activeElement === cadre;
    const etatAvaitFocus = document.activeElement === etat;
    if (cadre) cadre.hidden = !afficherCadre;
    etat.hidden = afficherCadre;
    chargement.hidden = disponible === false || afficherCadre;
    indisponible.hidden = disponible !== false;

    if (!afficherCadre && cadreAvaitFocus) etat.focus();
    if (afficherCadre && etatAvaitFocus) cadre.focus();

    if (afficherCadre) annonce.textContent = "L’application est disponible.";
    else if (!disponible) annonce.textContent = indisponible.textContent;
    else annonce.textContent = chargement.textContent;
}

function monterCadre() {
    cadre = modeleCadre.content.firstElementChild.cloneNode(true);
    cadre.hidden = true;
    cadre.addEventListener("load", () => {
        cadreCharge = true;
        actualiserAffichage();
    }, { once: true });
    coque.append(cadre);
}

async function lApplicationRepond() {
    try {
        const reponse = await fetch(coque.dataset.disponibilite, { cache: "no-store" });
        return reponse.status === 204;
    } catch {
        return false;
    }
}

async function verifierDisponibilite() {
    const repond = await lApplicationRepond();
    if (repond !== disponible) {
        disponible = repond;
        if (disponible && !cadre) monterCadre();
        actualiserAffichage();
    }
    window.setTimeout(verifierDisponibilite, intervalle);
}

chargement.hidden = false;
verifierDisponibilite();
