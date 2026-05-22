(function () {
  "use strict";

  var API = {
    notificaciones: "/api/v1/notificaciones/",
  };

  var TIPO_ICON_CLASS = {
    nueva_alerta: "alert",
    caso_escalado: "escalation",
    confirmacion_requerida: "confirm",
    handoff_pendiente: "handoff",
    revocacion_acceso: "revoke",
  };

  var TIPO_ICON_NAME = {
    nueva_alerta: "notification_important",
    caso_escalado: "trending_up",
    confirmacion_requerida: "assignment_turned_in",
    handoff_pendiente: "swap_horiz",
    revocacion_acceso: "block",
  };

  var TIPO_LABEL = {
    nueva_alerta: "Nueva Alerta",
    caso_escalado: "Caso Escalado",
    confirmacion_requerida: "Confirmaci\u00f3n Requerida",
    handoff_pendiente: "Hand-off Pendiente",
    revocacion_acceso: "Revocaci\u00f3n de Acceso",
  };

  var state = {
    notificaciones: [],
    no_leidas: 0,
    filter: "todas",
    tipo: "",
  };

  function getToken() { return AT360.auth.getAccessToken(); }

  function api(url, options) {
    return AT360.api.request(url, options);
  }

  function mostrarError(msg) {
    document.getElementById("errorMessage").textContent = msg;
    document.getElementById("errorContainer").classList.remove("hidden");
  }

  function renderStats(stats) {
    var bar = document.getElementById("statsBar");
    bar.innerHTML =
      '<div class="stat-card stat-total"><div class="stat-value">' + stats.total + '</div><div class="stat-label">Total</div></div>' +
      '<div class="stat-card stat-no-leidas"><div class="stat-value">' + stats.no_leidas + '</div><div class="stat-label">No le\u00eddas</div></div>' +
      '<div class="stat-card stat-hoy"><div class="stat-value">' + stats.hoy + '</div><div class="stat-label">Hoy</div></div>';
  }

  function renderNotificaciones(notificaciones) {
    var list = document.getElementById("notifList");
    if (!notificaciones || notificaciones.length === 0) {
      list.innerHTML =
        '<div class="empty-state">' +
        '<span class="material-symbols-outlined">inbox</span>' +
        '<p>No hay notificaciones</p>' +
        '</div>';
      return;
    }

    var html = "";
    notificaciones.forEach(function (n) {
      var tipoClass = TIPO_ICON_CLASS[n.tipo] || "alert";
      var iconName = TIPO_ICON_NAME[n.tipo] || "notifications";
      var tipoLabel = TIPO_LABEL[n.tipo] || n.tipo;
      var isUnread = !n.leida;
      var tipoTag = n.tipo;

      html +=
        '<div class="notif-item ' + (isUnread ? "unread" : "read") + '" data-id="' + n.id + '" data-link="' + (n.link || "") + '">' +
        '<div class="ni-type-icon ' + tipoClass + '">' +
        '<span class="material-symbols-outlined" style="font-size:18px">' + iconName + '</span>' +
        '</div>' +
        '<div class="ni-body">' +
        '<div class="ni-title">' + AT360.util.escapeHtml(n.titulo) + '</div>';
      if (n.mensaje) {
        html += '<div class="ni-message">' + AT360.util.escapeHtml(n.mensaje) + '</div>';
      }
      html +=
        '<div class="ni-meta">' +
        '<span class="ni-tipo-tag ' + tipoTag + '">' + AT360.util.escapeHtml(tipoLabel) + '</span>' +
        '<span class="ni-time">' + AT360.util.timeAgo(n.timestamp) + '</span>' +
        '</div>' +
        '</div>' +
        '</div>';
    });
    list.innerHTML = html;

    list.querySelectorAll(".notif-item").forEach(function (el) {
      el.addEventListener("click", function () {
        var id = this.getAttribute("data-id");
        var link = this.getAttribute("data-link");
        if (id) {
          api(API.notificaciones + id + "/leer/", { method: "POST", authRequired: true })
            .then(function () {
              AT360.notificaciones.actualizarBadge();
            })
            .catch(function () {});
        }
        if (link) {
          window.location.href = link;
        }
      });
    });
  }

  function actualizarBadges(total, noLeidas) {
    document.getElementById("badgeTotal").textContent = total;
    document.getElementById("badgeNoLeidas").textContent = noLeidas;
  }

  function aplicarFiltros() {
    var filtradas = state.notificaciones;
    if (state.filter === "no_leidas") {
      filtradas = filtradas.filter(function (n) { return !n.leida; });
    }
    if (state.tipo) {
      filtradas = filtradas.filter(function (n) { return n.tipo === state.tipo; });
    }
    var total = state.notificaciones.length;
    var noLeidas = state.notificaciones.filter(function (n) { return !n.leida; }).length;
    actualizarBadges(total, noLeidas);
    renderNotificaciones(filtradas);
  }

  function render(data) {
    if (!data || !data.notificaciones) {
      document.getElementById("contentContainer").classList.add("hidden");
      document.getElementById("emptyContainer").classList.remove("hidden");
      return;
    }

    state.notificaciones = data.notificaciones;
    state.no_leidas = data.no_leidas || 0;

    document.getElementById("contentContainer").classList.remove("hidden");
    document.getElementById("emptyContainer").classList.add("hidden");

    var hoy = new Date();
    var hoyStr = hoy.toDateString();
    var total = state.notificaciones.length;
    var noLeidas = state.notificaciones.filter(function (n) { return !n.leida; }).length;
    var notifHoy = state.notificaciones.filter(function (n) {
      if (!n.timestamp) return false;
      return new Date(n.timestamp).toDateString() === hoyStr;
    }).length;

    renderStats({ total: total, no_leidas: noLeidas, hoy: notifHoy });
    aplicarFiltros();
  }

  function cargarNotificaciones() {
    document.getElementById("loadingContainer").classList.remove("hidden");
    document.getElementById("errorContainer").classList.add("hidden");
    document.getElementById("emptyContainer").classList.add("hidden");
    document.getElementById("contentContainer").classList.add("hidden");

    api(API.notificaciones, { method: "GET", authRequired: true })
      .then(function (res) {
        document.getElementById("loadingContainer").classList.add("hidden");
        if (res.ok && res.data) {
          render(res.data);
        } else {
          mostrarError("Error al cargar notificaciones.");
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

    cargarNotificaciones();

    document.getElementById("retryBtn").addEventListener("click", cargarNotificaciones);

    document.getElementById("filterTabs").addEventListener("click", function (e) {
      var tab = e.target.closest(".filter-tab");
      if (!tab) return;
      document.querySelectorAll("#filterTabs .filter-tab").forEach(function (t) { t.classList.remove("active"); });
      tab.classList.add("active");
      state.filter = tab.getAttribute("data-filter");
      aplicarFiltros();
    });

    document.getElementById("tipoChips").addEventListener("click", function (e) {
      var chip = e.target.closest(".tipo-chip");
      if (!chip) return;
      document.querySelectorAll("#tipoChips .tipo-chip").forEach(function (c) { c.classList.remove("active"); });
      chip.classList.add("active");
      state.tipo = chip.getAttribute("data-tipo");
      aplicarFiltros();
    });

    document.getElementById("markAllBtn").addEventListener("click", function () {
      var token = getToken();
      if (!token) return;
      fetch("/api/v1/notificaciones/marcar-todas-leidas/", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: "Bearer " + token },
      })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (d.ok) {
            AT360.notificaciones.actualizarBadge();
            cargarNotificaciones();
          }
        })
        .catch(function () {});
    });
  });
})();
