(function () {
  "use strict";

  var API = {
    dashboard: "/api/v1/dashboard/admin/",
  };

  var LOG_DOTS = {
    "DOCENTE_CREADO": "docente",
    "ALERTA_ESCALADA": "alerta",
    "PADRE_VINCULADO": "vinculo",
    "PADRE_ACCESO_REVOCADO": "alerta",
    "RF-01_LOGIN": "default",
    "RF-01_ACTUALIZACION": "default",
    "HISTORIAL_CONSULTADO": "default",
  };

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
    if (diffH < 1) return "ahora";
    if (diffH < 24) return "hace " + diffH + "h";
    var diffD = Math.floor(diffH / 24);
    if (diffD === 1) return "ayer";
    if (diffD < 7) return "hace " + diffD + " d\u00edas";
    return d.toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit" });
  }

  function renderStats(totales) {
    var bar = document.getElementById("statsBar");
    if (!totales) return;
    var totalAlerts = 0;
    if (totales.alertas_por_estado) {
      for (var k in totales.alertas_por_estado) {
        totalAlerts += totales.alertas_por_estado[k];
      }
    }
    var docenteCount = totales.por_rol && totales.por_rol.Docente ? totales.por_rol.Docente : 0;
    bar.innerHTML =
      '<div class="stat-card"><div class="stat-value">' + totales.total_usuarios + '</div><div class="stat-label">Usuarios totales</div></div>' +
      '<div class="stat-card"><div class="stat-value">' + docenteCount + '</div><div class="stat-label">Docentes</div></div>' +
      '<div class="stat-card"><div class="stat-value">' + totalAlerts + '</div><div class="stat-label">Alertas totales</div></div>' +
      '<div class="stat-card"><div class="stat-value">' + Object.keys(totales.por_rol || {}).length + '</div><div class="stat-label">Roles activos</div></div>';
  }

  function renderSedes(sedes) {
    var container = document.getElementById("sedesBody");
    var badge = document.getElementById("badgeSedes");
    if (!sedes || sedes.length === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">domain</span><p>Sin sedes registradas</p></div>';
      if (badge) badge.textContent = "0";
      return;
    }
    if (badge) badge.textContent = sedes.length;

    var html =
      '<table class="sede-table">' +
      '<thead><tr>' +
      '<th>Sede</th><th>Docentes</th><th>Estudiantes</th><th>Padres</th><th>Coord.</th><th>Actividad</th>' +
      '</tr></thead><tbody>';

    sedes.forEach(function (s) {
      var docs = s.docente || 0;
      var ests = s.estudiante || 0;
      var pads = s.padre || 0;
      var coords = s.coordinador || 0;
      var lastAct = formatFecha(s.ultima_actividad) || "---";
      html +=
        '<tr>' +
        '<td>' + escapeHtml(s.nombre || "Sede #" + s.sede_id) + '</td>' +
        '<td class="count-cell">' + docs + '</td>' +
        '<td class="count-cell">' + ests + '</td>' +
        '<td class="count-cell">' + pads + '</td>' +
        '<td class="count-cell">' + coords + '</td>' +
        '<td>' + lastAct + '</td>' +
        '</tr>';
    });
    html += '</tbody></table>';
    container.innerHTML = html;
  }

  function renderLogs(logs) {
    var container = document.getElementById("logsList");
    var badge = document.getElementById("badgeLogs");
    if (!logs || logs.length === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">list_alt</span><p>Sin logs de auditor\u00eda</p></div>';
      if (badge) badge.textContent = "0";
      return;
    }
    if (badge) badge.textContent = logs.length;

    var html = "";
    logs.forEach(function (log) {
      var dotClass = LOG_DOTS[log.evento] || "default";
      var time = formatFecha(log.timestamp);
      html +=
        '<div class="log-item">' +
        '<span class="log-dot ' + dotClass + '"></span>' +
        '<div class="log-body">' +
        '<div class="log-event">' + escapeHtml(log.evento) + '</div>' +
        '<div class="log-actor"><span class="log-correo">' + escapeHtml(log.actor_correo) + '</span></div>' +
        '</div>' +
        '<span class="log-time">' + time + '</span>' +
        '</div>';
    });
    container.innerHTML = html;
  }

  function renderSistema(estado) {
    var container = document.getElementById("sistemaBody");
    if (!estado) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">monitoring</span><p>Sin datos del sistema</p></div>';
      return;
    }
    var alertasVal = estado.alertas_activas_global || 0;
    var escalamientos = estado.escalamientos_ultimas_24h || 0;
    var cargaMasiva = estado.total_importaciones_carga_masiva || 0;
    var delta = estado.total_importaciones_delta || 0;

    container.innerHTML =
      '<div class="sys-metric sys-ok"><div class="sys-value">' + alertasVal + '</div><div class="sys-label">Alertas activas</div></div>' +
      '<div class="sys-metric ' + (escalamientos > 0 ? 'sys-warn' : 'sys-ok') + '"><div class="sys-value">' + escalamientos + '</div><div class="sys-label">Escalamientos (24h)</div></div>' +
      '<div class="sys-metric sys-ok"><div class="sys-value">' + cargaMasiva + ' / ' + delta + '</div><div class="sys-label">Importaciones CM / Delta</div></div>' +
      '<div class="sys-metric sys-ok"><div class="sys-value">OK</div><div class="sys-label">Conexi&oacute;n BD</div></div>';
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
        '<div class="rev-item">' +
        '<span class="rev-indicator"></span>' +
        '<div class="rev-body">' +
        '<div class="rev-title">' + pnombre + '</div>' +
        '<div class="rev-meta">' + enombre + '</div>' +
        '<div class="rev-razon" title="' + razon + '">' + razon + '</div>' +
        '</div>' +
        '<span class="rev-time">' + time + '</span>' +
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

    renderStats(data.totales_globales);
    renderSedes(data.usuarios_por_sede);
    renderLogs(data.logs_auditoria);
    renderSistema(data.estado_sistema);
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

  document.addEventListener("DOMContentLoaded", function () {
    var token = getToken();
    if (!token) { window.location.href = "/"; return; }

    cargarDashboard();

    document.getElementById("retryBtn").addEventListener("click", cargarDashboard);
  });
})();
