(function (window) {
  function byId(id) { return document.getElementById(id); }
  function delay(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }

  function normalizeRole() {
    var payload = window.AT360.auth.getPayload();
    var nivel = payload && payload.nivel_acceso ? Number(payload.nivel_acceso) : 0;
    if (nivel === 2) return "N2";
    if (nivel === 3) return "N3";
    if (nivel === 4) return "N4";
    return "OTHER";
  }

  function fmt(dateLike) {
    return new Date(dateLike).toLocaleString("es-CO", {
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"
    });
  }

  function statusTone(status) {
    if (status === "activa") return "bg-amber-100 text-amber-700";
    if (status === "en_seguimiento") return "bg-blue-100 text-blue-700";
    if (status === "cerrada") return "bg-emerald-100 text-emerald-700";
    if (status === "remitida") return "bg-purple-100 text-purple-700";
    return "bg-gray-100 text-gray-700";
  }

  var RAW = {
    alerta: {
      id: 12,
      modulo: "MOD-03",
      estado: "activa",
      nivel_riesgo: "alto",
      descripcion: "Reporte de situación de convivencia en aula. Se requiere seguimiento de coordinación.",
      estudiante_id: 5,
      estudiante_nombre: "Mateo Rodriguez Silva",
      sede_id: 1,
      docente_id: 2,
      creado_por: "Docente N2",
      created_at: "2026-05-21T10:00:00Z",
      updated_at: "2026-05-21T10:00:00Z"
    },
    checklist_sed: [
      { key: "tiempo_modo_lugar", label: "Tiempo, modo y lugar", done: true },
      { key: "modulo", label: "Módulo SED asignado", done: true },
      { key: "estado_emocional", label: "Estado emocional del estudiante", done: true },
      { key: "descripcion", label: "Descripción de hechos", done: true }
    ],
    timeline: [
      { id: 91, actor_id: 2, tipo_intervencion: "Llamada al acudiente", observaciones: "Se contactó al padre. Confirmó conocimiento de la situación.", timestamp: "2026-05-21T10:30:00Z" }
    ],
    assigned_for_n2: [5, 8, 11]
  };

  function toViewModel(raw, roleNivel, actorId) {
    var canAdd = roleNivel === "N2" || roleNivel === "N3";
    var canApprove = roleNivel === "N3";
    var readOnly = roleNivel === "N4";
    return {
      alerta: raw.alerta,
      checklist: raw.checklist_sed,
      timeline: raw.timeline.slice().sort(function (a, b) { return new Date(b.timestamp) - new Date(a.timestamp); }),
      permissions: {
        canView: roleNivel === "N2" || roleNivel === "N3" || roleNivel === "N4",
        canAddSeguimiento: canAdd,
        canAprobarDespacho: canApprove,
        readOnly: readOnly
      },
      actorId: actorId || null
    };
  }

  function applyRbacViewModel(roleNivel, vm) {
    if (!vm.permissions.canView) return { blocked403: true };
    if (roleNivel === "N2" && RAW.assigned_for_n2.indexOf(Number(vm.alerta.estudiante_id)) === -1) {
      return { blocked403: true };
    }
    return vm;
  }

  function mapError(status) {
    if (status === "400") return "Solicitud inválida para cargar la alerta.";
    if (status === "401") return "Tu sesión expiró. Inicia sesión nuevamente.";
    if (status === "403") return "No tienes permisos para acceder a esta alerta.";
    if (status === "404") return "La alerta no existe o fue eliminada.";
    if (status === "500") return "Error interno al cargar la alerta.";
    if (status === "timeout") return "Tiempo de espera agotado. Intenta de nuevo.";
    return "No se pudo cargar la alerta.";
  }

  var provider = {
    load: function (params) {
      var scenario = params.mockCase || "ok";
      return delay(220).then(function () {
        if (scenario !== "ok") {
          if (scenario === "empty") return { empty: true };
          throw { code: scenario };
        }
        var vm = toViewModel(RAW, params.roleNivel, params.actorId);
        return applyRbacViewModel(params.roleNivel, vm);
      });
    },
    addSeguimiento: function (params) {
      if (params.mockCase && params.mockCase !== "ok") return Promise.reject({ code: params.mockCase });
      return delay(300).then(function () {
        var now = new Date().toISOString();
        return {
          id: Math.floor(Math.random() * 9000) + 1000,
          actor_id: params.actorId || 0,
          tipo_intervencion: params.payload.tipo_intervencion,
          observaciones: params.payload.observaciones,
          timestamp: now
        };
      });
    },
    aprobarDespacho: function (params) {
      if (params.mockCase && params.mockCase !== "ok") return Promise.reject({ code: params.mockCase });
      return delay(280).then(function () {
        return {
          estado: "remitida",
          updated_at: new Date().toISOString()
        };
      });
    },
    mapError: mapError,
    toViewModel: toViewModel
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
        '<h3 class="text-headline-sm font-semibold text-primary mb-4">Añadir Seguimiento</h3>' +
        '<form id="seguimientoForm" class="space-y-4" novalidate>' +
          '<div class="space-y-1.5">' +
            '<label for="tipoIntervencion" class="text-xs font-bold text-primary uppercase tracking-wider">Tipo de intervención <span class="text-risk-high">*</span></label>' +
            '<input id="tipoIntervencion" type="text" class="w-full h-11 px-3 border border-gray-200 rounded-sm text-sm focus:ring-1 focus:ring-primary focus:border-primary outline-none" placeholder="Ej: Llamada al acudiente">' +
          '</div>' +
          '<div class="space-y-1.5">' +
            '<label for="observaciones" class="text-xs font-bold text-primary uppercase tracking-wider">Observaciones <span class="text-risk-high">*</span></label>' +
            '<textarea id="observaciones" rows="4" class="w-full px-3 py-2 border border-gray-200 rounded-sm text-sm focus:ring-1 focus:ring-primary focus:border-primary outline-none resize-y" placeholder="Describa la intervención realizada"></textarea>' +
          '</div>' +
          '<div class="flex justify-end"><button id="saveBtn" type="submit" class="h-11 px-6 bg-primary text-white rounded-sm text-sm font-semibold hover:opacity-90">Guardar entrada</button></div>' +
        '</form>' +
      '</section>'
    ) : "";

    var approveBlock = vm.permissions.canAprobarDespacho ? (
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<div class="flex items-center justify-between gap-3 flex-wrap">' +
          '<div><h3 class="text-headline-sm font-semibold text-primary">Visto Bueno de Coordinador</h3><p class="text-sm text-gray-600 mt-1">Esta acción remite el caso para despacho institucional.</p></div>' +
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
            '<p class="text-sm text-gray-600">Sede: ' + vm.alerta.sede_id + " · Creador: " + vm.alerta.creado_por + '</p>' +
          '</div>' +
          '<span id="estadoBadge" class="inline-flex items-center px-3 py-1 rounded-sm text-xs font-semibold uppercase tracking-wider ' + statusTone(vm.alerta.estado) + '">' + vm.alerta.estado + "</span>" +
        '</div>' +
        '<div class="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3 text-sm text-gray-700">' +
          '<p><span class="font-semibold text-primary">Nivel de riesgo:</span> ' + vm.alerta.nivel_riesgo + '</p>' +
          '<p><span class="font-semibold text-primary">Fecha de registro:</span> ' + fmt(vm.alerta.created_at) + '</p>' +
          '<p class="md:col-span-2"><span class="font-semibold text-primary">Descripción:</span> ' + vm.alerta.descripcion + '</p>' +
        "</div>" +
      "</section>" +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<h3 class="text-headline-sm font-semibold text-primary mb-3">Checklist SED (solo lectura)</h3>' +
        '<ul class="grid grid-cols-1 md:grid-cols-2 gap-2">' + checklist + "</ul>" +
      "</section>" +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<div class="flex items-start gap-3">' +
          '<span class="material-symbols-outlined text-[20px] text-primary mt-0.5">gavel</span>' +
          '<p class="text-sm text-gray-700">Los registros de bitácora son inmutables por diseño legal. Una vez guardados, no pueden editarse ni eliminarse. Solo se pueden agregar nuevas entradas.</p>' +
        "</div>" +
      "</section>" +
      seguimientoForm +
      approveBlock +
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<h3 class="text-headline-sm font-semibold text-primary mb-4">Bitácora de seguimiento (inmutable)</h3>' +
        '<ul id="timelineList" class="space-y-3">' + (rows || '<li class="text-sm text-gray-500 border border-dashed border-gray-300 rounded-sm p-4">Aún no hay seguimientos registrados.</li>') + "</ul>" +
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
          window.AT360.ui.flash("messageContainer", "El tipo de intervención debe tener al menos 4 caracteres.", "warning");
          return;
        }
        if (obs.length < 10) {
          window.AT360.ui.flash("messageContainer", "Las observaciones deben tener al menos 10 caracteres.", "warning");
          return;
        }

        provider.addSeguimiento({
          alertaId: ctx.alertaId,
          roleNivel: ctx.roleNivel,
          actorId: ctx.actorId,
          payload: { tipo_intervencion: tipo, observaciones: obs },
          mockCase: ctx.mockCase
        }).then(function (created) {
          ctx.vm.timeline.unshift(created);
          if (ctx.vm.alerta.estado === "activa") ctx.vm.alerta.estado = "en_seguimiento";
          render(ctx.vm);
          bindEvents(ctx);
          window.AT360.ui.flash("messageContainer", "Seguimiento agregado correctamente.", "success");
        }).catch(function (err) {
          window.AT360.ui.flash("messageContainer", provider.mapError((err && err.code) || "500"), "error");
        });
      });
    }

    var aprobarBtn = byId("aprobarBtn");
    if (aprobarBtn) {
      aprobarBtn.addEventListener("click", function () {
        var ok = window.confirm("¿Seguro que deseas aprobar la alerta para despacho?");
        if (!ok) return;
        provider.aprobarDespacho({
          alertaId: ctx.alertaId,
          roleNivel: ctx.roleNivel,
          mockCase: ctx.mockCase
        }).then(function (result) {
          ctx.vm.alerta.estado = result.estado;
          render(ctx.vm);
          bindEvents(ctx);
          window.AT360.ui.flash("messageContainer", "Alerta aprobada para despacho.", "success");
        }).catch(function (err) {
          window.AT360.ui.flash("messageContainer", provider.mapError((err && err.code) || "500"), "error");
        });
      });
    }
  }

  function init(config) {
    var content = byId("p12Content");
    var payload = window.AT360.auth.getPayload() || {};
    var roleNivel = normalizeRole();
    var actorId = payload.user_id || payload.id || null;

    provider.load({
      alertaId: config.alertaId,
      roleNivel: roleNivel,
      actorId: actorId,
      sedeId: payload.sede_id || null,
      mockCase: config.mockCase || "ok"
    }).then(function (vm) {
      if (vm.empty) {
        content.innerHTML = '<section class="bg-white border border-gray-200 rounded-sm p-5 text-sm text-gray-600">No hay información disponible para esta alerta.</section>';
        return;
      }
      if (vm.blocked403) {
        renderBlocked(content, provider.mapError("403"));
        return;
      }
      var ctx = {
        vm: vm,
        alertaId: config.alertaId,
        roleNivel: roleNivel,
        actorId: actorId,
        mockCase: config.mockCase || "ok"
      };
      render(vm);
      bindEvents(ctx);
    }).catch(function (err) {
      var code = (err && err.code) || "500";
      if (code === "401") {
        window.AT360.ui.flash("messageContainer", provider.mapError("401"), "error");
        setTimeout(function () { window.location.href = "/"; }, 1200);
        return;
      }
      renderBlocked(content, provider.mapError(code));
    });
  }

  window.AT360 = window.AT360 || {};
  window.AT360.alertaDetallePage = { init: init, provider: provider };
})(window);
