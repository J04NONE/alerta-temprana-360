(function () {
  "use strict";

  var API = {
    cargaMasiva: "/api/v1/datos/carga-masiva/",
    delta: "/api/v1/datos/delta/",
    registrarLog: window.location.pathname,
  };

  function getToken() {
    return AT360.auth.getAccessToken();
  }

  function showMessage(text, type) {
    AT360.ui.flash("messageContainer", text, type);
  }

  function getPayload() {
    return AT360.auth.getPayload();
  }

  function setupDropZone(dropZoneId, inputId, fileNameId) {
    var dropZone = document.getElementById(dropZoneId);
    var input = document.getElementById(inputId);
    var fileNameEl = document.getElementById(fileNameId);

    dropZone.addEventListener("click", function () { input.click(); });

    dropZone.addEventListener("dragover", function (e) {
      e.preventDefault();
      dropZone.classList.add("border-primary", "bg-primary/5");
    });

    dropZone.addEventListener("dragleave", function () {
      dropZone.classList.remove("border-primary", "bg-primary/5");
    });

    dropZone.addEventListener("drop", function (e) {
      e.preventDefault();
      dropZone.classList.remove("border-primary", "bg-primary/5");
      if (e.dataTransfer.files.length > 0) {
        input.files = e.dataTransfer.files;
        handleFileSelected(input, fileNameEl);
      }
    });

    input.addEventListener("change", function () {
      handleFileSelected(input, fileNameEl);
    });
  }

  function handleFileSelected(input, fileNameEl) {
    if (input.files && input.files.length > 0) {
      var file = input.files[0];
      fileNameEl.textContent = file.name;
      fileNameEl.classList.remove("hidden");
    }
  }

  function enableButtonOnFile(btnId, inputId) {
    var btn = document.getElementById(btnId);
    var input = document.getElementById(inputId);

    function update() {
      btn.disabled = !(input.files && input.files.length > 0);
    }

    input.addEventListener("change", update);
    update();
  }

  function uploadFile(inputId, endpoint, resultId, tipo) {
    var input = document.getElementById(inputId);
    var btn = document.getElementById(
      tipo === "carga_masiva" ? "btnImportarCarga" : "btnImportarDelta"
    );
    var resultEl = document.getElementById(resultId);

    if (!input.files || input.files.length === 0) return;

    var file = input.files[0];
    var token = getToken();
    var payload = getPayload();

    btn.disabled = true;
    btn.innerHTML =
      '<span class="material-symbols-outlined text-[18px] animate-spin">sync</span> Procesando...';

    resultEl.className = "border rounded-sm px-4 py-3 text-sm bg-blue-50 border-blue-200 text-blue-700";
    resultEl.textContent = "Subiendo y procesando archivo...";
    resultEl.classList.remove("hidden");

    var formData = new FormData();
    formData.append("archivo", file);

    fetch(endpoint, {
      method: "POST",
      headers: {
        Authorization: "Bearer " + (token || ""),
      },
      body: formData,
    })
      .then(function (res) {
        return res.json().then(function (data) {
          return { ok: res.ok, status: res.status, data: data };
        });
      })
      .then(function (res) {
        btn.disabled = false;
        btn.innerHTML =
          '<span class="material-symbols-outlined text-[18px]">upload</span>' +
          (tipo === "carga_masiva" ? " Importar" : " Procesar");

        if (res.ok && res.data && res.data.exito) {
          renderSuccess(resultEl, res.data, tipo);
          saveLog(tipo, file.name, payload ? payload.user_id || 0 : 0, res.data, "exitoso");
        } else {
          renderError(resultEl, res.data, tipo);
          saveLog(tipo, file.name, payload ? payload.user_id || 0 : 0, res.data, "fallido");
        }

        input.value = "";
        var fileNameEl = document.getElementById(
          tipo === "carga_masiva" ? "fileNameCarga" : "fileNameDelta"
        );
        if (fileNameEl) {
          fileNameEl.classList.add("hidden");
          fileNameEl.textContent = "";
        }
        btn.disabled = true;
      })
      .catch(function () {
        btn.disabled = false;
        btn.innerHTML =
          '<span class="material-symbols-outlined text-[18px]">upload</span>' +
          (tipo === "carga_masiva" ? " Importar" : " Procesar");

        resultEl.className =
          "border rounded-sm px-4 py-3 text-sm bg-red-50 border-red-200 text-red-700";
        resultEl.textContent =
          "Error de conexión. Verifique que el backend esté activo.";
        resultEl.classList.remove("hidden");
        btn.disabled = true;
      });
  }

  function renderSuccess(el, data, tipo) {
    var html = '<div class="flex items-start gap-3">';
    html += '<span class="material-symbols-outlined text-risk-low text-[22px]">check_circle</span>';
    html += "<div><p class='font-semibold text-risk-low'>Importación exitosa</p>";
    html += "<ul class='text-xs mt-1 space-y-0.5 text-gray-600'>";

    if (tipo === "carga_masiva") {
      html += "<li>Total importados: <strong>" + (data.total_importados || 0) + "</strong></li>";
      html += "<li>Alertas generadas: <strong>" + (data.alertas_generadas || 0) + "</strong></li>";
    } else {
      html += "<li>Procesados: <strong>" + (data.procesados || 0) + "</strong></li>";
      html += "<li>Traslados: <strong>" + (data.traslados || 0) + "</strong></li>";
      html += "<li>Retiros: <strong>" + (data.retiros || 0) + "</strong></li>";
      html += "<li>Nuevas asignaciones: <strong>" + (data.nuevas_asignaciones || 0) + "</strong></li>";

      if (data.bloqueados && data.bloqueados.length > 0) {
        html +=
          "<li class='text-amber-600'>Retiros bloqueados: <strong>" +
          data.bloqueados.length +
          "</strong></li>";
      }
    }

    if (data.mensaje) {
      html += "<li class='mt-1 italic'>" + escapeHtml(data.mensaje) + "</li>";
    }

    html += "</ul></div></div>";
    el.className = "border rounded-sm px-4 py-3 text-sm bg-emerald-50 border-emerald-200";
    el.innerHTML = html;
    el.classList.remove("hidden");
  }

  function renderError(el, data, tipo) {
    var html = '<div class="flex items-start gap-3">';
    html += '<span class="material-symbols-outlined text-risk-high text-[22px]">error</span>';
    html += "<div><p class='font-semibold text-risk-high'>Error en la importación</p>";

    if (data && data.errores && data.errores.length > 0) {
      html += "<ul class='text-xs mt-1 space-y-0.5 text-gray-600 list-disc list-inside'>";
      data.errores.forEach(function (err) {
        html += "<li>" + escapeHtml(String(err)) + "</li>";
      });
      html += "</ul>";
    } else if (data && data.detalle) {
      html += "<p class='text-xs mt-1 text-gray-600'>" + escapeHtml(data.detalle) + "</p>";
    } else {
      html += "<p class='text-xs mt-1 text-gray-600'>Error desconocido</p>";
    }

    html += "</div></div>";
    el.className = "border rounded-sm px-4 py-3 text-sm bg-red-50 border-red-200";
    el.innerHTML = html;
    el.classList.remove("hidden");
  }

  function saveLog(tipo, archivo, actorId, resultado, estado) {
    fetch(API.registrarLog, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + (getToken() || ""),
      },
      body: JSON.stringify({
        tipo: tipo,
        archivo: archivo,
        actor_id: actorId,
        resultado: resultado,
        estado: estado,
      }),
    }).catch(function () {});
  }

  function escapeHtml(str) {
    if (!str) return "";
    var div = document.createElement("div");
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
  }

  function loadEstudiantesImportados() {
    var container = document.getElementById("estudiantesImportadosContainer");
    container.innerHTML =
      '<div class="flex flex-col items-center justify-center py-10 gap-3 text-gray-400">' +
      '<span class="material-symbols-outlined text-[36px] animate-spin">sync</span>' +
      '<p class="text-sm">Cargando estudiantes importados...</p></div>';

    fetch("/api/v1/datos/estudiantes-importados/", {
      headers: { Authorization: "Bearer " + (getToken() || "") },
    })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
      .then(function (res) {
        if (!res.ok || !res.data || res.data.length === 0) {
          container.innerHTML =
            '<div class="flex flex-col items-center justify-center py-10 gap-3 text-gray-400">' +
            '<span class="material-symbols-outlined text-[36px]">database</span>' +
            '<p class="text-sm">No hay datos de estudiantes importados. Sube un CSV para verlos aquí.</p></div>';
          return;
        }
        renderEstudiantesTable(container, res.data);
      })
      .catch(function () {
        container.innerHTML =
          '<div class="flex flex-col items-center justify-center py-10 gap-3 text-risk-high">' +
          '<span class="material-symbols-outlined text-[36px]">error_outline</span>' +
          '<p class="text-sm">Error al cargar datos. Verifica que el backend esté activo.</p></div>';
      });
  }

  function renderEstudiantesTable(container, estudiantes) {
    var html =
      '<table class="w-full text-sm"><thead>' +
      '<tr class="bg-surface-container text-left text-xs uppercase tracking-wider text-gray-500">' +
      '<th class="px-4 py-3 font-medium">ID</th>' +
      '<th class="px-4 py-3 font-medium">Nombre</th>' +
      '<th class="px-4 py-3 font-medium">Materias</th>' +
      '<th class="px-4 py-3 font-medium">Promedio</th>' +
      '<th class="px-4 py-3 font-medium">Riesgo</th>' +
      '<th class="px-4 py-3 font-medium">Docente</th>' +
      '<th class="px-4 py-3 font-medium">Última Carga</th>' +
      "</tr></thead><tbody class='divide-y divide-gray-100'>";

    estudiantes.forEach(function (e) {
      var riesgoBadge = "";
      var riesgos = [];
      if (e.tiene_riesgo) riesgos.push("Nota 0.0");
      if (e.matriculas_repetidas) riesgos.push("3+ matrículas");
      if (riesgos.length > 0) {
        riesgoBadge =
          '<span class="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-sm bg-risk-high/10 text-risk-high font-medium" title="' +
          escapeHtml(riesgos.join(", ")) +
          '">⚠ ' +
          escapeHtml(riesgos.join(", ")) +
          "</span>";
      } else {
        riesgoBadge =
          '<span class="text-xs px-2 py-0.5 rounded-sm bg-risk-low/10 text-risk-low font-medium">Sin riesgo</span>';
      }

      var promedioClass =
        e.promedio < 2.0
          ? "text-risk-high font-bold"
          : e.promedio < 3.5
          ? "text-risk-medium font-bold"
          : "text-risk-low font-bold";

      var fecha = e.ultima_carga_fmt
        ? new Date(e.ultima_carga_fmt).toLocaleDateString("es-CO", {
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
            hour: "2-digit",
            minute: "2-digit",
          })
        : "—";

      html += "<tr class='hover:bg-surface-container-low transition-colors'>";
      html +=
        '<td class="px-4 py-3 text-gray-500 font-mono text-xs">#' +
        e.estudiante_id +
        "</td>";
      html +=
        '<td class="px-4 py-3 font-medium text-on-surface">' +
        escapeHtml(e.nombre) +
        "</td>";
      html +=
        '<td class="px-4 py-3 text-gray-500">' +
        e.total_materias +
        " materias</td>";
      html +=
        '<td class="px-4 py-3"><span class="' +
        promedioClass +
        '">' +
        e.promedio +
        "</span></td>";
      html += '<td class="px-4 py-3">' + riesgoBadge + "</td>";
      html +=
        '<td class="px-4 py-3 text-gray-500 text-xs">' +
        escapeHtml(e.docente_nombre || "Sin asignar") +
        "</td>";
      html += '<td class="px-4 py-3 text-gray-400 text-xs">' + fecha + "</td>";
      html += "</tr>";
    });

    html += "</tbody></table>";

    var stats =
      '<div class="flex gap-4 px-4 py-2 border-b border-gray-100 bg-gray-50/50">' +
      '<span class="text-xs text-gray-500">Total estudiantes: <strong>' +
      estudiantes.length +
      "</strong></span>" +
      '<span class="text-xs text-gray-500">Con riesgo: <strong class="text-risk-high">' +
      estudiantes.filter(function (e) {
        return e.tiene_riesgo || e.matriculas_repetidas;
      }).length +
      "</strong></span>" +
      '<span class="text-xs text-gray-500">Materias totales: <strong>' +
      estudiantes.reduce(function (s, e) {
        return s + e.total_materias;
      }, 0) +
      "</strong></span>" +
      "</div>";

    container.innerHTML = stats + html;
  }

  function initTabs() {
    var tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var tab = btn.getAttribute("data-tab");

        tabBtns.forEach(function (b) {
          b.classList.remove("border-primary", "text-primary");
          b.classList.add("border-transparent", "text-gray-400");
          b.setAttribute("aria-selected", "false");
        });
        btn.classList.remove("border-transparent", "text-gray-400");
        btn.classList.add("border-primary", "text-primary");
        btn.setAttribute("aria-selected", "true");

        document.querySelectorAll(".tab-content").forEach(function (tc) {
          tc.classList.add("hidden");
        });

        var target = document.getElementById(
          "tabContent" +
            (tab === "carga-masiva" ? "CargaMasiva" : "DeltaCSV")
        );
        if (target) target.classList.remove("hidden");
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var token = getToken();
    if (!token) {
      window.location.href = "/";
      return;
    }

    initTabs();

    setupDropZone("dropZoneCarga", "fileInputCarga", "fileNameCarga");
    setupDropZone("dropZoneDelta", "fileInputDelta", "fileNameDelta");
    enableButtonOnFile("btnImportarCarga", "fileInputCarga");
    enableButtonOnFile("btnImportarDelta", "fileInputDelta");

    // Cargar estudiantes importados al iniciar
    loadEstudiantesImportados();

    var btnRefresh = document.getElementById("btnRefreshEstudiantes");
    if (btnRefresh) {
      btnRefresh.addEventListener("click", function () {
        loadEstudiantesImportados();
      });
    }

    document.getElementById("btnImportarCarga").addEventListener("click", function () {
      uploadFile("fileInputCarga", API.cargaMasiva, "resultCarga", "carga_masiva");
    });

    document.getElementById("btnImportarDelta").addEventListener("click", function () {
      uploadFile("fileInputDelta", API.delta, "resultDelta", "delta_csv");
    });
  });
})();
