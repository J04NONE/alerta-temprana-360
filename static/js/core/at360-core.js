// AT360 Core unificado (compatible main + feature)
(function (global) {
  "use strict";

  var AT360 = global.AT360 || {};

  // --- Auth API nueva ---
  AT360.auth = AT360.auth || {};

  AT360.auth.getAccessToken = AT360.auth.getAccessToken || function () {
    return localStorage.getItem("access_token");
  };

  AT360.auth.setTokens = AT360.auth.setTokens || function (access, refresh) {
    if (access) localStorage.setItem("access_token", access);
    if (refresh) localStorage.setItem("refresh_token", refresh);
  };

  AT360.auth.clearTokens = AT360.auth.clearTokens || function () {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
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

  AT360.auth.refreshAccessToken = AT360.auth.refreshAccessToken || function () {
    var refresh = localStorage.getItem("refresh_token");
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
        localStorage.setItem("access_token", result.data.access);
        return result.data.access;
      })
      .catch(function () { return null; });
  };

  // --- Compat con main (API vieja) ---
  AT360.getToken = function () { return AT360.auth.getAccessToken(); };
  AT360.getRefreshToken = function () { return localStorage.getItem("refresh_token"); };
  AT360.setToken = function (token) { localStorage.setItem("access_token", token); };
  AT360.setTokens = function (access, refresh) { AT360.auth.setTokens(access, refresh); };
  AT360.clearTokens = function () {
    AT360.auth.clearTokens();
  };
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

    if (cfg.body && !headers["Content-Type"] && !headers["content-type"]) {
      headers["Content-Type"] = "application/json";
    }

    if (cfg.authRequired) {
      var token = AT360.auth.getAccessToken();
      if (token && !headers.Authorization) headers.Authorization = "Bearer " + token;
    }

    return fetch(url, {
      method: cfg.method || "GET",
      headers: headers,
      body: cfg.body,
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

  global.AT360 = AT360;
})(window);
