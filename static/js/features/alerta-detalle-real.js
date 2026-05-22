(function (window) {
  function byId(id) { return document.getElementById(id); }

  function parseJsonScript(id) {
    var el = byId(id);
    if (!el) return null;
    try {
      return JSON.parse(el.textContent || "null");
    } catch (e) {
      return null;
    }
  }

  function normalizeRole(payload) {
    var nivel = payload && payload.nivel_acceso ? Number(payload.nivel_acceso) : 0;
    if (nivel === 2) return "N2";
    if (nivel === 3) return "N3";
    if (nivel === 4) return "N4";
    if (nivel === 5) return "N5";
    return "OTHER";
  }

  function fmt(dateLike) {
    if (!dateLike) return "-";
    return new Date(dateLike).toLocaleString("es-CO", {
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"
    });
  }

  function statusTone(status) {
    if (status === "activa") return "bg-amber-100 text-amber-700";
    if (status === "en_seguimiento") return "bg-blue-100 text-blue-700";
    if (status === "cerrada") return "bg-emerald-100 text-emerald-700";
    if (status === "validada") return "bg-teal-100 text-teal-700";
    if (status === "remitida") return "bg-purple-100 text-purple-700";
    return "bg-gray-100 text-gray-700";
  }

  function mapError(status) {
    if (status === 400 || status === "400") return "Solicitud invalida para cargar la alerta.";
    if (status === 401 || status === "401") return "Tu sesion expiro. Inicia sesion nuevamente.";
    if (status === 403 || status === "403") return "No tienes permisos para acceder a esta alerta.";
    if (status === 404 || status === "404") return "La alerta no existe o fue eliminada.";
    if (status === 500 || status === "500") return "Error interno al cargar la alerta.";
    return "No se pudo cargar la alerta.";
  }

  function toViewModel(raw, entries, roleNivel, actorId) {
    var canAdd = roleNivel === "N2" || roleNivel === "N3";
    var canApprove = roleNivel === "N3";
    return {
      alerta: raw,
      checklist: [
        { key: "tiempo_modo_lugar", label: "Tiempo, modo y lugar", done: true },
        { key: "modulo", label: "Modulo SED asignado", done: true },
        { key: "estado_emocional", label: "Estado emocional del estudiante", done: true },
        { key: "descripcion", label: "Descripcion de hechos", done: true }
      ],
      timeline: (entries || []).slice().sort(function (a, b) { return new Date(b.timestamp) - new Date(a.timestamp); }),
      permissions: {
        canView: roleNivel === "N2" || roleNivel === "N3" || roleNivel === "N4" || roleNivel === "N5",
        canAddSeguimiento: canAdd,
        canAprobarDespacho: canApprove
      },
      actorId: actorId || null
    };
  }

  function applyRbacViewModel(roleNivel, vm, actorId) {
    if (!vm.permissions.canView) return { blocked403: true };
    if (roleNivel === "N2" && Number(vm.alerta.docente_id) !== Number(actorId)) {
      return { blocked403: true };
    }
    return vm;
  }

  function postSeguimiento(alertaId, payload, tokenOverride) {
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

  function postSeguimientoWithRetry(alertaId, payload) {
    return postSeguimiento(alertaId, payload).then(function (res) {
      if (res.status !== 401) return res;
      return window.AT360.auth.refreshAccessToken().then(function (newAccess) {
        if (!newAccess) return res;
        return postSeguimiento(alertaId, payload, newAccess);
      });
    });
  }

  var provider = {
    load: function (params) {
      var mode = params.mockCase || "real";
      if (mode !== "real") {
        if (mode === "empty") return Promise.resolve({ empty: true });
        return Promise.reject({ code: mode });
      }
      var vm = toViewModel(params.bootstrapAlert, params.bootstrapEntries, params.roleNivel, params.actorId);
      return Promise.resolve(applyRbacViewModel(params.roleNivel, vm, params.actorId));
    },
    addSeguimiento: function (params) {
      return postSeguimientoWithRetry(params.alertaId, params.payload).then(function (res) {
        if (res.ok && res.status === 201) return res.data;
        throw { code: res.status, detail: res.data };
      });
    },
    aprobarDespacho: function (alertaId) {
      var pin = window.prompt("Ingrese su PIN institucional para confirmar esta accion de responsabilidad legal:");
      if (!pin) return Promise.reject({ code: "no_pin" });
      return window.AT360.api.request("/api/v1/alertas/" + alertaId + "/validar/", {
        method: "POST",
        authRequired: true,
        body: JSON.stringify({ pin: pin })
      }).then(function (res) {
        if (res.ok && res.status === 200) return res.data;
        throw { code: res.status, detail: res.data };
      });
    },
    mapError: mapError
  };

  function renderBlocked(container, msg) {
    container.innerHTML = '<section class="bg-white border border-red-200 rounded-sm p-5 text-sm text-red-700">' + msg + "</section>";
  }

  function render(vm) {
    var container = byId("p12Content");
    var rows = vm.timeline.map(function (entry) {
      return '' +
        '<li class="border border-gray-200 rounded-sm p-4">' +
          '<div class="flex items-center justify-between gap-3">' +
            '<p class="text-sm font-semibold text-primary">' + entry.tipo_intervencion + '</p>' +
            '<p class="text-xs text-gray-500">Timestamp servidor: ' + fmt(entry.timestamp) + '</p>' +
          '</div>' +
          '<p class="text-sm text-gray-700 mt-2 whitespace-pre-line">' + entry.observaciones + '</p>' +
        '</li>';
    }).join("");

    var checklist = vm.checklist.map(function (item) {
      var tone = item.done ? "text-emerald-700 bg-emerald-50 border-emerald-200" : "text-amber-700 bg-amber-50 border-amber-200";
      return '<li class="border rounded-sm px-3 py-2 text-sm ' + tone + '">' + item.label + "</li>";
    }).join("");

    var seguimientoForm = vm.permissions.canAddSeguimiento ? (
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<h3 class="text-headline-sm font-semibold text-primary mb-4">Anadir Seguimiento</h3>' +
        '<form id="seguimientoForm" class="space-y-4" novalidate>' +
          '<div class="space-y-1.5">' +
            '<label for="tipoIntervencion" class="text-xs font-bold text-primary uppercase tracking-wider">Tipo de intervencion <span class="text-risk-high">*</span></label>' +
            '<input id="tipoIntervencion" type="text" class="w-full h-11 px-3 border border-gray-200 rounded-sm text-sm focus:ring-1 focus:ring-primary focus:border-primary outline-none" placeholder="Ej: Llamada al acudiente">' +
          '</div>' +
          '<div class="space-y-1.5">' +
            '<label for="observaciones" class="text-xs font-bold text-primary uppercase tracking-wider">Observaciones <span class="text-risk-high">*</span></label>' +
            '<textarea id="observaciones" rows="4" class="w-full px-3 py-2 border border-gray-200 rounded-sm text-sm focus:ring-1 focus:ring-primary focus:border-primary outline-none resize-y" placeholder="Describa la intervencion realizada"></textarea>' +
          '</div>' +
          '<div class="flex justify-end"><button id="saveBtn" type="submit" class="h-11 px-6 bg-primary text-white rounded-sm text-sm font-semibold hover:opacity-90">Guardar entrada</button></div>' +
        '</form>' +
      '</section>'
    ) : "";

    var approveBlock = vm.permissions.canAprobarDespacho ? (
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<div class="flex items-center justify-between gap-3 flex-wrap">' +
          '<div><h3 class="text-headline-sm font-semibold text-primary">Visto Bueno de Coordinador</h3><p class="text-sm text-gray-600 mt-1">Firme digitalmente la validacion para despacho externo.</p></div>' +
          '<button id="aprobarBtn" type="button" class="h-11 px-6 bg-black text-white rounded-sm text-sm font-semibold hover:opacity-90">Aprobar para despacho</button>' +
        '</div>' +
      '</section>'
    ) : "";

    container.innerHTML = '' +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<div class="flex items-start justify-between gap-3 flex-wrap">' +
          '<div class="space-y-1.5">' +
            '<p class="text-xs tracking-widest text-gray-500 uppercase">P-12 · Detalle de Alerta</p>' +
            '<h2 class="text-headline-md font-semibold text-primary">Alerta #' + vm.alerta.id + " · " + vm.alerta.modulo + '</h2>' +
            '<p class="text-sm text-gray-600">Estudiante: ' + vm.alerta.estudiante_nombre + " (ID " + vm.alerta.estudiante_id + ')</p>' +
            '<p class="text-sm text-gray-600">Creador ID: ' + vm.alerta.docente_id + '</p>' +
          '</div>' +
          '<span id="estadoBadge" class="inline-flex items-center px-3 py-1 rounded-sm text-xs font-semibold uppercase tracking-wider ' + statusTone(vm.alerta.estado) + '">' + vm.alerta.estado + "</span>" +
        '</div>' +
        '<div class="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3 text-sm text-gray-700">' +
          '<p><span class="font-semibold text-primary">Nivel de riesgo:</span> ' + vm.alerta.nivel_riesgo + '</p>' +
          '<p><span class="font-semibold text-primary">Fecha de registro:</span> ' + fmt(vm.alerta.created_at) + '</p>' +
          '<p class="md:col-span-2"><span class="font-semibold text-primary">Descripcion:</span> ' + vm.alerta.descripcion + '</p>' +
        "</div>" +
      "</section>" +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<h3 class="text-headline-sm font-semibold text-primary mb-3">Checklist SED (solo lectura)</h3>' +
        '<ul class="grid grid-cols-1 md:grid-cols-2 gap-2">' + checklist + "</ul>" +
      "</section>" +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<div class="flex items-start gap-3">' +
          '<span class="material-symbols-outlined text-[20px] text-primary mt-0.5">gavel</span>' +
          '<p class="text-sm text-gray-700">Los registros de bitacora son inmutables por diseno legal. Una vez guardados, no pueden editarse ni eliminarse. Solo se pueden agregar nuevas entradas.</p>' +
        "</div>" +
      "</section>" +
      seguimientoForm +
      approveBlock +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<h3 class="text-headline-sm font-semibold text-primary mb-4">Bitacora de seguimiento (inmutable)</h3>' +
        '<ul id="timelineList" class="space-y-3">' + (rows || '<li class="text-sm text-gray-500 border border-dashed border-gray-300 rounded-sm p-4">Aun no hay seguimientos registrados.</li>') + "</ul>" +
      "</section>";
  }

  function bindEvents(ctx) {
    var form = byId("seguimientoForm");
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        window.AT360.ui.flash("messageContainer", null);

        var tipo = (byId("tipoIntervencion").value || "").trim();
        var obs = (byId("observaciones").value || "").trim();
        if (tipo.length < 4) {
          window.AT360.ui.flash("messageContainer", "El tipo de intervencion debe tener al menos 4 caracteres.", "warning");
          return;
        }
        if (obs.length < 10) {
          window.AT360.ui.flash("messageContainer", "Las observaciones deben tener al menos 10 caracteres.", "warning");
          return;
        }

        provider.addSeguimiento({
          alertaId: ctx.alertaId,
          payload: { tipo_intervencion: tipo, observaciones: obs }
        }).then(function (created) {
          ctx.vm.timeline.unshift(created);
          if (ctx.vm.alerta.estado === "activa") ctx.vm.alerta.estado = "en_seguimiento";
          render(ctx.vm);
          bindEvents(ctx);
          window.AT360.ui.flash("messageContainer", "Seguimiento agregado correctamente.", "success");
        }).catch(function (err) {
          if (err.code === 401) {
            window.AT360.ui.flash("messageContainer", provider.mapError(401), "error");
            setTimeout(function () { window.location.href = "/"; }, 1200);
            return;
          }
          if (err.code === 403) {
            window.AT360.ui.flash("messageContainer", "No tienes permisos para registrar seguimiento en esta alerta.", "error");
            return;
          }
          if (err.code === 400 && err.detail && err.detail.detail) {
            window.AT360.ui.flash("messageContainer", err.detail.detail, "error");
            return;
          }
          window.AT360.ui.flash("messageContainer", provider.mapError(err.code || 500), "error");
        });
      });
    }

    var aprobarBtn = byId("aprobarBtn");
    if (aprobarBtn) {
      aprobarBtn.addEventListener("click", function () {
        provider.aprobarDespacho(ctx.alertaId).then(function (result) {
          ctx.vm.alerta.estado = "validada";
          render(ctx.vm);
          bindEvents(ctx);
          window.AT360.ui.flash("messageContainer", "Alerta validada correctamente. Hash: " + result.hash_sha256, "success");
        }).catch(function (err) {
          if (err.code === "no_pin") return;
          var msg = err.detail ? (err.detail.detalle || "Error al validar") : "Error al validar";
          window.AT360.ui.flash("messageContainer", msg, "error");
        });
      });
    }
  }

  function init(config) {
    var content = byId("p12Content");
    var payload = window.AT360.auth.getPayload() || {};
    var roleNivel = normalizeRole(payload);
    var actorId = payload.user_id || payload.id || null;

    provider.load({
      alertaId: config.alertaId,
      roleNivel: roleNivel,
      actorId: actorId,
      mockCase: config.mockCase || "real",
      bootstrapAlert: parseJsonScript(config.alertDataId),
      bootstrapEntries: parseJsonScript(config.entriesDataId) || []
    }).then(function (vm) {
      if (vm.empty) {
        content.innerHTML = '<section class="bg-white border border-gray-200 rounded-sm p-5 text-sm text-gray-600">No hay informacion disponible para esta alerta.</section>';
        return;
      }
      if (vm.blocked403) {
        renderBlocked(content, provider.mapError(403));
        return;
      }

      var ctx = {
        vm: vm,
        alertaId: config.alertaId
      };
      render(vm);
      bindEvents(ctx);
    }).catch(function (err) {
      var code = (err && err.code) || 500;
      if (code === 401) {
        window.AT360.ui.flash("messageContainer", provider.mapError(401), "error");
        setTimeout(function () { window.location.href = "/"; }, 1200);
        return;
      }
      renderBlocked(content, provider.mapError(code));
    });
  }

  window.AT360 = window.AT360 || {};
  window.AT360.alertaDetallePage = { init: init, provider: provider };
})(window);
