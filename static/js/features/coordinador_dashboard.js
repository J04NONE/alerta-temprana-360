(function () {
  "use strict";

  var API = {
    dashboard: "/api/v1/dashboard/coordinador/",
  };

  var MODULO_LABELS = {
    "MOD-01": "Salud y bienestar",
    "MOD-02": "Seguridad f\u00edsica",
    "MOD-03": "Convivencia escolar",
    "MOD-04": "Rendimiento acad\u00e9mico",
    "MOD-05": "Asistencia y permanencia",
    "MOD-06": "Necesidades educativas",
  };

  var MODULO_ORDER = ["MOD-01", "MOD-02", "MOD-03", "MOD-04", "MOD-05", "MOD-06"];

  function getToken() { return AT360.auth.getAccessToken(); }

  function api(url, options) {
    return AT360.api.request(url, options);
  }

  function escapeHtml(str) {
    if (!str) return "";
    var d = document.createElement("div");
    d.appendChild(document.createTextNode(str));
    return d.innerHTML;
  }

  function mostrarError(msg) {
    document.getElementById("errorMessage").textContent = msg;
    document.getElementById("errorContainer").classList.remove("hidden");
  }

  function formatFecha(iso) {
    if (!iso) return "";
    var d = new Date(iso);
    var ahora = new Date();
    var diffMs = ahora - d;
    var diffH = Math.floor(diffMs / 3600000);
    if (diffH < 1) return "hace unos minutos";
    if (diffH < 24) return "hace " + diffH + "h";
    var diffD = Math.floor(diffH / 24);
    if (diffD === 1) return "ayer";
    if (diffD < 7) return "hace " + diffD + " d\u00edas";
    return d.toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit" });
  }

  function riesgoColor(r) {
    if (r === "critico") return "critico";
    if (r === "alto") return "alto";
    return "medio";
  }

  function estadoTag(estado) {
    if (estado === "activa") return "activa";
    if (estado === "en_seguimiento") return "seguimiento";
    return "";
  }

  function renderStats(estadisticas) {
    var bar = document.getElementById("statsBar");
    if (!estadisticas) return;
    bar.innerHTML =
      '<div class="stat-card stat-total"><div class="stat-value">' + estadisticas.total_estudiantes + '</div><div class="stat-label">Estudiantes</div></div>' +
      '<div class="stat-card stat-activas"><div class="stat-value">' + estadisticas.alertas_activas + '</div><div class="stat-label">Alertas activas</div></div>' +
      '<div class="stat-card stat-criticas"><div class="stat-value">' + estadisticas.criticas + '</div><div class="stat-label">Cr\u00edticas</div></div>' +
      '<div class="stat-card stat-escaladas"><div class="stat-value">' + estadisticas.escaladas_recientes + '</div><div class="stat-label">Escaladas (24h)</div></div>';
  }

  function renderModulos(alertasPorModulo) {
    var container = document.getElementById("modBars");
    var total = 0;
    MODULO_ORDER.forEach(function (m) {
      total += alertasPorModulo[m] || 0;
    });
    document.getElementById("badgeModulos").textContent = total;

    if (total === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">check_circle</span><p>Sin alertas activas</p></div>';
      return;
    }

    var maxVal = 0;
    MODULO_ORDER.forEach(function (m) { maxVal = Math.max(maxVal, alertasPorModulo[m] || 0); });

    var html = "";
    MODULO_ORDER.forEach(function (m) {
      var count = alertasPorModulo[m] || 0;
      var pct = maxVal > 0 ? (count / maxVal) * 100 : 0;
      var colorClass = count > 3 ? "critico" : count > 1 ? "alto" : "medio";
      var label = MODULO_LABELS[m] || m;
      html +=
        '<div class="mod-bar-row">' +
        '<span class="mod-bar-label" title="' + escapeHtml(m) + '">' + escapeHtml(m) + '</span>' +
        '<div class="mod-bar-track"><div class="mod-bar-fill ' + colorClass + '" style="width:' + pct + '%"></div></div>' +
        '<span class="mod-bar-count">' + count + '</span>' +
        '</div>';
    });
    container.innerHTML = html;
  }

  function renderLista(lista, containerId, badgeId, emptyMsg) {
    var container = document.getElementById(containerId);
    var badge = document.getElementById(badgeId);
    if (!lista || lista.length === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">inbox</span><p>' + escapeHtml(emptyMsg || "Sin datos") + '</p></div>';
      if (badge) badge.textContent = "0";
      return;
    }
    if (badge) badge.textContent = lista.length;

    var html = "";
    lista.forEach(function (item) {
      var rc = riesgoColor(item.nivel_riesgo);
      var et = estadoTag(item.estado);
      var nombre = item.nombre_estudiante ? escapeHtml(item.nombre_estudiante) : "#" + item.estudiante_id;
      var href = "/estudiantes/" + item.estudiante_id + "/";
      var alertaId = item.id || item.alerta_id;
      var moduloLabel = item.modulo_label || item.modulo;
      var time = formatFecha(item.timestamp || item.creado_en || item.escalado_en);
      var puedeAprobar = (item.estado === "activa" || item.estado === "en_seguimiento" || item.estado === "remitida") && alertaId;

      html +=
        '<div class="widget-item">' +
        '<a href="' + href + '" class="wi-main-link">' +
        '<span class="wi-indicator ' + rc + '"></span>' +
        '<div class="wi-body">' +
        '<div class="wi-title">' + nombre + '</div>' +
        '<div class="wi-meta">' +
        '<span>' + escapeHtml(moduloLabel) + '</span>';
      if (item.docente) {
        html += '<span>' + escapeHtml(item.docente) + '</span>';
      }
      if (et) {
        html += '<span class="wi-tag ' + et + '">' + escapeHtml(item.estado.replace("_", " ")) + '</span>';
      }
      html +=
        '</div></div>' +
        '</a>';
      if (puedeAprobar) {
        html +=
          '<a href="/alertas/' + alertaId + '/aprobar/" class="wi-approve-btn" title="Aprobar alerta">' +
          '<span class="material-symbols-outlined">verified</span>' +
          '</a>';
      }
      html +=
        '<span class="wi-time">' + time + '</span>' +
        '</div>';
    });
    container.innerHTML = html;
  }

  function renderRevocaciones(lista) {
    var container = document.getElementById("revocacionesList");
    var badge = document.getElementById("badgeRevocaciones");
    if (!lista || lista.length === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">verified_user</span><p>Sin revocaciones recientes</p></div>';
      if (badge) badge.textContent = "0";
      return;
    }
    if (badge) badge.textContent = lista.length;

    var html = "";
    lista.forEach(function (item) {
      var pnombre = escapeHtml(item.padre_nombre || "#" + item.padre_id);
      var enombre = escapeHtml(item.estudiante_nombre || "#" + item.estudiante_id);
      var razon = item.razon ? escapeHtml(item.razon) : "";
      var time = formatFecha(item.revocado_en);

      html +=
        '<div class="widget-item">' +
        '<span class="wi-indicator info"></span>' +
        '<div class="wi-body">' +
        '<div class="wi-title">' + pnombre + '</div>' +
        '<div class="wi-meta"><span>' + enombre + '</span></div>' +
        '<div class="wi-reason" title="' + razon + '">' + razon + '</div>' +
        '</div>' +
        '<span class="wi-time">' + time + '</span>' +
        '</div>';
    });
    container.innerHTML = html;
  }

  function render(data) {
    if (!data) {
      document.getElementById("contentContainer").classList.add("hidden");
      document.getElementById("emptyContainer").classList.remove("hidden");
      return;
    }

    document.getElementById("contentContainer").classList.remove("hidden");
    document.getElementById("emptyContainer").classList.add("hidden");

    renderStats(data.estadisticas);
    renderModulos(data.alertas_por_modulo);
    renderLista(data.alertas_recientes, "alertasList", "badgeAlertas", "Sin alertas recientes");
    renderLista(data.casos_escalados, "escaladosList", "badgeEscalados", "Sin casos escalados en las \u00faltimas 72h");
    renderLista(data.pendientes_revision, "pendientesList", "badgePendientes", "Sin pendientes de revisi\u00f3n");
    renderRevocaciones(data.revocaciones_recientes);
  }

  function cargarDashboard() {
    document.getElementById("loadingContainer").classList.remove("hidden");
    document.getElementById("errorContainer").classList.add("hidden");
    document.getElementById("emptyContainer").classList.add("hidden");
    document.getElementById("contentContainer").classList.add("hidden");

    api(API.dashboard, { method: "GET", authRequired: true })
      .then(function (res) {
        document.getElementById("loadingContainer").classList.add("hidden");
        if (res.ok && res.data) {
          render(res.data);
        } else {
          mostrarError("Error al cargar datos del dashboard.");
        }
      })
      .catch(function () {
        document.getElementById("loadingContainer").classList.add("hidden");
        mostrarError("No se pudo conectar con el servidor.");
      });
  }

  function buscarHistorial() {
    var input = document.getElementById("historialSearchInput").value.trim();
    if (!input) return;

    var id = parseInt(input, 10);
    if (!isNaN(id) && id > 0) {
      window.location.href = "/estudiantes/" + id + "/historial/";
    } else {
      window.location.href = "/estudiantes/?q=" + encodeURIComponent(input);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var token = getToken();
    if (!token) { window.location.href = "/"; return; }

    cargarDashboard();

    document.getElementById("retryBtn").addEventListener("click", cargarDashboard);
    document.getElementById("historialSearchBtn").addEventListener("click", buscarHistorial);
    document.getElementById("historialSearchInput").addEventListener("keydown", function (e) {
      if (e.key === "Enter") buscarHistorial();
    });
  });
})();
