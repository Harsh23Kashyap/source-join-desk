(() => {
  const $ = (id) => document.getElementById(id);
  const names = {
    bm25: "BM25",
    entity_first: "Entity first",
    lexical_diversity: "Lexical diversity",
    linked_coverage: "Linked coverage",
  };
  const key = "source-join-desk:packet-v1";
  let overview = null,
    index = [],
    current = null,
    policy = "linked_coverage",
    budget = 5,
    step = 5,
    selected = [],
    note = "",
    shown = 20;
  let loadId = 0,
    requested = null,
    blocked = false,
    loadedStorage = false,
    pendingStorage = null,
    undo = null,
    routeTimer = null,
    motionTimer = null,
    motionStep = 0,
    observer = null;
  const cache = new Map(),
    drafts = new Map();
  const draftKey = () =>
    current ? `${current.question.id}|${policy}|${budget}` : null;
  function remember() {
    const id = draftKey();
    if (id) drafts.set(id, { selected: [...selected], note });
  }
  function restoreDraft() {
    const saved = drafts.get(draftKey());
    if (saved) {
      selected = [...saved.selected];
      note = saved.note;
    }
  }
  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  async function fetchJSON(path) {
    const r = await fetch(path);
    if (!r.ok) throw Error(`Evidence request failed (${r.status}).`);
    if (path.endsWith(".gz")) {
      if (!("DecompressionStream" in window))
        throw Error(
          "This browser cannot open compressed records. Use a current browser or the repository.",
        );
      return new Response(
        r.body.pipeThrough(new DecompressionStream("gzip")),
      ).json();
    }
    return r.json();
  }
  function caseData(id) {
    if (!cache.has(id))
      cache.set(
        id,
        fetchJSON(`data/cases/${encodeURIComponent(id)}.json.gz`).catch((e) => {
          cache.delete(id);
          throw e;
        }),
      );
    return cache.get(id);
  }
  function download(value, name, type = "application/json") {
    const body =
        typeof value === "string"
          ? value
          : JSON.stringify(value, null, 2) + "\n",
      url = URL.createObjectURL(new Blob([body], { type })),
      a = node("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function stopRoute() {
    clearTimeout(routeTimer);
    routeTimer = null;
    if ($("route-play")) $("route-play").textContent = "Play retrieval";
  }
  function stopMotion() {
    clearTimeout(motionTimer);
    motionTimer = null;
    document.querySelector(".opening-map")?.classList.remove("playing");
    if ($("play")) $("play").textContent = "Play path";
  }
  function nextMotion() {
    motionStep = (motionStep + 1) % 3;
    $("motion-caption").textContent = [
      "Two attached sources inside the full five-slot route.",
      "Slot 1 finds the named model card. Its frozen text contains a dataset link.",
      "Slot 3 retrieves the linked dataset. Both attached sources are now present.",
    ][motionStep];
  }
  function openDesk() {
    $("desk").open = true;
    $("case-browser").open = false;
    $("desk-heading").focus();
    $("desk-heading").scrollIntoView();
  }
  function activeRoute() {
    return current?.routes[policy].slice(0, budget) || [];
  }
  function allCandidates() {
    return current
      ? [
          ...new Set(
            Object.values(current.routes)
              .flat()
              .map((r) => r.id),
          ),
        ].sort()
      : [];
  }
  function storageWarning() {
    $("storage-status").textContent = blocked
      ? "Saved state was left untouched or storage is unavailable. Your current packet stays in this session and can be exported."
      : "";
  }
  function loadStorage() {
    if (loadedStorage) return;
    loadedStorage = true;
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return;
      const value = JSON.parse(raw);
      if (
        value.schema !== "source-join-local-v1" ||
        value.study_sha256 !== overview.study_sha256 ||
        !index.some((q) => q.id === value.question_id) ||
        !names[value.policy] ||
        ![1, 3, 5, 10].includes(value.budget) ||
        !Array.isArray(value.selected_ids) ||
        value.selected_ids.some((x) => typeof x !== "string") ||
        new Set(value.selected_ids).size !== value.selected_ids.length ||
        value.selected_ids.length > value.budget ||
        typeof value.note !== "string" ||
        value.note.length > 1600
      )
        throw Error("Stale or malformed packet");
      pendingStorage = value;
    } catch {
      blocked = true;
    }
  }
  function persist() {
    if (blocked) {
      storageWarning();
      return;
    }
    try {
      localStorage.setItem(
        key,
        JSON.stringify({
          schema: "source-join-local-v1",
          study_sha256: overview.study_sha256,
          question_id: current.question.id,
          policy,
          budget,
          selected_ids: selected,
          note,
        }),
      );
      $("storage-status").textContent = "Saved in this browser.";
    } catch {
      blocked = true;
      storageWarning();
    }
  }
  function chooseDefault() {
    selected = activeRoute().map((r) => r.id);
    note = "";
  }
  function renderCases() {
    const search = $("search").value.toLowerCase(),
      family = $("family").value,
      split = $("split").value;
    const matches = index.filter(
      (q) =>
        (family === "all" || q.family === family) &&
        (split === "all" || q.split === split) &&
        `${q.question} ${q.id}`.toLowerCase().includes(search),
    );
    $("case-count").textContent =
      `${matches.length} matching questions · showing ${Math.min(shown, matches.length)}.`;
    $("case-list").replaceChildren();
    for (const q of matches.slice(0, shown)) {
      const b = node("button");
      b.append(
        node(
          "small",
          `${q.family.replaceAll("_", " ")} · ${q.split} · ${q.id.slice(0, 10)}`,
        ),
        node("span", q.question),
      );
      b.onclick = () => {
        loadCase(q.id);
        $("case-browser").open = false;
      };
      $("case-list").append(b);
    }
    $("more").hidden = matches.length <= shown;
  }
  function openSource(id) {
    stopRoute();
    const card = current.cards.find((c) => c.id === id);
    if (!card) return;
    $("source-title").textContent = card.id;
    $("source-kind").textContent = `${card.kind} card · frozen snapshot`;
    $("source-excerpt").textContent = card.excerpt || "No preview text.";
    $("source-sha").textContent = `Full card SHA256: ${card.snapshot_sha256}`;
    $("source-link").href = card.href;
    $("source-link").textContent = "Open source repository (live version)";
    $("source-dialog").showModal();
  }
  function renderRoute() {
    if (!current) return;
    const route = activeRoute(),
      visible = route.slice(0, step),
      gold = new Set(current.question.bundle_ids),
      found = new Set(visible.map((r) => r.id));
    $("route-status").textContent =
      `${step} of ${budget} saved document slots shown.`;
    $("route-list").replaceChildren();
    for (const row of visible) {
      const li = node("li"),
        b = node("button", row.id);
      b.onclick = () => openSource(row.id);
      li.append(
        b,
        node("p", row.reason.replaceAll("_", " ")),
        node(
          "span",
          gold.has(row.id) ? "In attached bundle" : "Outside attached bundle",
          "state",
        ),
      );
      $("route-list").append(li);
    }
    if (!visible.length)
      $("route-list").append(
        node("li", "No source slots shown yet. Use Next source to replay."),
      );
    $("bundle-list").replaceChildren();
    for (const id of current.question.bundle_ids) {
      const li = node("li", undefined, found.has(id) ? "found" : "missing");
      li.append(
        node("div", id),
        node(
          "span",
          found.has(id) ? "Retrieved" : "Not retrieved yet",
          "state",
        ),
      );
      $("bundle-list").append(li);
    }
    const count = [...gold].filter((id) => found.has(id)).length;
    $("coverage").textContent =
      `${count} of ${gold.size} attached sources retrieved${count === gold.size ? " · complete bundle" : ""}.`;
    $("route-next").disabled = step >= budget;
  }
  function renderPacket() {
    if (!current) return;
    const gold = new Set(current.question.bundle_ids),
      count = selected.filter((id) => gold.has(id)).length;
    $("packet-status").textContent =
      `${selected.length} of ${budget} packet slots selected · ${count} of ${gold.size} attached sources. Personal review only.`;
    $("note").value = note;
    $("packet-candidates").replaceChildren();
    for (const [position, id] of allCandidates().entries()) {
      const label = node("label", undefined, "candidate"),
        input = node("input");
      input.type = "checkbox";
      input.id = `source-choice-${position}`;
      input.checked = selected.includes(id);
      input.disabled = !input.checked && selected.length >= budget;
      input.onchange = () => {
        if (input.checked) selected.push(id);
        else selected = selected.filter((x) => x !== id);
        renderPacket();
      };
      const text = node("span", id);
      text.append(
        node(
          "small",
          gold.has(id)
            ? "Attached source-bundle member"
            : "Other saved candidate",
        ),
      );
      label.append(input, text);
      $("packet-candidates").append(label);
    }
    $("export").disabled = false;
    $("markdown").disabled = false;
  }
  function render() {
    if (!current) return;
    $("question").textContent = current.question.question;
    $("case-meta").textContent =
      `${current.question.family.replaceAll("_", " ")} · ${current.question.split} · ${current.question.id}`;
    document
      .querySelectorAll("[data-policy]")
      .forEach((b) =>
        b.setAttribute("aria-pressed", String(b.dataset.policy === policy)),
      );
    document
      .querySelectorAll("[data-budget]")
      .forEach((b) =>
        b.setAttribute(
          "aria-pressed",
          String(Number(b.dataset.budget) === budget),
        ),
      );
    renderRoute();
    renderPacket();
    storageWarning();
    const u = new URL(location.href);
    u.searchParams.set("case", current.question.id);
    u.searchParams.set("policy", policy);
    u.searchParams.set("budget", String(budget));
    history.replaceState(null, "", u);
  }
  async function loadCase(id) {
    remember();
    const token = ++loadId;
    requested = id;
    stopRoute();
    current = null;
    $("load-status").textContent = "Loading saved route…";
    $("retry").hidden = true;
    ["export", "markdown", "save", "use-route", "clear"].forEach(
      (n) => ($(n).disabled = true),
    );
    $("note").disabled = true;
    try {
      if (!index.some((q) => q.id === id))
        throw Error("Unknown saved question. Choose another question.");
      const value = await caseData(id);
      if (token !== loadId) return;
      current = value;
      step = budget;
      chooseDefault();
      restoreDraft();
      if (pendingStorage?.question_id === id) {
        const allowed = new Set(allCandidates());
        if (pendingStorage.selected_ids.every((x) => allowed.has(x))) {
          policy = pendingStorage.policy;
          budget = pendingStorage.budget;
          step = budget;
          selected = pendingStorage.selected_ids;
          note = pendingStorage.note;
        } else blocked = true;
        pendingStorage = null;
      }
      render();
      $("load-status").textContent = "";
      ["save", "use-route", "clear"].forEach((n) => ($(n).disabled = false));
      $("note").disabled = false;
    } catch (e) {
      if (token !== loadId) return;
      $("load-status").textContent = e.message;
      $("retry").hidden = false;
    }
  }
  function packet() {
    if (!current) throw Error("Load saved evidence first.");
    const q = current.question,
      gold = new Set(q.bundle_ids),
      found = new Set(selected);
    return {
      schema: "source-join-packet-v1",
      study_sha256: overview.study_sha256,
      question_id: q.id,
      policy,
      budget,
      question: q.question,
      split: q.split,
      family: q.family,
      saved_route: activeRoute(),
      selected_ids: selected,
      attached_bundle_ids: q.bundle_ids,
      personal_note: note,
      audit: {
        complete_attached_bundle: [...gold].every((id) => found.has(id)),
        attached_source_recall:
          [...gold].filter((id) => found.has(id)).length / gold.size,
      },
      scope:
        "Personal selection from saved source-discovery candidates. Attached bundle recovery is not answer correctness or verified entailment.",
    };
  }
  function charts() {
    const values = [
      ["bm25", 64.93150684931507],
      ["entity_first", 71.5068493150685],
      ["lexical_diversity", 72.32876712328768],
      ["linked_coverage", 73.15068493150685],
    ];
    $("primary-chart").replaceChildren();
    for (const [id, value] of values) {
      const row = node("div", undefined, "bar-row"),
        track = node("div", undefined, "bar-track"),
        bar = node("div", undefined, "bar");
      bar.style.width = value + "%";
      track.append(bar);
      row.append(
        node("span", names[id]),
        track,
        node("strong", value.toFixed(2) + "%"),
      );
      $("primary-chart").append(row);
    }
    budgetChart();
  }
  function budgetChart() {
    if (!overview) return;
    const family = $("chart-family").value,
      rows = overview.summary.tables.filter((r) => r.family === family),
      table = node("table"),
      caption = node(
        "caption",
        "Secondary complete-bundle recovery on test questions",
      ),
      head = node("thead"),
      hr = node("tr");
    ["Policy", "1 slot", "3 slots", "5 slots", "10 slots"].forEach((t) => {
      const th = node("th", t);
      th.scope = "col";
      hr.append(th);
    });
    head.append(hr);
    const body = node("tbody");
    for (const id of Object.keys(names)) {
      const tr = node("tr"),
        th = node("th", names[id]);
      th.scope = "row";
      tr.append(th);
      for (const n of [1, 3, 5, 10]) {
        const value = rows.find((r) => r.policy === id && r.budget === n);
        tr.append(
          node(
            "td",
            value ? (value.complete * 100).toFixed(2) + "%" : "No data",
          ),
        );
      }
      body.append(tr);
    }
    table.append(caption, head, body);
    const region = node("div", undefined, "table-region");
    region.tabIndex = 0;
    region.setAttribute("role", "region");
    region.setAttribute("aria-label", "Secondary recovery by budget");
    region.append(table);
    $("budget-table").replaceChildren(region);
    const colors = ["var(--muted)", "var(--caution)", "var(--ink)", "var(--action)"];
    const budgets = [1, 3, 5, 10];
    function recoveryPlot(compact) {
      const ns = "http://www.w3.org/2000/svg";
      const svg = document.createElementNS(ns, "svg");
      const width = compact ? 280 : 700;
      const left = compact ? 44 : 65;
      const last = compact ? 259 : 635;
      const x = (index) => left + index * (last - left) / 3;
      svg.setAttribute("viewBox", `0 0 ${width} 310`);
      svg.setAttribute("class", compact ? "compact" : "wide");
      svg.setAttribute("role", "img");
      svg.setAttribute(
        "aria-label",
        `Complete-bundle recovery versus document budget for ${family.replaceAll("_", " ")}. Values in the following table.`,
      );
      function add(tag, attrs, text) {
        const element = document.createElementNS(ns, tag);
        for (const [key, value] of Object.entries(attrs))
          element.setAttribute(key, value);
        if (text !== undefined) element.textContent = text;
        svg.append(element);
      }
      Object.keys(names).forEach((id, i) => {
        const points = budgets.map((budget, j) => {
          const row = rows.find((r) => r.policy === id && r.budget === budget);
          return `${x(j)},${250 - (row?.complete || 0) * 200}`;
        });
        const attrs = { points: points.join(" "), fill: "none", stroke: colors[i], "stroke-width": "3" };
        if (i < 3) attrs["stroke-dasharray"] = ["3 5", "10 5", "2 4"][i];
        add("polyline", attrs);
      });
      budgets.forEach((budget, i) => {
        add("text", { x: x(i), y: 278, "text-anchor": "middle" }, compact ? String(budget) : `${budget} slots`);
      });
      if (compact)
        add("text", { x: (left + last) / 2, y: 303, "text-anchor": "middle" }, "Document slots");
      for (const n of [0, 50, 100])
        add("text", { x: 4, y: 255 - n * 2 }, `${n}%`);
      return svg;
    }
    const legend = node("ul", undefined, "chart-legend");
    Object.keys(names).forEach((id, i) => {
      const item = node("li"),
        mark = node("span");
      mark.setAttribute("aria-hidden", "true");
      mark.style.borderTopColor = colors[i];
      mark.style.borderTopStyle = ["dotted", "dashed", "double", "solid"][i];
      item.append(mark, node("span", names[id]));
      legend.append(item);
    });
    $("budget-chart").replaceChildren(recoveryPlot(false), recoveryPlot(true), legend);
  }
  function bind() {
    $("retry").onclick = () =>
      overview && requested ? loadCase(requested) : init();
    $("inspect").onclick = openDesk;
    document.querySelector(".skip").onclick = () => {
      $("desk").open = true;
    };
    ["search", "family", "split"].forEach(
      (id) =>
        ($(id).oninput = () => {
          shown = 20;
          renderCases();
        }),
    );
    $("more").onclick = () => {
      shown += 20;
      renderCases();
    };
    document.querySelectorAll("[data-policy]").forEach(
      (b) =>
        (b.onclick = () => {
          if (!current) return;
          stopRoute();
          remember();
          policy = b.dataset.policy;
          step = budget;
          chooseDefault();
          restoreDraft();
          render();
        }),
    );
    document.querySelectorAll("[data-budget]").forEach(
      (b) =>
        (b.onclick = () => {
          if (!current) return;
          stopRoute();
          remember();
          budget = Number(b.dataset.budget);
          step = budget;
          selected = selected.slice(0, budget);
          restoreDraft();
          render();
        }),
    );
    $("route-next").onclick = () => {
      stopRoute();
      step = Math.min(budget, step + 1);
      renderRoute();
    };
    $("route-reset").onclick = () => {
      stopRoute();
      step = 0;
      renderRoute();
    };
    $("route-play").onclick = () => {
      if (!current) return;
      if (routeTimer) {
        stopRoute();
        return;
      }
      if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
        step = Math.min(budget, step + 1);
        renderRoute();
        return;
      }
      if (step >= budget) step = 0;
      const advance = () => {
        step = Math.min(budget, step + 1);
        renderRoute();
        if (step < budget) {
          $("route-play").textContent = "Pause retrieval";
          routeTimer = setTimeout(advance, 800);
        } else stopRoute();
      };
      advance();
    };
    $("source-close").onclick = () => $("source-dialog").close();
    $("note").oninput = () => {
      note = $("note").value;
    };
    $("use-route").onclick = () => {
      chooseDefault();
      renderPacket();
    };
    $("save").onclick = () => {
      if (current) persist();
    };
    $("clear").onclick = () => {
      undo = { selected: [...selected], note };
      selected = [];
      note = "";
      $("undo").hidden = false;
      renderPacket();
    };
    $("undo").onclick = () => {
      if (!undo) return;
      selected = undo.selected;
      note = undo.note;
      undo = null;
      $("undo").hidden = true;
      renderPacket();
    };
    $("export").onclick = () => {
      try {
        download(packet(), "source-join-packet.json");
        $("packet-status").textContent =
          "Packet prepared for download. Verify it locally before replay.";
      } catch (e) {
        $("packet-status").textContent = e.message;
      }
    };
    $("markdown").onclick = () => {
      const p = packet();
      download(
        `# Personal source packet\n\n${p.question}\n\nPolicy: ${names[p.policy]}; budget: ${p.budget}\n\n${p.selected_ids.map((id) => "- " + id).join("\n")}\n\n${p.personal_note}\n\nStudy SHA256: ${p.study_sha256}\n\n${p.scope}\n`,
        "source-join-packet.md",
        "text/markdown",
      );
    };
    document.querySelectorAll("[data-copy]").forEach(
      (b) =>
        (b.onclick = async () => {
          try {
            await navigator.clipboard.writeText($(b.dataset.copy).textContent);
            b.textContent = "Copied";
          } catch {
            $("load-status").textContent =
              "Clipboard unavailable. Select and copy the command text.";
          }
        }),
    );
    $("chart-family").onchange = budgetChart;
    $("theme").onclick = () => {
      document.body.classList.toggle("dark");
      $("theme").textContent = document.body.classList.contains("dark")
        ? "Light theme"
        : "Dark theme";
    };
    $("text-size").onclick = () => {
      const old =
          Number(
            getComputedStyle(document.documentElement).getPropertyValue(
              "--font-scale",
            ),
          ) || 1,
        next = old >= 2.5 ? 1 : Math.min(2.5, old + 0.5);
      if (window.adjSize) window.adjSize(next - old);
      else document.documentElement.style.setProperty("--font-scale", next);
    };
    $("edit-open").onclick = () => {
      stopRoute();
      stopMotion();
      window.openEditor?.();
    };
    $("source-open").onclick = () => {
      stopRoute();
      stopMotion();
      window.openSourceEditor?.();
    };
    $("next-motion").onclick = () => {
      stopMotion();
      nextMotion();
    };
    $("reset-motion").onclick = () => {
      stopMotion();
      motionStep = 2;
      nextMotion();
    };
    $("play").onclick = () => {
      if (motionTimer) {
        stopMotion();
        return;
      }
      if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
        nextMotion();
        return;
      }
      document.querySelector(".opening-map").classList.add("playing");
      $("play").textContent = "Pause path";
      motionStep = 0;
      nextMotion();
      motionTimer = setTimeout(() => {
        nextMotion();
        motionTimer = setTimeout(stopMotion, 2400);
      }, 2400);
    };
    observer?.disconnect();
    observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) {
          if (entry.target.id === "route-list") stopRoute();
          else stopMotion();
        }
      }
    });
    observer.observe(document.querySelector(".opening-map"));
    observer.observe($("route-list"));
  }
  async function init() {
    bind();
    try {
      if (!overview)
        [overview, index] = await Promise.all([
          fetchJSON("data/overview.json"),
          fetchJSON("data/index.json.gz"),
        ]);
      loadStorage();
      charts();
      renderCases();
      const params = new URL(location.href).searchParams;
      if (names[params.get("policy")]) policy = params.get("policy");
      if ([1, 3, 5, 10].includes(Number(params.get("budget"))))
        budget = Number(params.get("budget"));
      const id =
        params.get("case") ||
        pendingStorage?.question_id ||
        overview.opening_id;
      await loadCase(id);
    } catch (e) {
      $("load-status").textContent = e.message;
      $("retry").hidden = false;
    }
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      stopMotion();
      stopRoute();
    }
  });
  document.addEventListener("ui-content-restored", () => {
    stopRoute();
    stopMotion();
    init();
  });
  init();
})();
