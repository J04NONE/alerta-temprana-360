(function (window) {
  function byId(id) { return document.getElementById(id); }

  function delay(ms) {
    return new Promise(function (resolve) { setTimeout(resolve, ms); });
  }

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
    if (nivel === 3) return "N3";
    if (nivel === 2) return "N2";
    if (nivel === 1) return "N1";
    if (nivel === 4) return "N4";
    if (nivel === 5) return "N5";
    return "OTHER";
  }

  function maskId(value) {
    var text = String(value || "");
    if (text.length <= 4) return "****";
    return text.slice(0, 2) + "****" + text.slice(-2);
  }

  function formatDate(value) {
    if (!value) return "-";
    return new Date(value).toLocaleString("es-CO", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit"
    });
  }

  function riskBadge(level) {
    var value = String(level || "").toLowerCase();
    if (value === "critico" || value === "crtico" || value === "critico") return "bg-red-100 text-red-700";
    if (value === "alto") return "bg-orange-100 text-orange-700";
    if (value === "medio") return "bg-yellow-100 text-yellow-700";
    return "bg-emerald-100 text-emerald-700";
  }

  function stateTone(estado) {
    var value = String(estado || "").toLowerCase();
    if (value === "activa") return "bg-orange-100 text-orange-700";
    if (value === "en_seguimiento") return "bg-blue-100 text-blue-700";
    if (value === "cerrada") return "bg-gray-200 text-gray-700";
    if (value === "remitida") return "bg-purple-100 text-purple-700";
    return "bg-gray-100 text-gray-700";
  }

  function mapError(status) {
    if (status === 400 || status === "400") return "Solicitud invalida para cargar historial.";
    if (status === 401 || status === "401") return "Tu sesion expiro. Debes iniciar sesion nuevamente.";
    if (status === 403 || status === "403") return "No tienes permisos para ver este historial.";
    if (status === 404 || status === "404") return "No existe historial para este estudiante.";
    if (status === 500 || status === "500") return "Error interno al cargar historial.";
    if (status === "timeout") return "Tiempo de espera agotado. Intenta de nuevo.";
    return "No se pudo cargar el historial.";
  }

  function toViewModel(raw, roleNivel, profile, studentId) {
    var alertas = (raw && raw.alertas) ? raw.alertas : [];
    var timeline = alertas.slice().sort(function (a, b) {
      return new Date(b.timestamp) - new Date(a.timestamp);
    });

    var grouped = {};
    timeline.forEach(function (a) {
      if (!grouped[a.modulo]) grouped[a.modulo] = [];
      grouped[a.modulo].push(a);
    });

    return {
      role: roleNivel,
      student: {
        id: studentId,
        full_name: (profile && profile.full_name) || ("Estudiante #" + studentId),
        masked_id: maskId((profile && profile.id) || studentId),
        email: (profile && profile.email) || "",
        sede_id: (profile && profile.sede_id) || "",
        guardian_name: (profile && profile.guardian_name) || "",
        guardian_email: (profile && profile.guardian_email) || ""
      },
      timeline: timeline,
      alerts_by_modulo: grouped
    };
  }

  function loadAuditPreview() {
    return window.AT360.api.request("/api/v1/auditoria/logs/?modulo=HISTORIAL", {
      method: "GET",
      authRequired: true
    }).then(function (res) {
      if (!res.ok || !Array.isArray(res.data)) return [];
      return res.data.slice(0, 8);
    }).catch(function () {
      return [];
    });
  }

  function loadReal(params) {
    return window.AT360.api.request("/api/v1/estudiantes/" + params.studentId + "/historial/", {
      method: "GET",
      authRequired: true
    }).then(function (res) {
      if (!res.ok) throw { code: res.status };
      return loadAuditPreview().then(function (audit) {
        var vm = toViewModel(res.data, params.roleNivel, params.profile, params.studentId);
        vm.audit_preview = audit;
        return vm;
      });
    });
  }

  var provider = {
    load: function (params) {
      var mode = params.mockCase || "real";
      if (mode === "timeout") {
        return delay(1200).then(function () { throw { code: "timeout" }; });
      }
      if (mode === "400" || mode === "401" || mode === "403" || mode === "404" || mode === "500") {
        return Promise.reject({ code: Number(mode) });
      }
      return loadReal(params).then(function (vm) {
        if (mode === "empty") return { empty: true };
        return vm;
      });
    },
    exportPdf: function (params) {
      var lines = [
        "Historial 360",
        "Estudiante: " + params.vm.student.full_name,
        "ID: " + params.vm.student.masked_id,
        ""
      ];
      params.vm.timeline.forEach(function (a) {
        lines.push([a.modulo, a.estado, a.nivel_riesgo, formatDate(a.timestamp)].join(" | "));
        (a.seguimientos || []).forEach(function (s) {
          lines.push("  - " + s.tipo_intervencion + " | " + formatDate(s.timestamp) + " | " + s.observaciones);
        });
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
      return Promise.resolve();
    },
    mapError: mapError
  };

  function renderBlocked(container, message) {
    container.innerHTML = '<div class="bg-white border border-red-200 rounded-sm p-6 text-red-700 text-sm">' + message + "</div>";
  }

  function renderParent(container, vm) {
    var openAlerts = vm.timeline.filter(function (a) { return String(a.estado).toLowerCase() !== "cerrada"; });
    var rows = openAlerts.map(function (a) {
      return '<li class="border border-gray-200 rounded-sm p-3 flex justify-between gap-3">' +
        '<span class="font-medium">' + a.modulo + " · #" + a.id + '</span>' +
        '<span class="text-xs px-2 py-1 rounded-sm ' + riskBadge(a.nivel_riesgo) + '">' + a.nivel_riesgo + "</span>" +
      "</li>";
    }).join("");
    container.innerHTML =
      '<section class="bg-white border border-gray-200 rounded-sm p-5">' +
        '<h3 class="text-base font-semibold text-primary mb-3">Estado actual de alertas abiertas</h3>' +
        '<ul class="space-y-2">' + (rows || '<li class="text-sm text-gray-500">No hay alertas abiertas visibles.</li>') + "</ul>" +
      "</section>";
  }

  function renderFull(container, vm) {
    var chronologicalAlerts = vm.timeline.map(function (a) {
      var followups = (a.seguimientos || []).map(function (s) {
        return '<li class="py-2 border-b border-gray-100 last:border-b-0 text-sm text-gray-700">' +
          '<span class="font-semibold text-gray-900">' + s.tipo_intervencion + "</span> · " + formatDate(s.timestamp) +
          '<div class="text-gray-600 mt-1">' + s.observaciones + "</div>" +
        "</li>";
      }).join("");
      return '' +
        '<li class="border border-gray-200 rounded-sm p-4">' +
          '<button type="button" class="w-full text-left flex items-start justify-between gap-3 historial-case-toggle" data-case-id="' + a.id + '">' +
            '<div class="min-w-0">' +
              '<p class="text-sm font-semibold text-black">' + a.modulo + " · Caso #" + a.id + '</p>' +
              '<p class="text-sm text-gray-600 mt-1">' + formatDate(a.timestamp) + "</p>" +
            "</div>" +
            '<div class="flex items-center gap-2">' +
              '<span class="text-xs px-2 py-1 rounded-sm ' + stateTone(a.estado) + '">' + a.estado + '</span>' +
              '<span class="text-xs px-2 py-1 rounded-sm ' + riskBadge(a.nivel_riesgo) + '">' + a.nivel_riesgo + "</span>" +
              '<span class="material-symbols-outlined text-gray-400">expand_more</span>' +
            "</div>" +
          "</button>" +
          '<div id="case-detail-' + a.id + '" class="hidden mt-3 pt-3 border-t border-gray-200">' +
            '<p class="text-sm text-gray-700"><span class="font-semibold text-gray-900">Descripcion:</span> ' + (a.descripcion || "-") + "</p>" +
            '<div class="mt-3"><p class="text-xs tracking-widest uppercase text-gray-500 mb-2">Seguimientos</p><ul>' +
            (followups || '<li class="text-sm text-gray-500 py-1">Sin seguimientos registrados.</li>') +
            "</ul></div>" +
          "</div>" +
        "</li>";
    }).join("");

    var audit = (vm.audit_preview || []).map(function (a) {
      return '<li class="text-xs text-gray-700 py-1 border-b border-gray-100 last:border-b-0">' +
        formatDate(a.timestamp) + " · " + a.actor_correo + " · " + a.evento +
      "</li>";
    }).join("");

    container.innerHTML = '' +
      '<section class="bg-white border border-gray-200 rounded-sm p-6">' +
        '<h3 class="text-4xl font-bold text-black">' + vm.student.full_name + "</h3>" +
        '<div class="mt-4 grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-3 text-gray-700">' +
          '<p><span class="font-semibold text-gray-900">ID:</span> ' + vm.student.masked_id + "</p>" +
          '<p><span class="font-semibold text-gray-900">Sede ID:</span> ' + (vm.student.sede_id || "-") + "</p>" +
          '<p class="md:col-span-2"><span class="font-semibold text-gray-900">Correo:</span> ' + (vm.student.email || "-") + "</p>" +
          '<p class="md:col-span-2"><span class="font-semibold text-gray-900">Apoderado:</span> ' + (vm.student.guardian_name || "-") + "</p>" +
          '<p class="md:col-span-2"><span class="font-semibold text-gray-900">Correo Apoderado:</span> ' + (vm.student.guardian_email || "-") + "</p>" +
        "</div>" +
      "</section>" +
      '<div class="grid grid-cols-1 lg:grid-cols-[2fr_1fr] gap-4 mt-4">' +
        '<section class="bg-white border border-gray-200 rounded-sm">' +
          '<div class="border-b border-gray-200 px-4 py-3 text-xs tracking-widest uppercase text-gray-600 font-semibold">Intervenciones y Apoyo</div>' +
          '<div class="p-4"><ul class="space-y-3">' + (chronologicalAlerts || '<li class="text-sm text-gray-500">No hay alertas registradas para este estudiante.</li>') + "</ul></div>" +
        "</section>" +
        '<aside class="space-y-4">' +
          '<section class="bg-white border border-gray-200 rounded-sm p-4">' +
            '<h4 class="text-xs tracking-widest uppercase text-gray-600 font-semibold mb-3">Log de Acceso (RB-29)</h4>' +
            '<ul>' + (audit || '<li class="text-xs text-gray-500">Sin registros recientes.</li>') + "</ul>" +
          "</section>" +
        "</aside>" +
      "</div>";
  }

  function initPage(config) {
    var container = byId("historialContent");
    var messageContainer = "historialMessage";
    var exportBtn = byId("exportPdfBtn");
    var payload = window.AT360.auth.getPayload();
    var roleNivel = normalizeRole(payload);
    var profile = parseJsonScript(config.studentProfileDataId);

    if ((!payload || roleNivel === "OTHER") && config.demoRole) roleNivel = config.demoRole;

    provider.load({
      studentId: config.studentId,
      roleNivel: roleNivel,
      profile: profile,
      mockCase: config.mockCase
    }).then(function (vm) {
      if (vm.empty) {
        container.innerHTML = '<div class="bg-white border border-gray-200 rounded-sm p-6 text-gray-600 text-sm">Sin historial disponible para este estudiante.</div>';
        return;
      }
      config.vm = vm;
      if (roleNivel === "N1") renderParent(container, vm);
      else renderFull(container, vm);

      container.querySelectorAll(".historial-case-toggle").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var id = btn.getAttribute("data-case-id");
          var node = byId("case-detail-" + id);
          if (!node) return;
          node.classList.toggle("hidden");
        });
      });
    }).catch(function (err) {
      var code = (err && err.code) || "500";
      if (code === 401 || code === "401") {
        window.AT360.ui.flash(messageContainer, provider.mapError(401), "error");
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
          vm: config.vm
        }).then(function () {
          window.AT360.ui.flash(messageContainer, "Documento generado correctamente.", "success");
        }).catch(function () {
          window.AT360.ui.flash(messageContainer, "No se pudo exportar. Intentalo nuevamente.", "error");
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
