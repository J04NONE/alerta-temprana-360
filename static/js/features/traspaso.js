(function () {
  "use strict";
  console.log("[traspaso] JS cargado v5");

  var API = {
    estudiantes:  "/api/v1/grupo/",
    docentes:     "/api/v1/usuarios/docentes/",
    iniciar:      "/api/v1/traspasos/",
    pendientes:   "/api/v1/traspasos/pendientes/",
    enviados:     "/api/v1/traspasos/enviados/",
  };

  var state = {
    estudiantes: [],
    docentes:    [],
    pendientes:  [],
    enviados:    [],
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

  function formatFecha(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    return d.toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  function tiempoRestante(creadoEn) {
    if (!creadoEn) return "";
    var creado = new Date(creadoEn).getTime();
    var ahora = Date.now();
    var diffMs = (48 * 60 * 60 * 1000) - (ahora - creado);
    if (diffMs <= 0) return "Expirado";
    var h = Math.floor(diffMs / (60 * 60 * 1000));
    var m = Math.floor((diffMs % (60 * 60 * 1000)) / (60 * 1000));
    if (h > 0) return h + "h " + m + "m";
    return m + "m";
  }

  function estadoBadge(estado) {
    var labels = { pendiente: "Pendiente", aceptado: "Aceptado", rechazado: "Rechazado", expirado: "Expirado" };
    return '<span class="state-badge ' + estado + '">' + (labels[estado] || estado) + '</span>';
  }

  function nombreDocente(id) {
    var d = state.docentes.find(function (d) { return d.id === id; });
    return d ? d.nombre_completo || d.email || "Docente #" + id : "Docente #" + id;
  }

  function cargarTodo() {
    document.getElementById("loadingContainer").classList.remove("hidden");
    document.getElementById("mainContent").classList.add("hidden");

    Promise.all([
      api(API.estudiantes, { method: "GET", authRequired: true }),
      api(API.docentes, { method: "GET", authRequired: true }),
      api(API.pendientes, { method: "GET", authRequired: true }),
      api(API.enviados, { method: "GET", authRequired: true }),
    ])
    .then(function (results) {
      document.getElementById("loadingContainer").classList.add("hidden");
      document.getElementById("mainContent").classList.remove("hidden");

      var rEst = results[0];
      var rDoc = results[1];
      var rPen = results[2];
      var rEnv = results[3];

      if (rEst.ok && Array.isArray(rEst.data)) {
        state.estudiantes = rEst.data;
      }
      if (rDoc.ok && Array.isArray(rDoc.data)) {
        state.docentes = rDoc.data;
      }
      if (rPen.ok && Array.isArray(rPen.data)) {
        state.pendientes = rPen.data;
      }
      if (rEnv.ok && Array.isArray(rEnv.data)) {
        state.enviados = rEnv.data;
      }

      llenarSelects();
      renderPendientes();
      renderEnviados();
    })
    .catch(function () {
      document.getElementById("loadingContainer").classList.add("hidden");
      mostrarError("No se pudo cargar la información.");
    });
  }

  function llenarSelects() {
    var selEst = document.getElementById("selectEstudiante");
    var selRec = document.getElementById("selectReceptor");

    selEst.innerHTML = '<option value="">— Seleccionar —</option>';
    selRec.innerHTML = '<option value="">— Seleccionar —</option>';

    state.estudiantes.forEach(function (e) {
      var opt = document.createElement("option");
      opt.value = e.estudiante_id;
      opt.textContent = (e.nombre_estudiante || "Estudiante #" + e.estudiante_id) + " (#" + e.estudiante_id + ")";
      selEst.appendChild(opt);
    });

    state.docentes.forEach(function (d) {
      var opt = document.createElement("option");
      opt.value = d.id;
      opt.textContent = d.nombre_completo || d.email || "Docente #" + d.id;
      selRec.appendChild(opt);
    });

    var payload = obtenerPayload();
    if (payload) {
      for (var i = 0; i < selRec.options.length; i++) {
        if (parseInt(selRec.options[i].value, 10) === payload.id) {
          selRec.options[i].disabled = true;
          break;
        }
      }
    }

    validarFormulario();
  }

  function obtenerPayload() {
    var token = getToken();
    if (!token) return null;
    try {
      return JSON.parse(atob(token.split(".")[1]));
    } catch (e) {
      return null;
    }
  }

  function validarFormulario() {
    var est = document.getElementById("selectEstudiante").value;
    var rec = document.getElementById("selectReceptor").value;
    document.getElementById("btnIniciar").disabled = !(est && rec);
  }

  function renderPendientes() {
    console.log("[traspaso] renderPendientes, cantidad:", state.pendientes ? state.pendientes.length : 0);
    var container = document.getElementById("pendientesContainer");
    var countEl = document.getElementById("pendientesCount");

    if (!state.pendientes || state.pendientes.length === 0) {
      container.innerHTML =
        '<div class="text-center py-12 text-gray-400">' +
          '<span class="material-symbols-outlined text-[40px]">inbox</span>' +
          '<p class="text-sm mt-2 font-medium">No tienes traspasos pendientes.</p>' +
        '</div>';
      countEl.classList.add("hidden");
      return;
    }

    countEl.textContent = state.pendientes.length;
    countEl.classList.remove("hidden");

    var html = "";
    state.pendientes.forEach(function (t) {
      var restante = tiempoRestante(t.creado_en);
      var expirado = restante === "Expirado";
      html += '<div class="traspaso-card bg-white border border-gray-200 rounded-sm p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4" data-id="' + t.id + '">';
      html += '<div class="flex-1 min-w-0">';
      html += '<div class="flex items-center gap-2 mb-1">';
      html += '<span class="font-semibold text-gray-900 text-sm">' + escapeHtml(t.nombre_estudiante || "Estudiante #" + t.estudiante_id) + '</span>';
      html += '<span class="text-xs text-gray-400">#' + t.estudiante_id + '</span>';
      html += '</div>';
      html += '<div class="transfer-arrow">';
      html += '<span>' + escapeHtml(nombreDocente(t.docente_origen_id)) + '</span>';
      html += '<span class="arrow material-symbols-outlined">arrow_forward</span>';
      html += '<span class="font-semibold text-gray-700">Tú</span>';
      html += '</div>';
      html += '<div class="flex items-center gap-3 mt-2 text-xs text-gray-400">';
      html += '<span>Creado: ' + formatFecha(t.creado_en) + '</span>';
      if (restante !== "Expirado") {
        html += '<span class="text-amber-600 font-medium">⌛ ' + restante + '</span>';
      } else {
        html += '<span class="text-rose-600 font-medium">✕ Expirado</span>';
      }
      html += '</div>';
      html += '</div>';
      html += '<div class="flex items-center gap-2 shrink-0">';
      if (!expirado) {
        html += '<button class="btn-reject px-4 py-2 text-xs font-semibold rounded-sm flex items-center gap-1.5" data-id="' + t.id + '" data-nombre="' + escapeAttr(t.nombre_estudiante) + '" data-action="rechazar">';
        html += '<span class="material-symbols-outlined text-[15px]">close</span> Rechazar';
        html += '</button>';
        html += '<button class="btn-accept px-4 py-2 text-xs font-semibold rounded-sm flex items-center gap-1.5" data-id="' + t.id + '" data-nombre="' + escapeAttr(t.nombre_estudiante) + '" data-action="aceptar">';
        html += '<span class="material-symbols-outlined text-[15px]">check</span> Aceptar';
        html += '</button>';
      } else {
        html += estadoBadge("expirado");
      }
      html += '</div>';
      html += '</div>';
    });

    container.innerHTML = html;
    var btns = container.querySelectorAll("[data-action]");
    console.log("[traspaso] botones encontrados:", btns.length);
    btns.forEach(function (btn) {
      btn.onclick = function(e) {
        console.log("[traspaso] CLICK en boton", this.getAttribute("data-action"), this.getAttribute("data-id"));
        e.preventDefault();
        var id = parseInt(this.getAttribute("data-id"), 10);
        var nombre = this.getAttribute("data-nombre") || "Estudiante #" + id;
        var action = this.getAttribute("data-action");
        abrirModal(id, nombre, action);
      };
    });
  }

  function renderEnviados() {
    var container = document.getElementById("enviadosContainer");

    if (!state.enviados || state.enviados.length === 0) {
      container.innerHTML =
        '<div class="text-center py-12 text-gray-400">' +
          '<span class="material-symbols-outlined text-[40px]">history</span>' +
          '<p class="text-sm mt-2 font-medium">No has iniciado ningún traspaso.</p>' +
        '</div>';
      return;
    }

    var html = "";
    state.enviados.forEach(function (t) {
      html += '<div class="traspaso-card bg-white border border-gray-200 rounded-sm p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">';
      html += '<div class="flex-1 min-w-0">';
      html += '<div class="flex items-center gap-2 mb-1">';
      html += '<span class="font-semibold text-gray-900 text-sm">' + escapeHtml(t.nombre_estudiante || "Estudiante #" + t.estudiante_id) + '</span>';
      html += '<span class="text-xs text-gray-400">#' + t.estudiante_id + '</span>';
      html += '</div>';
      html += '<div class="transfer-arrow">';
      html += '<span class="font-semibold text-gray-700">Tú</span>';
      html += '<span class="arrow material-symbols-outlined">arrow_forward</span>';
      html += '<span>' + escapeHtml(nombreDocente(t.docente_receptor_id)) + '</span>';
      html += '</div>';
      html += '<div class="flex items-center gap-3 mt-2 text-xs text-gray-400">';
      html += '<span>' + formatFecha(t.creado_en) + '</span>';
      if (t.respondido_en) {
        html += '<span>Respondido: ' + formatFecha(t.respondido_en) + '</span>';
      }
      html += '</div>';
      html += '</div>';
      html += '<div class="shrink-0">' + estadoBadge(t.estado) + '</div>';
      html += '</div>';
    });

    container.innerHTML = html;
  }

  function mostrarError(msg) {
    var container = document.getElementById("pendientesContainer");
    container.innerHTML =
      '<div class="text-center py-12 text-rose-500">' +
        '<span class="material-symbols-outlined text-[40px]">error_outline</span>' +
        '<p class="text-sm mt-2 font-medium">' + escapeHtml(msg) + '</p>' +
      '</div>';
  }

  function iniciarTraspaso(e) {
    e.preventDefault();

    var estudianteId = parseInt(document.getElementById("selectEstudiante").value, 10);
    var receptorId = parseInt(document.getElementById("selectReceptor").value, 10);
    if (!estudianteId || !receptorId) return;

    var btn = document.getElementById("btnIniciar");
    btn.disabled = true;
    btn.innerHTML = '<span class="material-symbols-outlined text-[18px] animate-spin">sync</span> Enviando...';

    var token = getToken();
    var payload = JSON.stringify({ estudiante_id: estudianteId, docente_receptor_id: receptorId });
    fetch(API.iniciar, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + token },
      body: payload,
    })
    .then(function (raw) {
      return raw.clone().json().catch(function () { return null; }).then(function (data) {
        return { ok: raw.ok, status: raw.status, data: data };
      });
    })
    .then(function (res) {
      btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">forward</span> Iniciar Traspaso';
      if (res.ok) {
        showMessage("Traspaso iniciado exitosamente. El receptor tiene 48h para responder.", "success");
        document.getElementById("formIniciar").reset();
        document.getElementById("btnIniciar").disabled = true;
        recargarPendientes();
      } else {
        var msg = "Error al iniciar el traspaso.";
        if (res.data && res.data.detail) msg = res.data.detail;
        showMessage(msg, "error");
        btn.disabled = false;
      }
    })
    .catch(function () {
      btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">forward</span> Iniciar Traspaso';
      btn.disabled = false;
      showMessage("Error de conexión.", "error");
    });
  }

  function recargarPendientes() {
    api(API.pendientes, { method: "GET", authRequired: true })
      .then(function (res) {
        if (res.ok && Array.isArray(res.data)) {
          state.pendientes = res.data;
          renderPendientes();
        }
      });
  }

  function recargarEnviados() {
    api(API.enviados, { method: "GET", authRequired: true })
      .then(function (res) {
        if (res.ok && Array.isArray(res.data)) {
          state.enviados = res.data;
          renderEnviados();
        }
      });
  }

  function abrirModal(id, nombre, action) {
    console.log("[traspaso] abrirModal", id, nombre, action);
    var isAccept = action === "aceptar";
    document.getElementById("modalTraspasoId").value = id;
    document.getElementById("modalAction").value = action;

    var icon = document.getElementById("modalIcon");
    var title = document.getElementById("modalTitle");
    var body = document.getElementById("modalBody");
    var confirmBtn = document.getElementById("modalConfirmar");
    var confirmIcon = document.getElementById("modalConfirmIcon");
    var confirmLabel = document.getElementById("modalConfirmLabel");

    if (isAccept) {
      icon.textContent = "how_to_reg";
      icon.className = "material-symbols-outlined text-[28px] shrink-0 text-emerald-600";
      title.textContent = "Aceptar traspaso";
      body.textContent = "¿Estás seguro de aceptar la responsabilidad de " + (nombre || "Estudiante #" + id) + "? El estudiante pasará a tu grupo.";
      confirmBtn.className = "px-5 py-2.5 rounded-sm text-sm font-semibold text-white bg-emerald-600 hover:opacity-90 transition-all flex items-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed";
      confirmIcon.textContent = "check";
      confirmLabel.textContent = "Aceptar";
    } else {
      icon.textContent = "block";
      icon.className = "material-symbols-outlined text-[28px] shrink-0 text-rose-500";
      title.textContent = "Rechazar traspaso";
      body.textContent = "¿Estás seguro de rechazar el traspaso de " + (nombre || "Estudiante #" + id) + "? El estudiante permanecerá con el docente actual.";
      confirmBtn.className = "px-5 py-2.5 rounded-sm text-sm font-semibold text-white bg-rose-500 hover:opacity-90 transition-all flex items-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed";
      confirmIcon.textContent = "close";
      confirmLabel.textContent = "Rechazar";
    }

    confirmBtn.disabled = false;
    confirmBtn.onclick = function(e) {
      console.log("[traspaso] confirmBtn onclick disparado");
      ejecutarAccion();
    };
    document.getElementById("confirmModal").classList.remove("hidden");
  }

  function cerrarModal() {
    document.getElementById("confirmModal").classList.add("hidden");
  }

  function ejecutarAccion() {
    console.log("[traspaso] ejecutarAccion llamada");
    var id = parseInt(document.getElementById("modalTraspasoId").value, 10);
    var action = document.getElementById("modalAction").value;
    console.log("[traspaso] ejecutarAccion id:", id, "action:", action);
    if (!id || !action) { console.log("[traspaso] ejecutarAccion: id o action vacio, saliendo"); return; }

    var btn = document.getElementById("modalConfirmar");
    btn.disabled = true;
    btn.innerHTML = '<span class="material-symbols-outlined text-[16px] animate-spin">sync</span> Procesando...';

    var url = action === "aceptar"
      ? "/api/v1/traspasos/" + id + "/aceptar/"
      : "/api/v1/traspasos/" + id + "/rechazar/";

    var token = getToken();
    console.log("[traspaso] fetch a", url);
    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + token },
    })
      .then(function (raw) {
        console.log("[traspaso] respuesta status:", raw.status);
        return raw.clone().json().catch(function () { return null; }).then(function (data) {
          return { ok: raw.ok, status: raw.status, data: data };
        });
      })
      .then(function (res) {
        console.log("[traspaso] respuesta procesada:", res);
        cerrarModal();
        if (res.ok) {
          var msg = action === "aceptar"
            ? "Traspaso aceptado. El estudiante ahora está en tu grupo."
            : "Traspaso rechazado.";
          showMessage(msg, "success");
          recargarPendientes();
          recargarEnviados();
        } else {
          var errMsg = "Error al procesar la solicitud.";
          if (res.data && res.data.detail) errMsg = res.data.detail;
          showMessage(errMsg, "error");
        }
      })
      .catch(function (err) {
        console.log("[traspaso] error en fetch:", err);
        cerrarModal();
        showMessage("Error de conexión.", "error");
      });
  }

  function escapeAttr(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/'/g, "&#39;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function cambiarTab(tabId) {
    document.querySelectorAll(".tab-panel").forEach(function (p) { p.classList.add("hidden"); });
    document.querySelectorAll(".tab-btn").forEach(function (b) {
      b.classList.remove("border-[var(--handoff-amber)]", "text-[var(--handoff-amber-dark)]");
      b.classList.add("border-transparent", "text-gray-400");
    });

    var panel = document.getElementById("tabPanel" + tabId.charAt(0).toUpperCase() + tabId.slice(1));
    var btn = document.getElementById("tab" + tabId.charAt(0).toUpperCase() + tabId.slice(1));
    if (panel) panel.classList.remove("hidden");
    if (btn) {
      btn.classList.remove("border-transparent", "text-gray-400");
      btn.classList.add("border-[var(--handoff-amber)]", "text-[var(--handoff-amber-dark)]");
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    console.log("[traspaso] DOMContentLoaded");
    var token = getToken();
    if (!token) { console.log("[traspaso] sin token, redirigiendo"); window.location.href = "/"; return; }

    document.getElementById("selectEstudiante").addEventListener("change", validarFormulario);
    document.getElementById("selectReceptor").addEventListener("change", validarFormulario);

    document.getElementById("formIniciar").addEventListener("submit", iniciarTraspaso);

    document.querySelectorAll(".tab-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        cambiarTab(btn.getAttribute("data-tab"));
      });
    });

    document.getElementById("modalCancelar").onclick = cerrarModal;
    document.getElementById("confirmModal").addEventListener("click", function (e) {
      if (e.target === this) cerrarModal();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") cerrarModal();
    });

    cargarTodo();
  });
})();
