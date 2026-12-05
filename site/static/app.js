/* Catalogue filtering + table sorting. No dependencies, no framework. */
(() => {
  "use strict";

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  /* ---------------- filtering ---------------- */

  const grid = $("[data-catalogue]");
  if (grid) {
    const rows = $$("[data-entry]", grid);
    const chips = $$(".chip[data-group]");
    const search = $("[data-search]");
    const countEl = $("[data-count]");
    const emptyEl = $("[data-empty]");
    const total = rows.length;
    const active = new Map(); // group -> Set(values)

    const matches = (row, group, value) => {
      if (group === "all") return true;
      if (group === "search") return row.dataset.search.includes(value);
      const tags = (row.dataset.tags || "").split(" ");
      return tags.includes(`${group}:${value}`);
    };

    const rowPasses = (row, skipGroup = null) => {
      const q = (search?.value || "").trim().toLowerCase();
      if (q && !row.dataset.search.includes(q)) return false;
      for (const [group, values] of active) {
        if (group === skipGroup) continue;
        if (values.size === 0) continue;
        let ok = false;
        for (const v of values) if (matches(row, group, v)) { ok = true; break; }
        if (!ok) return false;
      }
      return true;
    };

    const chipCount = (chip) => {
      const group = chip.dataset.group, value = chip.dataset.value;
      return rows.filter((r) => rowPasses(r, group) && matches(r, group, value)).length;
    };

    const apply = () => {
      let shown = 0;
      for (const row of rows) {
        const ok = rowPasses(row);
        row.hidden = !ok;
        if (ok) shown++;
      }
      for (const chip of chips) {
        const set = active.get(chip.dataset.group);
        chip.setAttribute("aria-pressed", String(!!set && set.has(chip.dataset.value)));
        const n = chipCount(chip);
        const badge = chip.querySelector(".n");
        if (badge) badge.textContent = n;
      }
      if (countEl) countEl.textContent = `${shown} of ${total} configs`;
      if (emptyEl) emptyEl.hidden = shown !== 0;
    };

    for (const chip of chips) {
      chip.addEventListener("click", () => {
        const group = chip.dataset.group, value = chip.dataset.value;
        if (!active.has(group)) active.set(group, new Set());
        const set = active.get(group);
        set.has(value) ? set.delete(value) : set.add(value);
        apply();
      });
    }

    search?.addEventListener("input", apply);
    $("[data-clear]")?.addEventListener("click", () => {
      active.clear();
      if (search) search.value = "";
      apply();
    });

    apply();
  }

  /* ---------------- sorting ---------------- */

  for (const table of $$("table[data-sortable]")) {
    const body = table.tBodies[0];
    const heads = $$("th[data-sortby]", table);
    heads.forEach((th) => {
      th.addEventListener("click", () => {
        const col = th.cellIndex;
        const numeric = th.dataset.type === "number";
        const dir = th.dataset.sort === "desc" ? "asc" : "desc";
        heads.forEach((h) => h.removeAttribute("data-sort"));
        th.dataset.sort = dir;
        const rows = [...body.rows].filter((r) => !r.classList.contains("empty"));
        rows.sort((a, b) => {
          const av = a.cells[col].dataset.val ?? a.cells[col].textContent.trim();
          const bv = b.cells[col].dataset.val ?? b.cells[col].textContent.trim();
          if (numeric) {
            const an = parseFloat(av), bn = parseFloat(bv);
            const aN = Number.isFinite(an), bN = Number.isFinite(bn);
            if (!aN && !bN) return 0;
            if (!aN) return 1;          // entries without a number sink
            if (!bN) return -1;
            return dir === "asc" ? an - bn : bn - an;
          }
          return dir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
        });
        for (const r of rows) body.appendChild(r);
      });
    });
  }
})();
