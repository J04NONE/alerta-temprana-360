(function (window) {
  function byId(id) {
    return document.getElementById(id);
  }

  function parseJsonScript(id) {
    var el = byId(id);
    if (!el) return [];
    try {
      return JSON.parse(el.textContent || "[]");
    } catch (e) {
      return [];
    }
  }

  function escapeHtml(text) {
    if (text == null) return "";
    var div = document.createElement("div");
    div.appendChild(document.createTextNode(String(text)));
    return div.innerHTML;
  }

  function fmtDate(value) {
    if (!value) return "-";
    return new Date(value).toLocaleString("es-CO", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit"
    });
  }

  function badgeEstado(row) {
    if (row.activo) {
      return '<span class="inline-flex items-center px-2 py-1 rounded-sm text-xs font-semibold bg-emerald-100 text-emerald-700">Activo</span>';
    }
    return '<span class="inline-flex items-center px-2 py-1 rounded-sm text-xs font-semibold bg-gray-200 text-gray-700">Revocado</span>';
  }

  function renderRows(rows) {
    var body = byId("linksTableBody");
    if (!body) return;
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="7" class="px-5 py-6 text-sm text-gray-500">No hay vinculos para esa busqueda.</td></tr>';
      return;
    }
    body.innerHTML = rows.map(function (row) {
      var action = row.activo
        ? '<button type="button" class="revoke-btn h-9 px-3 rounded-sm text-xs font-semibold border border-red-700 shadow-sm hover:opacity-90 transition-opacity" style="background:#dc2626;color:#fff;" data-padre-id="' + row.padre_id + '">Revocar</button>'
        : '<button type="button" class="h-9 px-3 rounded-sm text-xs font-semibold border border-gray-300 text-gray-400 bg-gray-100 cursor-not-allowed" disabled>Revocado</button>';
      return '' +
        '<tr data-row-parent="' + row.padre_id + '" class="align-top">' +
          '<td class="px-5 py-3 font-medium text-gray-900">' + escapeHtml(row.padre_nombre) + '</td>' +
          '<td class="px-5 py-3 text-gray-700">' + escapeHtml(row.padre_correo || "-") + '</td>' +
          '<td class="px-5 py-3 text-gray-700">' + escapeHtml(row.estudiante_id) + '</td>' +
          '<td class="px-5 py-3 text-gray-700">' + escapeHtml(row.sede_id || "-") + '</td>' +
          '<td class="px-5 py-3 text-gray-700">' + fmtDate(row.vinculado_en) + '</td>' +
          '<td class="px-5 py-3">' + badgeEstado(row) + '</td>' +
          '<td class="px-5 py-3 text-right">' + action + '</td>' +
        '</tr>';
    }).join("");
  }

  function postRevoke(padreId, reason, tokenOverride) {
    var headers = { "Content-Type": "application/json" };
    if (tokenOverride) headers.Authorization = "Bearer " + tokenOverride;
    return window.AT360.api.request("/api/v1/vinculos/revocar/" + padreId + "/", {
      method: "POST",
      authRequired: !tokenOverride,
      headers: headers,
      body: JSON.stringify({ razon: reason })
    });
  }

  function postRevokeWithRetry(padreId, reason) {
    return postRevoke(padreId, reason).then(function (res) {
      if (res.status !== 401) return res;
      return window.AT360.auth.refreshAccessToken().then(function (token) {
        if (!token) return res;
        return postRevoke(padreId, reason, token);
      });
    });
  }

  function init(config) {
    var rows = parseJsonScript(config.dataId);
    var filteredRows = rows.slice();
    var overlay = byId("confirmOverlay");
    var cancelBtn = byId("cancelRevokeBtn");
    var confirmBtn = byId("confirmRevokeBtn");
    var reasonInput = byId("revokeReason");
    var searchInput = byId("parentSearchInput");
    var selected = null;

    if (overlay && overlay.parentElement !== document.body) {
      document.body.appendChild(overlay);
    }

    renderRows(filteredRows);

    function closeOverlay() {
      overlay.style.display = "none";
      overlay.style.pointerEvents = "none";
      overlay.classList.add("hidden");
      reasonInput.value = "";
      selected = null;
      document.body.style.overflow = "";
    }

    function openOverlay(row) {
      selected = row;
      byId("confirmParentName").textContent = row.padre_nombre || "-";
      byId("confirmParentEmail").textContent = row.padre_correo || "-";
      byId("confirmStudentId").textContent = row.estudiante_id || "-";
      overlay.classList.remove("hidden");
      overlay.style.position = "fixed";
      overlay.style.left = "0";
      overlay.style.top = "0";
      overlay.style.right = "0";
      overlay.style.bottom = "0";
      overlay.style.width = "100vw";
      overlay.style.height = "100vh";
      overlay.style.alignItems = "center";
      overlay.style.justifyContent = "center";
      overlay.style.padding = "16px";
      overlay.style.background = "rgba(0,0,0,.45)";
      overlay.style.zIndex = "9999";
      overlay.style.display = "flex";
      overlay.style.pointerEvents = "auto";
      reasonInput.focus();
      document.body.style.overflow = "hidden";
    }

    byId("linksTableBody").addEventListener("click", function (event) {
      var btn = event.target.closest(".revoke-btn");
      if (!btn) return;
      var padreId = Number(btn.getAttribute("data-padre-id"));
      var row = filteredRows.find(function (r) { return Number(r.padre_id) === padreId; });
      if (!row) return;
      openOverlay(row);
    });

    cancelBtn.addEventListener("click", closeOverlay);
    overlay.addEventListener("click", function (event) {
      if (event.target === overlay) closeOverlay();
    });

    confirmBtn.addEventListener("click", function () {
      if (!selected) return;
      var reason = (reasonInput.value || "").trim();
      if (reason.length < 20) {
        window.AT360.ui.flash("messageContainer", "La razon debe tener al menos 20 caracteres.", "warning");
        return;
      }

      setConfirmBusy(true);
      var releaseGuardId = window.setTimeout(function () {
        setConfirmBusy(false);
        window.AT360.ui.flash(
          "messageContainer",
          "La revocacion esta tardando demasiado. Verifique la conexion e intente de nuevo.",
          "warning"
        );
      }, 20000);

      postRevokeWithRetry(selected.padre_id, reason).then(function (res) {
        resetConfirmAfterTimeout(releaseGuardId);

        if (res.ok && res.status === 200) {
          selected.activo = false;
          selected.revocado_en = new Date().toISOString();
          selected.razon_revocacion = reason;
          var parentRowIdx = rows.findIndex(function (r) { return Number(r.padre_id) === selected.padre_id; });
          if (parentRowIdx !== -1) {
            rows[parentRowIdx].activo = false;
            rows[parentRowIdx].revocado_en = selected.revocado_en;
            rows[parentRowIdx].razon_revocacion = reason;
          }
          renderRows(filteredRows);
          closeOverlay();
          window.AT360.ui.flash("messageContainer", "Acceso revocado correctamente.", "success");
          return;
        }

        if (res.status === 401) {
          window.AT360.ui.flash("messageContainer", "Tu sesion expiro. Inicia sesion nuevamente.", "error");
          setTimeout(function () { window.location.href = "/"; }, 1200);
          return;
        }
        if (res.status === 403) {
          window.AT360.ui.flash("messageContainer", "Solo Coordinador (N3+) puede revocar accesos.", "error");
          return;
        }
        if (res.status === 404) {
          var msg404 = res.data && res.data.detail ? res.data.detail : "No existe vinculo activo para ese padre.";
          window.AT360.ui.flash("messageContainer", msg404, "error");
          return;
        }
        if (res.status === 400) {
          var msg400 = res.data && (res.data.detail || res.data.razon) ? (res.data.detail || "Razon invalida.") : "Solicitud invalida.";
          window.AT360.ui.flash("messageContainer", msg400, "error");
          return;
        }
        if (res.status === 0) {
          window.AT360.ui.flash("messageContainer", "No se pudo conectar con el servidor.", "error");
          return;
        }
        window.AT360.ui.flash("messageContainer", "Error al revocar. Codigo: " + res.status, "error");
      }).catch(function () {
        resetConfirmAfterTimeout(releaseGuardId);
        window.AT360.ui.flash("messageContainer", "No se pudo completar la revocacion. Intente nuevamente.", "error");
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        var q = (searchInput.value || "").trim().toLowerCase();
        if (!q) {
          filteredRows = rows.slice();
          renderRows(filteredRows);
          return;
        }
        filteredRows = rows.filter(function (row) {
          var haystack = [
            row.padre_nombre || "",
            row.padre_correo || "",
            String(row.padre_id || ""),
            String(row.estudiante_id || "")
          ].join(" ").toLowerCase();
          return haystack.indexOf(q) !== -1;
        });
        renderRows(filteredRows);
      });
    }

    function setConfirmBusy(isBusy) {
      confirmBtn.disabled = isBusy;
      confirmBtn.textContent = isBusy ? "Revocando..." : "Revocar acceso ahora";
    }

    function resetConfirmAfterTimeout(timeoutId) {
      if (timeoutId) window.clearTimeout(timeoutId);
      setConfirmBusy(false);
    }
  }

  window.AT360 = window.AT360 || {};
  window.AT360.parentLinksPage = { init: init };
})(window);
