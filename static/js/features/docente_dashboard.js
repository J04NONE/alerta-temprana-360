(function () {
  "use strict";

  var API = {
    dashboard: "/api/v1/dashboard/docente/",
  };

  var MODULO_LABELS = {
    "MOD-01": "Salud y bienestar",
    "MOD-02": "Seguridad f\u00edsica",
    "MOD-03": "Convivencia escolar",
    "MOD-04": "Rendimiento acad\u00e9mico",
    "MOD-05": "Asistencia y permanencia",
    "MOD-06": "Necesidades educativas",
  };

  var QUICK_ACTIONS = [
    { icon: "add_alert", label: "Registrar alerta", href: "/alertas/registrar/" },
    { icon: "school", label: "Mis cursos", href: "/grupo/" },
    { icon: "history", label: "Seguimientos", href: "/alertas/1/seguimientos/" },
    { icon: "swap_horiz", label: "Traspaso", href: "/traspaso/" },
    { icon: "group", label: "Estudiantes", href: "/estudiantes/" },
  ];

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
      '<div class="stat-card stat-pendientes"><div class="stat-value">' + estadisticas.pendientes_confirmacion + '</div><div class="stat-label">Pendientes confirmaci\u00f3n</div></div>' +
      '<div class="stat-card stat-activas"><div class="stat-value">' + estadisticas.alertas_activas + '</div><div class="stat-label">Alertas activas</div></div>' +
      '<div class="stat-card stat-criticas"><div class="stat-value">' + estadisticas.criticas + '</div><div class="stat-label">Cr\u00edticas</div></div>';
  }

  function renderSemaforo(semaforo) {
    var container = document.getElementById("semaforoContainer");
    var badge = document.getElementById("badgeSemaforo");
    if (!semaforo) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">inbox</span><p>Sin datos de grupo</p></div>';
      if (badge) badge.textContent = "0";
      return;
    }

    var total = (semaforo.verde || 0) + (semaforo.amarillo || 0) + (semaforo.rojo || 0);
    if (badge) badge.textContent = total;

    if (total === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">check_circle</span><p>Sin estudiantes asignados</p></div>';
      return;
    }

    var pctVerde = (semaforo.verde / total) * 100;
    var pctAmarillo = (semaforo.amarillo / total) * 100;
    var pctRojo = (semaforo.rojo / total) * 100;

    container.innerHTML =
      '<div class="semaforo-bar">' +
      '<div class="semaforo-segment verde" style="width:' + pctVerde + '%"></div>' +
      '<div class="semaforo-segment amarillo" style="width:' + pctAmarillo + '%"></div>' +
      '<div class="semaforo-segment rojo" style="width:' + pctRojo + '%"></div>' +
      '</div>' +
      '<div class="semaforo-legend">' +
      '<div class="semaforo-legend-item"><span class="sl-dot verde"></span> Al d\u00eda <span class="sl-count">' + semaforo.verde + '</span></div>' +
      '<div class="semaforo-legend-item"><span class="sl-dot amarillo"></span> Novedad pendiente <span class="sl-count">' + semaforo.amarillo + '</span></div>' +
      '<div class="semaforo-legend-item"><span class="sl-dot rojo"></span> Confirmaci\u00f3n vencida <span class="sl-count">' + semaforo.rojo + '</span></div>' +
      '</div>';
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
      var moduloLabel = item.modulo_label || item.modulo;
      var time = formatFecha(item.timestamp);

      html +=
        '<a href="' + href + '" class="widget-item">' +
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
        '<span class="wi-time">' + time + '</span>' +
        '</a>';
    });
    container.innerHTML = html;
  }

  function renderQuickActions() {
    var container = document.getElementById("quickActions");
    var html = "";
    QUICK_ACTIONS.forEach(function (qa) {
      html +=
        '<a href="' + qa.href + '" class="quick-action-btn">' +
        '<span class="material-symbols-outlined qa-icon">' + qa.icon + '</span>' +
        '<span class="qa-label">' + escapeHtml(qa.label) + '</span>' +
        '</a>';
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
    renderSemaforo(data.semaforo);
    renderLista(data.alertas_recientes, "alertasList", "badgeAlertas", "Sin alertas recientes");
    renderLista(data.alertas_criticas, "criticasList", "badgeCriticas", "Sin alertas cr\u00edticas");
    renderQuickActions();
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
