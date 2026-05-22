(function () {
  "use strict";

  var API = {
    dashboard: "/api/v1/dashboard/rector/",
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

  function renderStats(estadisticas) {
    var bar = document.getElementById("statsBar");
    if (!estadisticas) return;
    bar.innerHTML =
      '<div class="stat-card stat-total"><div class="stat-value">' + estadisticas.total_alertas + '</div><div class="stat-label">Total alertas</div></div>' +
      '<div class="stat-card stat-activas"><div class="stat-value">' + (estadisticas.activas + estadisticas.en_seguimiento) + '</div><div class="stat-label">Activas</div></div>' +
      '<div class="stat-card stat-cerradas"><div class="stat-value">' + estadisticas.cerradas + '</div><div class="stat-label">Cerradas</div></div>' +
      '<div class="stat-card stat-tasa"><div class="stat-value">' + estadisticas.tasa_cierre + '%</div><div class="stat-label">Tasa de cierre</div></div>';
  }

  function renderRiesgoAcademico(riesgo) {
    var container = document.getElementById("riesgoBody");
    var badge = document.getElementById("badgeRiesgo");
    if (!riesgo || riesgo.total_estudiantes_con_indicador === 0) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">check_circle</span><p>Sin estudiantes con indicadores de riesgo</p></div>';
      if (badge) badge.textContent = "0";
      return;
    }
    if (badge) badge.textContent = riesgo.total_estudiantes_con_indicador;

    var html =
      '<table class="ra-table">' +
      '<thead><tr><th>Indicador</th><th>Estudiantes</th></tr></thead>' +
      '<tbody>';
    if (riesgo.por_indicador.nota_cero > 0) {
      html += '<tr><td><span class="ra-indicator nota-cero"><span class="material-symbols-outlined" style="font-size:14px">priority_high</span> Nota cero (0.0)</span></td><td><strong>' + riesgo.por_indicador.nota_cero + '</strong></td></tr>';
    }
    if (riesgo.por_indicador.tres_o_mas_matriculas > 0) {
      html += '<tr><td><span class="ra-indicator matriculas"><span class="material-symbols-outlined" style="font-size:14px">trending_up</span> 3+ matriculas</span></td><td><strong>' + riesgo.por_indicador.tres_o_mas_matriculas + '</strong></td></tr>';
    }
    html += '</tbody></table>';
    container.innerHTML = html;
  }

  function renderEscaladasLista(lista, containerId, badgeId, emptyMsg) {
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
      var moduloLabel = MODULO_LABELS[item.modulo] || item.modulo;
      var time = formatFecha(item.escalada_en);
      var horas = item.horas_sin_atencion ? Math.round(item.horas_sin_atencion) + "h" : "";

      html +=
        '<div class="widget-item">' +
        '<span class="wi-indicator ' + rc + '"></span>' +
        '<div class="wi-body">' +
        '<div class="wi-title">' + escapeHtml(moduloLabel) + '</div>' +
        '<div class="wi-meta">' +
        '<span class="wi-tag ' + rc + '">' + escapeHtml(item.nivel_riesgo) + '</span>';
      if (horas) {
        html += '<span>' + horas + ' sin atenci\u00f3n</span>';
      }
      html +=
        '</div></div>' +
        '<span class="wi-time">' + time + '</span>' +
        '</div>';
    });
    container.innerHTML = html;
  }

  function renderCargaMasiva(carga) {
    var container = document.getElementById("cargaBody");
    if (!carga) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">upload_file</span><p>Sin datos de carga masiva</p></div>';
      return;
    }

    container.innerHTML =
      '<a href="/admin/datos/importaciones/" class="btn-carga">' +
      '<span class="material-symbols-outlined" style="font-size:18px">upload_file</span>' +
      'Cargar CSV</a>' +
      '<div class="carga-info">' +
      '<span>Total importaciones: <strong>' + carga.total_importaciones + '</strong></span>' +
      '<span>\u00daltimos registros: <strong>' + carga.ultimo_registros + '</strong></span>' +
      '<span>Alertas generadas: <strong>' + carga.ultimo_alertas_generadas + '</strong></span>' +
      '</div>';
  }

  function renderModulos(alertasPorModulo) {
    var container = document.getElementById("modulosBody");
    if (!alertasPorModulo) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">check_circle</span><p>Sin datos</p></div>';
      return;
    }

    var hasData = MODULO_ORDER.some(function (m) { return alertasPorModulo[m] && alertasPorModulo[m].total > 0; });
    if (!hasData) {
      container.innerHTML = '<div class="empty-state"><span class="material-symbols-outlined">check_circle</span><p>Sin alertas activas</p></div>';
      return;
    }

    var html =
      '<table class="mod-table">' +
      '<thead><tr><th>M\u00f3dulo</th><th>Cr\u00edtico</th><th>Alto</th><th>Medio</th></tr></thead>' +
      '<tbody>';

    MODULO_ORDER.forEach(function (m) {
      var data = alertasPorModulo[m];
      if (!data || data.total === 0) return;
      var label = MODULO_LABELS[m] || m;
      html +=
        '<tr>' +
        '<td class="mod-cell">' + escapeHtml(m) + ' <span style="font-weight:400;color:#94a3b8">' + escapeHtml(label) + '</span></td>' +
        '<td class="count-cell critico">' + (data.critico || 0) + '</td>' +
        '<td class="count-cell alto">' + (data.alto || 0) + '</td>' +
        '<td class="count-cell medio">' + (data.medio || 0) + '</td>' +
        '</tr>';
    });

    html += '</tbody></table>';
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

    renderStats(data.estadisticas_globales);
    renderRiesgoAcademico(data.riesgo_academico);
    renderEscaladasLista(data.alertas_escaladas, "escaladasList", "badgeEscaladas", "Sin alertas escaladas en los \u00faltimos 7 d\u00edas");
    renderCargaMasiva(data.carga_masiva_reciente);
    renderModulos(data.alertas_por_modulo);
    renderEscaladasLista(data.alertas_escaladas, "escaladasFullList", "badgeEscaladasFull", "Sin alertas escaladas");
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
