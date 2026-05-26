// AT360 Core unificado (compatible main + feature)
(function (global) {
  "use strict";

  var AT360 = global.AT360 || {};
  var storage = (function () {
    try {
      if (global && global.localStorage && typeof global.localStorage.getItem === "function") {
        return global.localStorage;
      }
    } catch (e) {}
    return null;
  })();

  // --- Auth API ---
  AT360.auth = AT360.auth || {};

  AT360.auth.getAccessToken = AT360.auth.getAccessToken || function () {
    return storage ? storage.getItem("access_token") : null;
  };

  AT360.auth.setTokens = AT360.auth.setTokens || function (access, refresh) {
    if (!storage) return;
    if (access) storage.setItem("access_token", access);
    if (refresh) storage.setItem("refresh_token", refresh);
  };

  AT360.auth.clearTokens = AT360.auth.clearTokens || function () {
    if (!storage) return;
    storage.removeItem("access_token");
    storage.removeItem("refresh_token");
  };

  AT360.auth.parseJwtPayload = AT360.auth.parseJwtPayload || function (token) {
    if (!token) return null;
    try {
      return JSON.parse(atob(String(token).split(".")[1]));
    } catch (e) {
      return null;
    }
  };

  AT360.auth.getPayload = AT360.auth.getPayload || function () {
    var token = this.getAccessToken();
    return this.parseJwtPayload(token);
  };

  AT360.auth.getNivelAcceso = AT360.auth.getNivelAcceso || function () {
    var payload = this.getPayload();
    return payload ? (payload.nivel_acceso || 1) : 1;
  };

  AT360.auth.hasAccess = AT360.auth.hasAccess || function (minNivel) {
    return this.getNivelAcceso() >= minNivel;
  };

  AT360.auth.logout = AT360.auth.logout || function (redirectUrl) {
    var self = this;
    var refresh = storage ? storage.getItem("refresh_token") : null;
    if (refresh) {
      fetch("/auth/logout/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh: refresh }),
      }).catch(function () {});
    }
    self.clearTokens();
    window.location.href = redirectUrl || "/auth/login/";
  };

  AT360.auth.refreshAccessToken = AT360.auth.refreshAccessToken || function () {
    var refresh = storage ? storage.getItem("refresh_token") : null;
    if (!refresh) return Promise.resolve(null);

    return fetch("/api/token/refresh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: refresh }),
    })
      .then(function (res) {
        return res.json().then(function (data) {
          return { ok: res.ok, data: data };
        });
      })
      .then(function (result) {
        if (!result.ok || !result.data || !result.data.access) return null;
        if (storage) storage.setItem("access_token", result.data.access);
        return result.data.access;
      })
      .catch(function () { return null; });
  };

  // --- Helpers (deprecated — use AT360.auth.*) ---
  AT360.getToken = function () { return AT360.auth.getAccessToken(); };
  AT360.getRefreshToken = function () { return storage ? storage.getItem("refresh_token") : null; };
  AT360.setToken = function (token) { if (storage) storage.setItem("access_token", token); };
  AT360.setTokens = function (access, refresh) { AT360.auth.setTokens(access, refresh); };
  AT360.clearTokens = function () { AT360.auth.clearTokens(); };
  AT360.refreshAccessToken = function () { return AT360.auth.refreshAccessToken(); };
  AT360.authHeaders = function () {
    var token = AT360.getToken();
    var h = { "Content-Type": "application/json" };
    if (token) h.Authorization = "Bearer " + token;
    return h;
  };

  // --- UI helpers ---
  AT360.ui = AT360.ui || {};
  AT360.ui.flash = AT360.ui.flash || function (containerId, text, type) {
    var el = document.getElementById(containerId);
    if (!el) return;
    if (!text) {
      el.className = "hidden";
      el.textContent = "";
      return;
    }
    var tone = "bg-blue-50 border-blue-200 text-blue-700";
    if (type === "error") tone = "bg-red-50 border-red-200 text-red-700";
    if (type === "success") tone = "bg-emerald-50 border-emerald-200 text-emerald-700";
    if (type === "warning") tone = "bg-amber-50 border-amber-200 text-amber-700";
    el.className = "border rounded-sm px-4 py-3 text-sm " + tone;
    el.textContent = text;
  };

  // --- API helper ---
  AT360.api = AT360.api || {};
  AT360.api.request = AT360.api.request || function (url, options) {
    var cfg = options || {};
    var headers = cfg.headers || {};
    var body = cfg.body;

    if (body && typeof body === "object" && !(body instanceof FormData) && !(body instanceof URLSearchParams) && !(body instanceof Blob) && !(body instanceof ArrayBuffer)) {
      if (!headers["Content-Type"] && !headers["content-type"]) {
        headers["Content-Type"] = "application/json";
      }
      body = JSON.stringify(body);
    } else if (body && !headers["Content-Type"] && !headers["content-type"]) {
      headers["Content-Type"] = "application/json";
    }

    if (cfg.authRequired) {
      var token = AT360.auth.getAccessToken();
      if (token && !headers.Authorization) headers.Authorization = "Bearer " + token;
    }

    if (body && typeof body === "string" && cfg.method === "POST") {
      console.log("[AT360.api] POST", url, body);
    }

    return fetch(url, {
      method: cfg.method || "GET",
      headers: headers,
      body: body,
    })
      .then(function (res) {
        return res.clone().json().catch(function () { return null; }).then(function (data) {
          return { ok: res.ok, status: res.status, data: data };
        });
      })
      .catch(function () {
        return { ok: false, status: 0, data: null };
      });
  };

  // --- Notificaciones (badge + dropdown) ---
  AT360.notificaciones = AT360.notificaciones || {};

  AT360.notificaciones.renderDropdownList = function (notificaciones) {
    var list = document.getElementById("notifDropdownList");
    if (!list) return;
    if (!notificaciones || notificaciones.length === 0) {
      list.innerHTML = '<div class="flex flex-col items-center justify-center py-8 text-gray-400"><span class="material-symbols-outlined text-[28px] mb-1">notifications_off</span><p class="text-xs">No hay notificaciones</p></div>';
      return;
    }
    var html = "";
    var max = Math.min(notificaciones.length, 5);
    for (var i = 0; i < max; i++) {
      var n = notificaciones[i];
      var tipoLabel = n.tipo.replace(/_/g, " ");
      html +=
        '<a href="' + (n.link || "#") + '" class="flex items-start gap-3 px-4 py-3 hover:bg-gray-50 transition-colors border-b border-gray-50 no-underline text-on-surface notif-item" data-id="' + n.id + '">' +
        '<div class="w-2 h-2 mt-1.5 rounded-full flex-shrink-0 ' + (n.leida ? "bg-transparent" : "bg-risk-high") + '"></div>' +
        '<div class="min-w-0 flex-1">' +
        '<p class="text-sm font-medium truncate">' + AT360.util.escapeHtml(n.titulo) + '</p>' +
        (n.mensaje ? '<p class="text-xs text-gray-500 truncate mt-0.5">' + AT360.util.escapeHtml(n.mensaje) + '</p>' : "") +
        '<p class="text-[10px] text-gray-400 mt-1 capitalize">' + AT360.util.escapeHtml(tipoLabel) + ' · ' + AT360.util.timeAgo(n.timestamp) + '</p>' +
        '</div>' +
        '</a>';
    }
    list.innerHTML = html;

    list.querySelectorAll(".notif-item").forEach(function (el) {
      el.addEventListener("click", function (e) {
        var id = this.getAttribute("data-id");
        if (id) {
          AT360.api.request("/api/v1/notificaciones/" + id + "/leer/", { method: "POST", authRequired: true });
        }
      });
    });
  };

  AT360.notificaciones.actualizarBadge = function () {
    AT360.api.request("/api/v1/notificaciones/?solo_no_leidas=true", { method: "GET", authRequired: true })
      .then(function (res) {
        if (!res.ok || !res.data) return;
        var count = res.data.no_leidas || 0;
        var badge = document.getElementById("notifBadge");
        if (!badge) return;
        if (count > 0) {
          badge.textContent = count > 99 ? "99+" : count;
          badge.classList.remove("hidden");
        } else {
          badge.classList.add("hidden");
        }
      })
      .catch(function () {});
  };

  AT360.notificaciones.initBadgePolling = function (intervalMs) {
    intervalMs = intervalMs || 30000;
    if (typeof window._notifPollingInterval !== "undefined") return;
    AT360.notificaciones.actualizarBadge();
    window._notifPollingInterval = setInterval(AT360.notificaciones.actualizarBadge, intervalMs);

    var bell = document.getElementById("notifBellBtn");
    var dropdown = document.getElementById("notifDropdown");
    if (bell && dropdown) {
      bell.addEventListener("click", function (e) {
        e.stopPropagation();
        var isHidden = dropdown.classList.contains("hidden");
        if (isHidden) {
          var userDrop = document.getElementById("userDropdown");
          if (userDrop) userDrop.classList.add("hidden");
        }
        dropdown.classList.toggle("hidden");
        if (isHidden) {
          AT360.api.request("/api/v1/notificaciones/", { method: "GET", authRequired: true })
            .then(function (res) {
              if (res.ok && res.data) {
                AT360.notificaciones.renderDropdownList(res.data.notificaciones);
                var count = res.data.no_leidas || 0;
                var badge = document.getElementById("notifBadge");
                if (badge) {
                  if (count > 0) { badge.textContent = count > 99 ? "99+" : count; badge.classList.remove("hidden"); }
                  else { badge.classList.add("hidden"); }
                }
              }
            })
            .catch(function () {});
        }
      });
      document.addEventListener("click", function () {
        dropdown.classList.add("hidden");
      });
      dropdown.addEventListener("click", function (e) {
        e.stopPropagation();
      });
    }

    var markAllBtn = document.getElementById("notifMarkAllRead");
    if (markAllBtn) {
      markAllBtn.addEventListener("click", function () {
        var token = AT360.auth.getAccessToken();
        if (!token) return;
        fetch("/api/v1/notificaciones/marcar-todas-leidas/", {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: "Bearer " + token },
        })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            if (d.ok) {
              AT360.notificaciones.actualizarBadge();
              AT360.notificaciones.renderDropdownList([]);
            }
          })
          .catch(function () {});
      });
    }
  };

  // --- Utilidades ---
  AT360.util = AT360.util || {};
  AT360.util.escapeHtml = AT360.util.escapeHtml || function (str) {
    if (!str) return "";
    var d = document.createElement("div");
    d.appendChild(document.createTextNode(str));
    return d.innerHTML;
  };
  AT360.util.timeAgo = AT360.util.timeAgo || function (iso) {
    if (!iso) return "";
    var d = new Date(iso);
    var ahora = new Date();
    var diffMs = ahora - d;
    var diffMin = Math.floor(diffMs / 60000);
    if (diffMin < 1) return "ahora";
    if (diffMin < 60) return "hace " + diffMin + "m";
    var diffH = Math.floor(diffMin / 60);
    if (diffH < 24) return "hace " + diffH + "h";
    var diffD = Math.floor(diffH / 24);
    if (diffD === 1) return "ayer";
    if (diffD < 7) return "hace " + diffD + " d\u00edas";
    return d.toLocaleDateString("es-CO", { day: "2-digit", month: "short" });
  };

  /* Auto-init: inicializar campana en cualquier página que cargue este script */
  document.addEventListener("DOMContentLoaded", function () {
    if (document.getElementById("notifBellBtn")) {
      AT360.notificaciones.initBadgePolling();
    }
  });

  global.AT360 = AT360;
})(window);
