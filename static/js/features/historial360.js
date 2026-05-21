(function (window) {
  function delay(ms) {
    return new Promise(function (resolve) { setTimeout(resolve, ms); });
  }

  function maskId(value) {
    var text = String(value || "");
    if (text.length < 5) return "****";
    return text.slice(0, 3) + "****" + text.slice(-2);
  }

  function normalizeRole(payload) {
    var nivel = payload && payload.nivel_acceso ? Number(payload.nivel_acceso) : 0;
    if (nivel === 3) return "N3";
    if (nivel === 2) return "N2";
    if (nivel === 1) return "N1";
    return "OTHER";
  }

  function riskBadge(level) {
    if (level === "Crítico") return "bg-red-100 text-red-700";
    if (level === "Alto") return "bg-orange-100 text-orange-700";
    if (level === "Medio") return "bg-yellow-100 text-yellow-700";
    return "bg-emerald-100 text-emerald-700";
  }

  var RAW = {
    student: {
      id: "MAT-2023-8942",
      full_name: "Mateo Rodriguez Silva",
      course: "3° Medio A",
      guardian_name: "Carmen Silva (Madre)",
      guardian_phone: "+56 9 8765 4321",
      sede_id: 1
    },
    alerts: [
      { id: 109, modulo: "MOD-01", estado: "Activa", nivel_riesgo: "Crítico", timestamp: "2026-05-20T09:20:00Z", descripcion: "Situación de agresión reportada en patio.", visible_to_parent: false },
      { id: 108, modulo: "MOD-06", estado: "Cerrada", nivel_riesgo: "Medio", timestamp: "2026-05-10T12:10:00Z", descripcion: "Acompañamiento por posible rezago académico.", visible_to_parent: true },
      { id: 103, modulo: "MOD-04", estado: "Activa", nivel_riesgo: "Alto", timestamp: "2026-04-25T14:30:00Z", descripcion: "Conducta de riesgo detectada por docente.", visible_to_parent: true }
    ],
    seguimientos: {
      109: [
        { tipo: "Derivación Psicosocial", fecha: "2026-05-20T11:30:00Z", observaciones: "Se activó protocolo de atención prioritaria." },
        { tipo: "Llamada a Apoderado", fecha: "2026-05-20T13:00:00Z", observaciones: "Sin respuesta inicial, se agenda segundo contacto." }
      ],
      108: [
        { tipo: "Tutoría Académica", fecha: "2026-05-11T09:00:00Z", observaciones: "Plan de reforzamiento aceptado por familia." }
      ],
      103: [
        { tipo: "Entrevista", fecha: "2026-04-26T08:45:00Z", observaciones: "Docente jefe informa mejoras parciales." }
      ]
    },
    notifications: [
      { timestamp: "2026-05-20T14:00:00Z", text: "Se registró una alerta abierta y se inició seguimiento." },
      { timestamp: "2026-04-26T09:00:00Z", text: "Se agendó entrevista de acompañamiento." }
    ],
    audit_preview: [
      { at: "2026-05-20T14:32:00Z", actor: "J.Perez", action: "Lectura" },
      { at: "2026-05-20T09:15:00Z", actor: "A.Gomez", action: "Export PDF" },
      { at: "2026-05-19T11:00:00Z", actor: "M.Gonzalez", action: "Lectura" }
    ],
    assigned_students_n2: [1, 2, 5, 8]
  };

  function applyRbacViewModel(roleNivel, vm, studentId) {
    if (roleNivel === "N3") return vm;
    if (roleNivel === "N2") return RAW.assigned_students_n2.indexOf(Number(studentId)) === -1 ? { blocked403: true } : vm;
    if (roleNivel === "N1") {
      var parentAlerts = vm.timeline.filter(function (item) {
        return item.estado === "Activa" && item.visible_to_parent;
      }).map(function (item) {
        return { id: item.id, modulo: item.modulo, estado: item.estado, nivel_riesgo: item.nivel_riesgo, timestamp: item.timestamp };
      });
      return { role: roleNivel, student: vm.student, open_alert_status: parentAlerts, notifications: vm.notifications };
    }
    return { blocked403: true };
  }

  function toViewModel(raw, roleNivel) {
    var timeline = raw.alerts.slice().sort(function (a, b) { return new Date(b.timestamp) - new Date(a.timestamp); });
    return {
      role: roleNivel,
      student: {
        full_name: raw.student.full_name,
        masked_id: maskId(raw.student.id),
        course: raw.student.course,
        guardian_name: raw.student.guardian_name,
        guardian_phone: raw.student.guardian_phone
      },
      timeline: timeline,
      seguimientos_by_alerta: raw.seguimientos,
      notifications: raw.notifications,
      audit_preview: raw.audit_preview
    };
  }

  function mapError(status) {
    if (status === "400") return "Solicitud inválida para cargar historial.";
    if (status === "401") return "Tu sesión expiró. Debes iniciar sesión nuevamente.";
    if (status === "403") return "No tienes permisos para ver este historial.";
    if (status === "500") return "Error interno al cargar historial.";
    if (status === "timeout") return "Tiempo de espera agotado. Intenta de nuevo.";
    return "No se pudo cargar el historial.";
  }

  var provider = {
    load: function (params) {
      var scenario = params.mockCase || "ok";
      if (scenario !== "ok") {
        return delay(500).then(function () {
          if (scenario === "empty") return { empty: true };
          if (scenario === "timeout") return delay(2500).then(function () { throw { code: "timeout" }; });
          throw { code: scenario };
        });
      }
      return delay(250).then(function () {
        var vm = toViewModel(RAW, params.roleNivel);
        return applyRbacViewModel(params.roleNivel, vm, params.studentId);
      });
    },
    exportPdf: function (params) {
      return delay(700).then(function () {
        if (params.mockCase === "timeout") throw { code: "timeout" };
        var lines = ["Historial 360", "Estudiante: " + params.vm.student.full_name, "ID: " + params.vm.student.masked_id, ""];
        params.vm.timeline.forEach(function (a) {
          lines.push([a.modulo, a.estado, a.nivel_riesgo, new Date(a.timestamp).toLocaleString()].join(" | "));
        });
        var blob = new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = "historial-360-" + params.studentId + ".txt";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      });
    },
    mapError: mapError
  };

  function formatDate(value) {
    return new Date(value).toLocaleString("es-CO", {
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"
    });
  }

  function renderBlocked(container, message) {
    container.innerHTML = '<div class="bg-white border border-red-200 rounded-sm p-6 text-red-700 text-sm">' + message + "</div>";
  }

  function renderParent(container, vm) {
    var rows = vm.open_alert_status.map(function (a) {
      return '<li class="border border-gray-200 rounded-sm p-3 flex justify-between gap-3"><span class="font-medium">' + a.modulo + '</span><span class="text-xs px-2 py-1 rounded-sm ' + riskBadge(a.nivel_riesgo) + '">' + a.nivel_riesgo + "</span></li>";
    }).join("");
    var notifications = vm.notifications.map(function (n) {
      return '<li class="text-sm text-gray-700 py-2 border-b border-gray-100 last:border-b-0">' + formatDate(n.timestamp) + " · " + n.text + "</li>";
    }).join("");
    container.innerHTML = '' +
      '<section class="bg-white border border-gray-200 rounded-sm p-5"><h3 class="text-base font-semibold text-primary mb-3">Estado actual de alertas abiertas</h3><ul class="space-y-2">' + (rows || '<li class="text-sm text-gray-500">No hay alertas abiertas visibles.</li>') + "</ul></section>" +
      '<section class="bg-white border border-gray-200 rounded-sm p-5 mt-4"><h3 class="text-base font-semibold text-primary mb-3">Notificaciones</h3><ul>' + (notifications || '<li class="text-sm text-gray-500">No hay notificaciones.</li>') + "</ul></section>";
  }

  function renderFull(container, vm) {
    var audit = vm.audit_preview.map(function (a) {
      return '<li class="text-xs text-gray-700 py-1 border-b border-gray-100 last:border-b-0">' + formatDate(a.at) + " · " + a.actor + " · " + a.action + "</li>";
    }).join("");

    var chronologicalAlerts = vm.timeline
      .filter(function (a) { return a.estado === "Activa" || a.estado === "Cerrada"; })
      .sort(function (a, b) { return new Date(b.timestamp) - new Date(a.timestamp); })
      .map(function (a) {
        var stateTone = a.estado === "Activa" ? "bg-orange-100 text-orange-700" : "bg-gray-200 text-gray-700";
        var followups = (vm.seguimientos_by_alerta[a.id] || []).map(function (s) {
          return '<li class="py-2 border-b border-gray-100 last:border-b-0 text-sm text-gray-700"><span class="font-semibold text-gray-900">' + s.tipo + "</span> · " + formatDate(s.fecha) + '<div class="text-gray-600 mt-1">' + s.observaciones + "</div></li>";
        }).join("");
        return '' +
          '<li class="border border-gray-200 rounded-sm p-4">' +
          '<button type="button" class="w-full text-left flex items-start justify-between gap-3 historial-case-toggle" data-case-id="' + a.id + '">' +
          '<div class="min-w-0"><p class="text-sm font-semibold text-black">' + a.modulo + " · Caso #" + a.id + '</p><p class="text-sm text-gray-600 mt-1">' + formatDate(a.timestamp) + "</p></div>" +
          '<div class="flex items-center gap-2"><span class="text-xs px-2 py-1 rounded-sm ' + stateTone + '">' + a.estado + '</span><span class="text-xs px-2 py-1 rounded-sm ' + riskBadge(a.nivel_riesgo) + '">' + a.nivel_riesgo + '</span><span class="material-symbols-outlined text-gray-400">expand_more</span></div>' +
          "</button>" +
          '<div id="case-detail-' + a.id + '" class="hidden mt-3 pt-3 border-t border-gray-200"><p class="text-sm text-gray-700"><span class="font-semibold text-gray-900">Descripción:</span> ' + a.descripcion + '</p><div class="mt-3"><p class="text-xs tracking-widest uppercase text-gray-500 mb-2">Seguimientos</p><ul>' + (followups || '<li class="text-sm text-gray-500 py-1">Sin seguimientos registrados.</li>') + "</ul></div></div>" +
          "</li>";
      }).join("");

    container.innerHTML = '' +
      '<section class="bg-white border border-gray-200 rounded-sm p-6">' +
      '<h3 class="text-4xl font-bold text-black">' + vm.student.full_name + "</h3>" +
      '<div class="mt-4 grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-3 text-gray-700">' +
      '<p><span class="font-semibold text-gray-900">ID:</span> ' + vm.student.masked_id + "</p>" +
      '<p><span class="font-semibold text-gray-900">Curso:</span> ' + vm.student.course + "</p>" +
      '<p><span class="font-semibold text-gray-900">F. Nacimiento:</span> 15/04/2007 (16 años)</p>' +
      '<p><span class="font-semibold text-gray-900">Dirección:</span> Av. Providencia 1234, Depto 45</p>' +
      '<p class="md:col-span-2"><span class="font-semibold text-gray-900">Apoderado:</span> ' + vm.student.guardian_name + "</p>" +
      '<p class="md:col-span-2"><span class="font-semibold text-gray-900">Contacto:</span> ' + vm.student.guardian_phone + "</p>" +
      "</div>" +
      '<div class="mt-4"><span class="border border-red-300 text-red-700 px-2 py-1 text-[10px] tracking-widest uppercase">Riesgo Crítico</span></div>' +
      "</section>" +
      '<div class="grid grid-cols-1 lg:grid-cols-[2fr_1fr] gap-4 mt-4">' +
      '<section class="bg-white border border-gray-200 rounded-sm">' +
      '<div class="border-b border-gray-200 px-4 py-3 text-xs tracking-widest uppercase text-gray-600 font-semibold">Intervenciones y Apoyo</div>' +
      '<div class="p-4"><ul class="space-y-3">' + (chronologicalAlerts || '<li class="text-sm text-gray-500">No hay alertas registradas para este estudiante.</li>') + "</ul></div>" +
      "</section>" +
      '<aside class="space-y-4"><section class="bg-white border border-gray-200 rounded-sm p-4"><h4 class="text-xs tracking-widest uppercase text-gray-600 font-semibold mb-3">Log de Acceso (RB-29)</h4><ul>' + audit + '</ul><a href="#" class="text-sm text-blue-600 inline-block mt-3">Ver historial completo</a></section></aside>' +
      "</div>";
  }

  function initPage(config) {
    var container = document.getElementById("historialContent");
    var messageContainer = "historialMessage";
    var exportBtn = document.getElementById("exportPdfBtn");
    var payload = window.AT360.auth.getPayload();
    var roleNivel = normalizeRole(payload);
    if ((!payload || roleNivel === "OTHER") && config.demoRole) roleNivel = config.demoRole;
    if ((!payload || roleNivel === "OTHER") && !config.demoRole) roleNivel = "N3";

    provider.load({
      studentId: config.studentId,
      roleNivel: roleNivel,
      sedeId: payload && payload.sede_id,
      mockCase: config.mockCase
    }).then(function (vm) {
      if (vm.empty) {
        container.innerHTML = '<div class="bg-white border border-gray-200 rounded-sm p-6 text-gray-600 text-sm">Sin historial disponible para este estudiante.</div>';
        return;
      }
      if (vm.blocked403) {
        renderBlocked(container, provider.mapError("403"));
        return;
      }

      config.vm = vm;
      if (roleNivel === "N1") renderParent(container, vm);
      else renderFull(container, vm);

      container.querySelectorAll(".historial-case-toggle").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var id = btn.getAttribute("data-case-id");
          var node = document.getElementById("case-detail-" + id);
          if (!node) return;
          node.classList.toggle("hidden");
        });
      });
    }).catch(function (err) {
      var code = (err && err.code) || "500";
      if (code === "401") {
        window.AT360.ui.flash(messageContainer, provider.mapError("401"), "error");
        setTimeout(function () { window.location.href = "/"; }, 1200);
        return;
      }
      window.AT360.ui.flash(messageContainer, provider.mapError(code), "error");
      renderBlocked(container, provider.mapError(code));
    });

    if (exportBtn) {
      exportBtn.addEventListener("click", function () {
        if (!config.vm || roleNivel === "N1") return;
        exportBtn.disabled = true;
        exportBtn.classList.add("opacity-60");
        window.AT360.ui.flash(messageContainer, "Generando documento...", "warning");
        provider.exportPdf({
          studentId: config.studentId,
          roleNivel: roleNivel,
          vm: config.vm,
          mockCase: config.mockCaseExport
        }).then(function () {
          window.AT360.ui.flash(messageContainer, "Documento generado correctamente.", "success");
        }).catch(function () {
          window.AT360.ui.flash(messageContainer, "No se pudo exportar. Inténtalo nuevamente.", "error");
        }).finally(function () {
          exportBtn.disabled = false;
          exportBtn.classList.remove("opacity-60");
        });
      });
    }
  }

  window.AT360 = window.AT360 || {};
  window.AT360.historial360 = { initPage: initPage, provider: provider };
})(window);
