/* Grille VGP Courtois, script statique conforme a la CSP du projet. */
(function () {
  "use strict";
  const config = document.getElementById("courtois-vgp-templates");
  const kind = document.getElementById("id_kind");
  const model = document.getElementById("id_template_code");
  const hidden = document.getElementById("id_checklist_data");
  const panel = document.getElementById("courtois-vgp-checklist");
  const list = document.getElementById("courtois-vgp-checklist-items");
  if (!config || !kind || !model || !hidden || !panel || !list) return;
  const templates = JSON.parse(config.textContent);
  let current = {};
  try { current = JSON.parse(hidden.value || "{}"); } catch (ignore) { current = {}; }
  if (!current || Array.isArray(current) || typeof current !== "object") current = {};

  const statuses = [
    ["NV", "NV - Non verifie"],
    ["S", "S - Satisfaisant"],
    ["NS", "NS - Non satisfaisant"],
    ["SO", "SO - Sans objet"],
    ["NA", "NA - Non applicable"]
  ];
  function updateHidden() {
    const data = {};
    list.querySelectorAll("[data-vgp-id]").forEach(function (row) {
      const id = row.dataset.vgpId;
      data[id] = {
        state: row.querySelector("select").value,
        note: row.querySelector("input").value.slice(0, 1000)
      };
    });
    hidden.value = JSON.stringify(data);
    current = data;
  }
  function render() {
    list.replaceChildren();
    const entry = kind.value === "vgp" ? templates[model.value] : null;
    panel.hidden = !entry;
    if (!entry) {
      hidden.value = "{}";
      current = {};
      return;
    }
    const header = document.createElement("h3");
    header.textContent = entry.title;
    header.className = "fs-6 mt-2";
    list.append(header);
    entry.items.forEach(function (item) {
      const id = item[0], title = item[1];
      const saved = current[id] || {};
      const row = document.createElement("div");
      row.className = "row g-2 align-items-center py-2 border-bottom";
      row.dataset.vgpId = id;
      const titleCol = document.createElement("div");
      titleCol.className = "col-lg-5";
      const fieldLabel = document.createElement("label");
      fieldLabel.className = "form-label mb-0";
      fieldLabel.textContent = title;
      titleCol.append(fieldLabel);
      const selectCol = document.createElement("div");
      selectCol.className = "col-lg-3";
      const select = document.createElement("select");
      select.className = "form-select";
      select.setAttribute("aria-label", title + " - resultat");
      statuses.forEach(function (status) {
        const opt = document.createElement("option");
        opt.value = status[0];opt.textContent = status[1];
        select.append(opt);
      });
      select.value = saved.state || "NV";
      selectCol.append(select);
      const noteCol = document.createElement("div");
      noteCol.className = "col-lg-4";
      const input = document.createElement("input");
      input.type = "text";
      input.className = "form-control";
      input.placeholder = "Observation / n° anomalie";
      input.maxLength = 1000;
      input.value = saved.note || "";
      noteCol.append(input);
      row.append(titleCol, selectCol, noteCol);
      list.append(row);
      select.addEventListener("change", updateHidden);
      input.addEventListener("input", updateHidden);
    });
    updateHidden();
  }
  model.addEventListener("change", function () { current = {}; render(); });
  kind.addEventListener("change", render);
  render();
})();