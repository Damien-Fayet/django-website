// Image d'énoncé ou d'indice agrandie sur la page même, avec une croix pour fermer.
// Pincer ou toucher pour zoomer, glisser pour se déplacer (molette à la souris), Échap pour fermer.
// Sans JavaScript (ou sans <dialog>), le lien ouvre l'image dans un nouvel onglet comme avant.
(function () {
  "use strict";
  var LIENS = ".statement__figure, .statement__link, .hint__figure";
  var MAX = 5;      // grossissement maximal par rapport à l'image ajustée à l'écran
  var TOUCHE = 2.5; // grossissement donné par un simple toucher
  if (typeof document.createElement("dialog").showModal !== "function" || !window.PointerEvent) return;

  var fenetre, scene, image;
  var echelle = 1, x = 0, y = 0;
  var doigts = new Map(); // pointeurs posés sur la scène
  var depart = null;      // début d'un éventuel toucher simple

  function appliquer() {
    echelle = Math.min(MAX, Math.max(1, echelle));
    // L'image ne peut pas être poussée plus loin que ses bords.
    var maxX = Math.max(0, (image.offsetWidth * echelle - scene.clientWidth) / 2);
    var maxY = Math.max(0, (image.offsetHeight * echelle - scene.clientHeight) / 2);
    x = Math.min(maxX, Math.max(-maxX, x));
    y = Math.min(maxY, Math.max(-maxY, y));
    image.style.transform = "translate(" + x + "px, " + y + "px) scale(" + echelle + ")";
    scene.classList.toggle("est-zoomee", echelle > 1);
  }

  // Position par rapport au centre de la scène.
  function point(event) {
    var cadre = scene.getBoundingClientRect();
    return {x: event.clientX - cadre.left - cadre.width / 2, y: event.clientY - cadre.top - cadre.height / 2};
  }

  // Zoome en gardant sous le doigt (ou le curseur) le même endroit de l'image.
  function zoomer(nouvelle, centre) {
    nouvelle = Math.min(MAX, Math.max(1, nouvelle));
    x = centre.x - (centre.x - x) * nouvelle / echelle;
    y = centre.y - (centre.y - y) * nouvelle / echelle;
    echelle = nouvelle;
    appliquer();
  }

  function ecart() {
    var p = Array.from(doigts.values());
    return {
      distance: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y),
      milieu: {x: (p[0].x + p[1].x) / 2, y: (p[0].y + p[1].y) / 2}
    };
  }

  function poser(event) {
    if (event.button > 0) return;
    scene.setPointerCapture(event.pointerId);
    doigts.set(event.pointerId, point(event));
    depart = doigts.size === 1 ? {x: event.clientX, y: event.clientY, surImage: event.target === image} : null;
  }

  function bouger(event) {
    var avant = doigts.get(event.pointerId);
    if (!avant) return;
    var apres = point(event);
    if (depart && Math.hypot(event.clientX - depart.x, event.clientY - depart.y) > 8) depart = null;
    if (doigts.size === 1) {
      doigts.set(event.pointerId, apres);
      x += apres.x - avant.x;
      y += apres.y - avant.y;
      appliquer();
    } else if (doigts.size === 2) {
      var ancien = ecart();
      doigts.set(event.pointerId, apres);
      var nouveau = ecart();
      x += nouveau.milieu.x - ancien.milieu.x;
      y += nouveau.milieu.y - ancien.milieu.y;
      if (ancien.distance) zoomer(echelle * nouveau.distance / ancien.distance, nouveau.milieu);
    }
  }

  function lever(event) {
    if (!doigts.delete(event.pointerId)) return;
    if (event.type !== "pointerup" || !depart) return;
    // Toucher simple : zoom / retour sur l'image, fermeture à côté.
    var surImage = depart.surImage;
    depart = null;
    if (echelle > 1) { echelle = 1; appliquer(); }
    else if (surImage) zoomer(TOUCHE, point(event));
    else fenetre.close();
  }

  function creer() {
    fenetre = document.createElement("dialog");
    fenetre.className = "zoom";
    fenetre.setAttribute("aria-label", "Image agrandie");
    fenetre.innerHTML =
      '<div class="zoom__scene"><img class="zoom__image" alt="" draggable="false"></div>' +
      '<button type="button" class="zoom__fermer" aria-label="Fermer">' +
      '<svg viewBox="0 0 16 16" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" aria-hidden="true" focusable="false"><path d="M3 3l10 10M13 3L3 13"/></svg></button>';
    scene = fenetre.querySelector(".zoom__scene");
    image = fenetre.querySelector(".zoom__image");
    scene.addEventListener("pointerdown", poser);
    scene.addEventListener("pointermove", bouger);
    scene.addEventListener("pointerup", lever);
    scene.addEventListener("pointercancel", lever);
    scene.addEventListener("wheel", function (event) {
      event.preventDefault();
      zoomer(echelle * Math.exp(-event.deltaY / 300), point(event));
    }, {passive: false});
    fenetre.querySelector(".zoom__fermer").addEventListener("click", function () { fenetre.close(); });
    document.body.appendChild(fenetre);
  }

  document.addEventListener("click", function (event) {
    var lien = event.target.closest(LIENS);
    // Clic avec Ctrl / Maj / Cmd : le navigateur garde son comportement (nouvel onglet).
    if (!lien || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    if (!fenetre) creer();
    var vignette = lien.querySelector("img");
    image.src = lien.href;
    image.alt = (vignette && vignette.alt) || "Image agrandie";
    echelle = 1; x = 0; y = 0;
    doigts.clear();
    image.style.transform = "";
    scene.classList.remove("est-zoomee");
    fenetre.showModal();
  });
})();
