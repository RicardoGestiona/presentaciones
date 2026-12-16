/* Catàleg del Hub 2027: filtres per perfil i per producte.
   Cada grup és d'elecció única ("Tots" el buida); els dos grups es combinen (i).
   L'estat es desa a la URL (?perfil=…&producte=…) perquè es pugui compartir l'enllaç. */
(function () {
    "use strict";

    const bar = document.querySelector(".d-filter");
    if (!bar) return;
    const cards = Array.from(document.querySelectorAll(".d-course"));
    const chips = Array.from(bar.querySelectorAll(".d-filter__chip"));
    const count = bar.querySelector(".d-filter__count");
    const empty = document.querySelector(".d-filter__empty");
    const state = { perfil: "", producte: "" };

    function matches(card) {
        return Object.keys(state).every(function (key) {
            const wanted = state[key];
            return !wanted || card.dataset[key].split(" ").indexOf(wanted) !== -1;
        });
    }

    function render() {
        let shown = 0;
        cards.forEach(function (card) {
            const visible = matches(card);
            card.hidden = !visible;
            if (visible) shown += 1;
        });
        chips.forEach(function (chip) {
            chip.setAttribute("aria-pressed", String(state[chip.dataset.filter] === chip.dataset.value));
        });
        count.textContent = shown === 1 ? "1 programa" : shown + " programes";
        empty.hidden = shown !== 0;

        const params = new URLSearchParams();
        Object.keys(state).forEach(function (key) { if (state[key]) params.set(key, state[key]); });
        const query = params.toString();
        history.replaceState(null, "", query ? "?" + query : location.pathname);
    }

    chips.forEach(function (chip) {
        chip.addEventListener("click", function () {
            state[chip.dataset.filter] = chip.dataset.value;
            render();
        });
    });
    empty.querySelector(".d-filter__reset").addEventListener("click", function () {
        state.perfil = "";
        state.producte = "";
        render();
    });

    // Initial state from the URL, ignoring values that have no chip.
    const params = new URLSearchParams(location.search);
    Object.keys(state).forEach(function (key) {
        const value = params.get(key) || "";
        const known = chips.some(function (c) { return c.dataset.filter === key && c.dataset.value === value; });
        state[key] = known ? value : "";
    });
    bar.hidden = false;
    render();
})();
