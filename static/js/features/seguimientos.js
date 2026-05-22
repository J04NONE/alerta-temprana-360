(function (window) {
  function byId(id) {
    return document.getElementById(id);
  }

  function parseJsonScript(id) {
    var el = byId(id);
    if (!el) return null;
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return null;
    }
  }

  function formatDate(value) {
    if (!value) return "-";
    return new Date(value).toLocaleString("es-CO", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit"
    });
  }

  function labelTipo(tipo) {
    if (tipo === "llamada") return "Llamada al acudiente";
    if (tipo === "reunion") return "Reunion";
    if (tipo === "citacion") return "Citacion";
    return tipo || "-";
  }

  function escapeHtml(text) {
    if (!text) return "";
    var div = document.createElement("div");
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
  }

  function inferTipoFromTitle(title) {
    var value = (title || "").toLowerCase();
    if (value.indexOf("llamada") !== -1) return "llamada";
    if (value.indexOf("citacion") !== -1 || value.indexOf("citacion") !== -1) return "citacion";
    return "reunion";
  }

  function parseStoredContent(text) {
    var raw = text || "";
    if (raw.indexOf("TITULO:") === 0) {
      var lines = raw.split("\n");
      var first = lines.shift() || "";
      return {
        title: first.replace(/^TITULO:\s*/i, "").trim(),
        body: lines.join("\n").trim()
      };
    }
    return { title: "", body: raw };
  }

  function normalizeRole() {
    var payload = window.AT360.auth.getPayload();
    var nivel = payload && payload.nivel_acceso ? Number(payload.nivel_acceso) : 0;
    return nivel;
  }

  function createEntryRequest(alertaId, payload, tokenOverride) {
    var headers = { "Content-Type": "application/json" };
    if (tokenOverride) headers.Authorization = "Bearer " + tokenOverride;
    return window.AT360.api.request("/api/v1/alertas/" + alertaId + "/seguimientos/", {
      method: "POST",
      authRequired: !tokenOverride,
      retryOn401: false,
      headers: headers,
      body: JSON.stringify(payload)
    });
  }

  function createEntryWithRetry(alertaId, payload) {
    return createEntryRequest(alertaId, payload).then(function (res) {
      if (res.status !== 401) return res;
      return window.AT360.auth.refreshAccessToken().then(function (newAccess) {
        if (!newAccess) return res;
        return createEntryRequest(alertaId, payload, newAccess);
      });
    });
  }

  function renderTimeline(entries) {
    var list = byId("timelineList");
    if (!list) return;

    if (!entries || entries.length === 0) {
      list.innerHTML = '<li class="text-sm text-gray-500 border border-dashed border-gray-300 rounded-sm p-4">Aun no hay intervenciones registradas.</li>';
      return;
    }

    list.innerHTML = entries.map(function (entry) {
      var parsed = parseStoredContent(entry.observaciones);
      var title = parsed.title || labelTipo(entry.tipo_intervencion);
      var body = parsed.body || entry.observaciones || "";
      return '' +
        '<li class="border border-gray-200 rounded-sm p-4">' +
          '<div class="flex items-start justify-between gap-3">' +
            '<div>' +
              '<p class="text-sm font-semibold text-primary">' + escapeHtml(title) + '</p>' +
              '<p class="text-xs text-gray-500 mt-1">Actor ID: ' + entry.actor_id + ' | Timestamp servidor: ' + formatDate(entry.timestamp) + '</p>' +
            '</div>' +
            '<button type="button" class="immutable-attempt text-xs text-gray-500 underline hover:text-risk-high transition-colors">Intentar editar</button>' +
          '</div>' +
          '<p class="text-sm text-gray-700 mt-3 whitespace-pre-line">' + escapeHtml(body) + '</p>' +
        '</li>';
    }).join("");

    list.querySelectorAll(".immutable-attempt").forEach(function (btn) {
      btn.addEventListener("click", function () {
        window.AT360.ui.flash(
          "messageContainer",
          "Los registros de bitacora son inmutables. Anada una nueva entrada.",
          "error"
        );
      });
    });
  }

  function init(config) {
    var alerta = parseJsonScript(config.alertDataId) || {};
    var entries = parseJsonScript(config.entriesDataId) || [];
    var form = byId("seguimientoForm");
    var saveBtn = byId("saveBtn");
    var saveBtnText = byId("saveBtnText");
    var estadoBadge = byId("estadoBadge");

    renderTimeline(entries);

    var role = normalizeRole();
    var allowed = role === 2 || role === 3;

    if (!form) return;
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      window.AT360.ui.flash("messageContainer", null);

      if (!allowed) {
        window.AT360.ui.flash("messageContainer", "Debes iniciar sesion como Docente (N2) o Coordinador (N3) para guardar.", "warning");
        return;
      }

      var titulo = byId("tituloIntervencion").value.trim();
      var tipo = inferTipoFromTitle(titulo);
      var observaciones = byId("observaciones").value.trim();

      if (titulo.length < 5) {
        window.AT360.ui.flash("messageContainer", "Escriba un titulo de al menos 5 caracteres.", "warning");
        return;
      }
      if (observaciones.length < 10) {
        window.AT360.ui.flash("messageContainer", "La descripcion debe tener al menos 10 caracteres.", "warning");
        return;
      }

      saveBtn.disabled = true;
      saveBtnText.textContent = "Guardando...";

      createEntryWithRetry(config.alertaId, {
        tipo_intervencion: tipo,
        observaciones: "TITULO: " + titulo + "\n" + observaciones
      }).then(function (res) {
        saveBtn.disabled = false;
        saveBtnText.textContent = "Guardar entrada";

        if (res.ok && res.status === 201) {
          entries.unshift(res.data);
          renderTimeline(entries);
          form.reset();
          if (estadoBadge && alerta.estado === "activa") {
            alerta.estado = "en_seguimiento";
            estadoBadge.textContent = "en_seguimiento";
            estadoBadge.className = "inline-flex items-center px-3 py-1 rounded-sm text-xs font-semibold uppercase tracking-wider bg-blue-100 text-blue-700";
          }
          window.AT360.ui.flash("messageContainer", "Intervencion registrada correctamente.", "success");
          return;
        }

        if (res.status === 401) {
          window.AT360.ui.flash("messageContainer", "Tu sesion expiro. Inicia sesion nuevamente.", "error");
          setTimeout(function () { window.location.href = "/"; }, 1000);
          return;
        }
        if (res.status === 403) {
          window.AT360.ui.flash("messageContainer", "No tienes permisos para registrar seguimiento en esta alerta.", "error");
          return;
        }
        if (res.status === 404) {
          window.AT360.ui.flash("messageContainer", "La alerta ya no existe.", "error");
          return;
        }
        if (res.status === 400) {
          var msg = (res.data && (res.data.detail || res.data.observaciones || res.data.tipo_intervencion))
            ? (res.data.detail || "Datos invalidos para la intervencion.")
            : "Datos invalidos para la intervencion.";
          window.AT360.ui.flash("messageContainer", msg, "error");
          return;
        }
        if (res.status === 0) {
          window.AT360.ui.flash("messageContainer", "No se pudo conectar con el servidor. Verifique su conexion.", "error");
          return;
        }
        window.AT360.ui.flash("messageContainer", "Error al registrar seguimiento. Codigo: " + res.status, "error");
      });
    });
  }

  window.AT360 = window.AT360 || {};
  window.AT360.seguimientosPage = { init: init };
})(window);
