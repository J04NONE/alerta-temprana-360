(function () {
  "use strict";

  var API = {
    estudiantes: "/api/v1/estudiantes/",
  };

  var state = {
    estudiantes: [],
    filtrados: [],
  };

  function getToken() { return AT360.auth.getAccessToken(); }
  function showMessage(text, type) { AT360.ui.flash("messageContainer", text, type); }

  function api(url, options) {
    return AT360.api.request(url, options);
  }

  function escapeHtml(str) {
    if (!str) return "";
    var d = document.createElement("div");
    d.appendChild(document.createTextNode(str));
    return d.innerHTML;
  }

  function semaforoLabel(s) {
    if (s === "verde") return "Al d\u00eda";
    if (s === "amarillo") return "Novedad";
    return "Vencido";
  }

  function mostrarError(msg) {
    document.getElementById("errorMessage").textContent = msg;
    document.getElementById("errorContainer").classList.remove("hidden");
  }

  function render(estudiantes) {
    var tbody = document.getElementById("estTableBody");
    var statsBar = document.getElementById("statsBar");
    var noResults = document.getElementById("noResultsContainer");

    if (!estudiantes || estudiantes.length === 0) {
      if (state.estudiantes.length === 0) {
        document.getElementById("contentContainer").classList.add("hidden");
        document.getElementById("emptyContainer").classList.remove("hidden");
      } else {
        document.getElementById("contentContainer").classList.remove("hidden");
        noResults.classList.remove("hidden");
      }
      tbody.innerHTML = "";
      return;
    }

    noResults.classList.add("hidden");

    var total = state.estudiantes.length;
    var conAlertas = 0;
    var enRiesgo = 0;
    state.estudiantes.forEach(function (e) {
      if (e.alertas_activas > 0) conAlertas++;
      if (e.riesgo_academico) enRiesgo++;
    });

    statsBar.innerHTML =
      '<div class="stat-card stat-total"><span class="stat-value">' + total + '</span><span class="stat-label">Estudiantes</span></div>' +
      '<div class="stat-card stat-alertas"><span class="stat-value">' + conAlertas + '</span><span class="stat-label">Con alertas activas</span></div>' +
      '<div class="stat-card stat-riesgo"><span class="stat-value">' + enRiesgo + '</span><span class="stat-label">En riesgo acad\u00e9mico</span></div>';

    var html = "";
    estudiantes.forEach(function (e, i) {
      var c = e.semaforo;
      var l = semaforoLabel(c);
      var badgeClass = "badge-alertas";
      if (e.alertas_activas > 0) {
        badgeClass += e.alertas_activas > 2 ? " many-alertas" : " has-alertas";
      }
      var riesgoHtml = e.riesgo_academico
        ? '<span class="tag-riesgo si"><span class="material-symbols-outlined" style="font-size:14px">warning</span>Si</span>'
        : '<span class="tag-riesgo no">No</span>';

      var anom = escapeHtml(e.nombre);

      html += '<tr class="est-row" style="animation-delay:' + (i * 0.04) + 's" data-id="' + e.estudiante_id + '">';
      html += '<td data-label="Estudiante"><div><div class="est-name">' + anom + '</div><div class="est-code">' + escapeHtml(e.codigo) + '</div></div></td>';
      html += '<td data-label="Sem\u00e1foro"><span class="inline-flex items-center gap-2"><span class="semaforo-dot ' + c + '"></span><span style="font-size:0.75rem;color:' + (c === 'verde' ? '#16a34a' : c === 'amarillo' ? '#d97706' : '#e11d48') + '">' + l + '</span></span></td>';
      html += '<td data-label="Docente actual"><span style="color:#64748b;font-size:0.75rem;">' + escapeHtml(e.docente_actual || "\u2014") + '</span></td>';
      html += '<td data-label="Alertas"><span class="' + badgeClass + '">' + e.alertas_activas + '</span></td>';
      html += '<td data-label="Riesgo">' + riesgoHtml + '</td>';
      html += '<td data-label="Acciones"><div class="est-actions"><a href="/estudiantes/' + e.estudiante_id + '/" class="btn-action" title="Ver perfil"><span class="material-symbols-outlined">visibility</span></a><a href="/alertas/registrar/?estudiante_id=' + e.estudiante_id + '" class="btn-action" title="Registrar alerta"><span class="material-symbols-outlined">add_alert</span></a></div></td>';
      html += '</tr>';
    });

    tbody.innerHTML = html;

    tbody.querySelectorAll("tr").forEach(function (tr) {
      tr.addEventListener("click", function (e) {
        if (e.target.closest(".btn-action, .est-actions")) return;
        var id = tr.getAttribute("data-id");
        if (id) window.location.href = "/estudiantes/" + id + "/";
      });
    });
  }

  function aplicarFiltros() {
    var search = document.getElementById("filterSearch").value.toLowerCase().trim();
    var semaforo = document.getElementById("filterSemaforo").value;
    var riesgo = document.getElementById("filterRiesgo").value;
    var alertas = document.getElementById("filterAlertas").value;

    var filtrados = state.estudiantes.filter(function (e) {
      if (search && e.nombre.toLowerCase().indexOf(search) === -1 && e.codigo.toLowerCase().indexOf(search) === -1) {
        return false;
      }
      if (semaforo && e.semaforo !== semaforo) return false;
      if (riesgo === "si" && !e.riesgo_academico) return false;
      if (riesgo === "no" && e.riesgo_academico) return false;
      if (alertas === "con" && e.alertas_activas === 0) return false;
      if (alertas === "sin" && e.alertas_activas > 0) return false;
      return true;
    });

    state.filtrados = filtrados;

    document.getElementById("noResultsContainer").classList.add("hidden");
    var searchClear = document.getElementById("searchClear");
    searchClear.style.display = search ? "block" : "none";

    render(filtrados);
  }

  function cargarEstudiantes() {
    document.getElementById("loadingContainer").classList.remove("hidden");
    document.getElementById("errorContainer").classList.add("hidden");
    document.getElementById("emptyContainer").classList.add("hidden");
    document.getElementById("contentContainer").classList.add("hidden");

    api(API.estudiantes, { method: "GET", authRequired: true })
      .then(function (res) {
        document.getElementById("loadingContainer").classList.add("hidden");
        if (res.ok && Array.isArray(res.data)) {
          state.estudiantes = res.data;
          if (res.data.length === 0) {
            document.getElementById("emptyContainer").classList.remove("hidden");
          } else {
            document.getElementById("contentContainer").classList.remove("hidden");
            aplicarFiltros();
          }
        } else {
          mostrarError("Error al cargar el listado de estudiantes.");
        }
      })
      .catch(function () {
        document.getElementById("loadingContainer").classList.add("hidden");
        mostrarError("No se pudo conectar con el servidor.");
      });
  }

  function debounce(fn, ms) {
    var timer = null;
    return function () {
      var ctx = this, args = arguments;
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () { fn.apply(ctx, args); }, ms);
    };
  }

  document.addEventListener("DOMContentLoaded", function () {
    var token = getToken();
    if (!token) { window.location.href = "/"; return; }

    cargarEstudiantes();

    document.getElementById("retryBtn").addEventListener("click", cargarEstudiantes);
    document.getElementById("filterSearch").addEventListener("input", debounce(aplicarFiltros, 200));
    document.getElementById("filterSemaforo").addEventListener("change", aplicarFiltros);
    document.getElementById("filterRiesgo").addEventListener("change", aplicarFiltros);
    document.getElementById("filterAlertas").addEventListener("change", aplicarFiltros);

    document.getElementById("searchClear").addEventListener("click", function () {
      document.getElementById("filterSearch").value = "";
      document.getElementById("searchClear").style.display = "none";
      aplicarFiltros();
    });
  });
})();
