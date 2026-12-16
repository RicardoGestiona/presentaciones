/* Catàleg del Hub 2027: filtre per producte (Gestiona, AVA, DRAG).
   Elecció única ("Tots" el buida). L'estat es desa a la URL (?producte=…) perquè es pugui compartir l'enllaç. */
(function () {
    "use strict";

    const bar = document.querySelector(".d-filter");
    if (!bar) return;
    const cards = Array.from(document.querySelectorAll(".d-course"));
    const chips = Array.from(bar.querySelectorAll(".d-filter__chip"));
    const count = bar.querySelector(".d-filter__count");
    const empty = document.querySelector(".d-filter__empty");
    let selected = "";

    function render() {
        let shown = 0;
        cards.forEach(function (card) {
            const visible = !selected || card.dataset.producte.split(" ").indexOf(selected) !== -1;
            card.hidden = !visible;
            if (visible) shown += 1;
        });
        chips.forEach(function (chip) {
            chip.setAttribute("aria-pressed", String(chip.dataset.value === selected));
        });
        count.textContent = shown === 1 ? "1 programa" : shown + " programes";
        empty.hidden = shown !== 0;
        history.replaceState(null, "", selected ? "?producte=" + encodeURIComponent(selected) : location.pathname);
    }

    chips.forEach(function (chip) {
        chip.addEventListener("click", function () {
            selected = chip.dataset.value;
            render();
        });
    });
    empty.querySelector(".d-filter__reset").addEventListener("click", function () {
        selected = "";
        render();
    });

    // Initial state from the URL, ignoring values that have no chip.
    const wanted = new URLSearchParams(location.search).get("producte") || "";
    selected = chips.some(function (c) { return c.dataset.value === wanted; }) ? wanted : "";
    bar.hidden = false;
    render();
})();
