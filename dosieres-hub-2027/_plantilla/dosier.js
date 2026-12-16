/* Dosier Hub TD ecityclic — chapter nav with scroll-spy, calendar tabs, teacher initials. */
(function () {
    "use strict";

    function slugify(text) {
        return text
            .normalize("NFD").replace(/[̀-ͯ]/g, "")
            .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
    }

    function buildNav() {
        const list = document.querySelector("[data-nav]");
        if (!list) return;
        const links = [];
        document.querySelectorAll(".d-section").forEach(function (section) {
            const title = section.querySelector(".d-title");
            if (!title) return;
            if (!section.id) section.id = slugify(title.textContent);
            const li = document.createElement("li");
            const a = document.createElement("a");
            a.href = "#" + section.id;
            a.textContent = section.dataset.nav || title.textContent.trim();
            li.appendChild(a);
            list.appendChild(li);
            links.push({ section: section, link: a });
        });

        if (!("IntersectionObserver" in window)) return;
        const nav = list.closest(".d-nav");
        // Mobile chapter bar scrolls sideways; move only the bar, never the page.
        function revealInBar(link) {
            if (nav.scrollWidth <= nav.clientWidth) return;
            const left = link.offsetLeft - (nav.clientWidth - link.offsetWidth) / 2;
            nav.scrollTo({ left: Math.max(0, left), behavior: "smooth" });
        }
        function setCurrent(id) {
            links.forEach(function (item) {
                const isCurrent = item.section.id === id;
                item.link.setAttribute("aria-current", String(isCurrent));
                if (isCurrent) revealInBar(item.link);
            });
        }
        const observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) setCurrent(entry.target.id);
            });
        }, { rootMargin: "-20% 0px -70% 0px" });
        links.forEach(function (item) { observer.observe(item.section); });
    }

    function initTabs() {
        document.querySelectorAll("[data-tabs]").forEach(function (group) {
            const tabs = Array.from(group.querySelectorAll('[role="tab"]'));
            function select(tab) {
                tabs.forEach(function (t) {
                    const on = t === tab;
                    t.setAttribute("aria-selected", String(on));
                    t.tabIndex = on ? 0 : -1;
                    document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
                });
            }
            tabs.forEach(function (tab, i) {
                tab.addEventListener("click", function () { select(tab); });
                tab.addEventListener("keydown", function (e) {
                    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
                    const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
                    select(next);
                    next.focus();
                });
            });
            select(tabs[0]);
        });
    }

    function fillInitials() {
        document.querySelectorAll("div.d-teacher__photo:empty, div.d-portrait:empty").forEach(function (el) {
            const name = el.getAttribute("data-name") ||
                (el.parentElement.querySelector(".d-teacher__name") || {}).textContent;
            if (!name) return;
            const words = name.trim().split(/\s+/)
                .filter(function (w) { return /^[A-ZÀ-Ý]/.test(w); });
            // First name + last surname: "Miguel Ángel Larraga" -> "ML"
            el.textContent = words.length > 1
                ? words[0][0] + words[words.length - 1][0]
                : (words[0] || "").slice(0, 1);
        });
    }

    // Print pagination: glue each heading to its lead-in paragraphs inside a
    // .d-keep box. In print, the box reserves room for the start of the next
    // block (see dosier.css), so a heading never ends up alone at a page foot.
    // Room (print) the heading box reserves for the first unbreakable piece
    // of the block that follows: a card row, a module, a table... or 3 lines.
    function keepRoom(next) {
        if (next.matches(".d-teachers, .d-module, .d-modules, .d-timeline")) return "40mm";
        if (next.matches("h3, h4")) return "28mm";
        if (next.matches("ul, ol, .d-tags")) return "16mm";
        return "14mm";
    }

    // Blocks that never split in print: they join the heading box whole.
    const ATOMIC = ".d-table-wrap, [role='tabpanel'], .d-figure, .d-kv, .d-callout";
    // Short teacher grids and itineraries also travel whole: splitting them
    // leaves a lone card or step on the next page. Long ones may still break.
    const SHORT_GROUPS = { ".d-teachers": 4, ".d-timeline": 5, ".d-checks": 5 };

    function isAtomic(next) {
        if (next.matches(ATOMIC)) return true;
        return Object.keys(SHORT_GROUPS).some(function (selector) {
            return next.matches(selector) && next.children.length <= SHORT_GROUPS[selector];
        });
    }

    function keepHeadingsWithContent() {
        const headings = document.querySelectorAll(
            ".d-main .d-section:not(.d-letter) :is(h2.d-title, h3.d-subtitle)");
        headings.forEach(function (heading) {
            const parent = heading.parentElement;
            if (parent.classList.contains("d-keep")) return;
            const group = [heading];
            let next = heading.nextElementSibling;
            // A section title directly followed by a subtitle travels with it.
            if (next && next.matches("h3.d-subtitle")) {
                group.push(next);
                next = next.nextElementSibling;
            }
            let leads = 0;
            while (next && next.tagName === "P" && leads < 2 && next.nextElementSibling) {
                group.push(next);
                leads += 1;
                next = next.nextElementSibling;
            }
            // Tab groups: look inside. Tabs work by id, so moving the tab bar and
            // the first panel into the heading box keeps them working on screen.
            if (next && next.matches("[data-tabs]")) next = next.firstElementChild;
            // Tab bars are hidden in print; legends introduce the block after them.
            while (next && next.matches(".d-tabs, .d-legend")) {
                group.push(next);
                next = next.nextElementSibling;
            }
            if (!next) return; // nothing follows: no need to keep with next
            let room = keepRoom(next);
            if (isAtomic(next)) {
                group.push(next);
                room = "0mm";
            }
            const box = document.createElement("div");
            box.className = "d-keep";
            box.style.setProperty("--keep", room);
            parent.insertBefore(box, heading);
            group.forEach(function (el) { box.appendChild(el); });
        });
    }

    buildNav();
    initTabs();
    fillInitials();
    keepHeadingsWithContent();
})();
