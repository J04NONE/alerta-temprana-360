(function () {
  "use strict";

  var API = {
    grupo: "/api/v1/grupo/",
    confirmar: "/api/v1/grupo/confirmar/",
  };

  var state = {
    estudiantes: [],
    removiendo: null,
  };

  function getToken() { return AT360.auth.getAccessToken(); }

  function showMessage(text, type) { AT360.ui.flash("messageContainer", text, type); }

  function api(url, options) {
    return AT360.api.request(url, options);
  }

  function semaforoColor(s) {
    if (s === "verde") return "verde";
    if (s === "amarillo") return "amarillo";
    return "rojo";
  }

  function semaforoLabel(s) {
    if (s === "verde") return "Al día";
    if (s === "amarillo") return "Novedad";
    return "Vencido";
  }

  function formatFecha(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    return d.toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit", year: "numeric" });
  }

  function render(estudiantes) {
    var container = document.getElementById("grupoTable");
    var resumen = document.getElementById("semaforoResumen");

    if (!estudiantes || estudiantes.length === 0) {
      document.getElementById("grupoContent").classList.add("hidden");
      document.getElementById("emptyContainer").classList.remove("hidden");
      resumen.classList.add("hidden");
      return;
    }

    document.getElementById("emptyContainer").classList.add("hidden");
    document.getElementById("grupoContent").classList.remove("hidden");
    resumen.classList.remove("hidden");

    var counts = { verde: 0, amarillo: 0, rojo: 0 };
    estudiantes.forEach(function (e) {
      var c = semaforoColor(e.semaforo);
      counts[c]++;
    });
    document.getElementById("countVerde").textContent = counts.verde;
    document.getElementById("countAmarillo").textContent = counts.amarillo;
    document.getElementById("countRojo").textContent = counts.rojo;

    var html = '';

    html += '<div class="hidden lg:block">';
    html += '<table class="w-full text-sm">';
    html += '<thead><tr class="bg-surface-container text-left text-xs uppercase tracking-wider text-gray-500">';
    html += '<th class="px-6 py-4 font-semibold">Estudiante</th>';
    html += '<th class="px-6 py-4 font-semibold">ID</th>';
    html += '<th class="px-6 py-4 font-semibold">Estado</th>';
    html += '<th class="px-6 py-4 font-semibold">Confirmado hasta</th>';
    html += '<th class="px-6 py-4 font-semibold text-right">Acción</th>';
    html += '</tr></thead><tbody>';
    estudiantes.forEach(function (e, i) {
      var c = semaforoColor(e.semaforo);
      var l = semaforoLabel(e.semaforo);
      html += '<tr class="hover:bg-surface-container-low transition-colors grupo-card" data-id="' + e.estudiante_id + '">';
      html += '<td class="px-6 py-4"><span class="font-medium text-on-surface">' + escapeHtml(e.nombre_estudiante || "Estudiante #" + e.estudiante_id) + '</span></td>';
      html += '<td class="px-6 py-4 text-gray-500">#' + e.estudiante_id + '</td>';
      html += '<td class="px-6 py-4"><span class="inline-flex items-center gap-2"><span class="semaforo-dot ' + c + '"></span><span class="semaforo-label text-sm" style="color:' + (c === 'verde' ? '#16a34a' : c === 'amarillo' ? '#f97316' : '#dc2626') + '">' + l + '</span></span></td>';
      html += '<td class="px-6 py-4 text-gray-500 text-xs">' + formatFecha(e.vigente_hasta) + '</td>';
      html += '<td class="px-6 py-4 text-right"><button class="btn-remover px-3 py-1.5 text-xs font-medium text-gray-400 border border-transparent rounded-sm" data-id="' + e.estudiante_id + '" data-nombre="' + escapeAttr(e.nombre_estudiante) + '">Remover</button></td>';
      html += '</tr>';
    });
    html += '</tbody></table>';
    html += '</div>';

    html += '<div class="lg:hidden divide-y divide-gray-100">';
    estudiantes.forEach(function (e, i) {
      var c = semaforoColor(e.semaforo);
      var l = semaforoLabel(e.semaforo);
      html += '<div class="p-4 flex items-center gap-3 grupo-card" data-id="' + e.estudiante_id + '">';
      html += '<span class="semaforo-dot ' + c + ' shrink-0"></span>';
      html += '<div class="flex-1 min-w-0">';
      html += '<p class="text-sm font-medium text-on-surface truncate">' + escapeHtml(e.nombre_estudiante || "Estudiante #" + e.estudiante_id) + '</p>';
      html += '<p class="text-xs text-gray-400 mt-0.5">#' + e.estudiante_id + ' · ' + l + ' · ' + formatFecha(e.vigente_hasta) + '</p>';
      html += '</div>';
      html += '<button class="btn-remover px-3 py-1.5 text-xs font-medium text-gray-400 border border-transparent rounded-sm shrink-0" data-id="' + e.estudiante_id + '" data-nombre="' + escapeAttr(e.nombre_estudiante) + '">Remover</button>';
      html += '</div>';
    });
    html += '</div>';

    container.innerHTML = html;

    container.querySelectorAll(".btn-remover").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var id = parseInt(btn.getAttribute("data-id"), 10);
        var nombre = btn.getAttribute("data-nombre") || "Estudiante #" + id;
        abrirModal(id, nombre);
      });
    });

    document.getElementById("btnConfirmar").disabled = false;
  }

  function cargarGrupo() {
    document.getElementById("loadingContainer").classList.remove("hidden");
    document.getElementById("errorContainer").classList.add("hidden");
    document.getElementById("emptyContainer").classList.add("hidden");
    document.getElementById("grupoContent").classList.add("hidden");
    document.getElementById("btnConfirmar").disabled = true;

    api(API.grupo, { method: "GET", authRequired: true })
      .then(function (res) {
        document.getElementById("loadingContainer").classList.add("hidden");
        if (res.ok && Array.isArray(res.data)) {
          state.estudiantes = res.data;
          if (res.data.length === 0) {
            document.getElementById("emptyContainer").classList.remove("hidden");
          } else {
            render(res.data);
          }
        } else {
          mostrarError("Error al cargar el grupo.");
        }
      })
      .catch(function () {
        document.getElementById("loadingContainer").classList.add("hidden");
        mostrarError("No se pudo conectar con el servidor.");
      });
  }

  function mostrarError(msg) {
    document.getElementById("errorMessage").textContent = msg;
    document.getElementById("errorContainer").classList.remove("hidden");
  }

  function confirmarGrupo() {
    var btn = document.getElementById("btnConfirmar");
    btn.disabled = true;
    btn.innerHTML = '<span class="material-symbols-outlined text-[18px] animate-spin">sync</span> Confirmando...';

    api(API.confirmar, { method: "POST", authRequired: true })
      .then(function (res) {
        btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">how_to_reg</span> Confirmar Grupo';
        if (res.ok && res.data && res.data.grupo) {
          state.estudiantes = res.data.grupo;
          render(res.data.grupo);
          showMessage(res.data.mensaje || "Grupo confirmado exitosamente.", "success");
        } else {
          btn.disabled = false;
          var msg = (res.data && res.data.detail) || "Error al confirmar el grupo.";
          showMessage(msg, "error");
        }
      })
      .catch(function () {
        btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">how_to_reg</span> Confirmar Grupo';
        btn.disabled = false;
        showMessage("Error de conexión.", "error");
      });
  }

  function abrirModal(id, nombre) {
    state.removiendo = id;
    document.getElementById("modalTitle").textContent = "Remover a " + (nombre || "Estudiante #" + id);
    document.getElementById("modalBody").textContent = "¿Estás seguro de remover a este estudiante de tu grupo? Esta acción no se puede deshacer.";
    document.getElementById("modalAlertas").classList.add("hidden");
    document.getElementById("modalConfirmar").disabled = false;
    document.getElementById("modalConfirmar").innerHTML = '<span class="material-symbols-outlined text-[16px]">person_remove</span> Remover';
    document.getElementById("removerModal").classList.remove("hidden");
  }

  function removerEstudiante() {
    var id = state.removiendo;
    if (!id) return;

    var btn = document.getElementById("modalConfirmar");
    btn.disabled = true;
    btn.innerHTML = '<span class="material-symbols-outlined text-[16px] animate-spin">sync</span> Removiendo...';

    api(API.grupo + "remover/" + id + "/", { method: "POST", authRequired: true })
      .then(function (res) {
        btn.disabled = false;
        btn.innerHTML = '<span class="material-symbols-outlined text-[16px]">person_remove</span> Remover';
        cerrarModal();

        if (res.ok) {
          state.estudiantes = state.estudiantes.filter(function (e) { return e.estudiante_id !== id; });
          render(state.estudiantes);
          showMessage("Estudiante removido del grupo.", "success");
        } else if (res.status === 409) {
          var msg = (res.data && res.data.detail) || "El estudiante tiene alertas activas. Resuélvelas antes de removerlo.";
          document.getElementById("modalAlertas").textContent = msg;
          document.getElementById("modalAlertas").classList.remove("hidden");
          btn.disabled = false;
          btn.innerHTML = '<span class="material-symbols-outlined text-[16px]">person_remove</span> Remover';
        } else if (res.status === 404) {
          showMessage("El estudiante no pertenece a tu grupo.", "error");
        } else if (res.status === 403) {
          showMessage("No tienes permisos para remover estudiantes.", "error");
        } else {
          showMessage("Error al remover estudiante.", "error");
        }
      })
      .catch(function () {
        btn.disabled = false;
        btn.innerHTML = '<span class="material-symbols-outlined text-[16px]">person_remove</span> Remover';
        cerrarModal();
        showMessage("Error de conexión.", "error");
      });
  }

  function cerrarModal() {
    document.getElementById("removerModal").classList.add("hidden");
    state.removiendo = null;
  }

  function escapeHtml(str) {
    if (!str) return "";
    var d = document.createElement("div");
    d.appendChild(document.createTextNode(str));
    return d.innerHTML;
  }

  function escapeAttr(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/'/g, "&#39;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  document.addEventListener("DOMContentLoaded", function () {
    var token = getToken();
    if (!token) { window.location.href = "/"; return; }

    cargarGrupo();

    document.getElementById("retryBtn").addEventListener("click", cargarGrupo);
    document.getElementById("btnConfirmar").addEventListener("click", confirmarGrupo);
    document.getElementById("modalConfirmar").addEventListener("click", removerEstudiante);
    document.getElementById("modalCancelar").addEventListener("click", cerrarModal);
    document.getElementById("removerModal").addEventListener("click", function (e) {
      if (e.target === this) cerrarModal();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") cerrarModal();
    });
  });
})();
