// AT360 Core — utilidades compartidas entre vistas
(function (global) {
  'use strict';

  var AT360 = global.AT360 || {};

  AT360.getToken = function () {
    return localStorage.getItem('access_token');
  };

  AT360.getRefreshToken = function () {
    return localStorage.getItem('refresh_token');
  };

  AT360.setToken = function (token) {
    localStorage.setItem('access_token', token);
  };

  AT360.clearTokens = function () {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  };

  AT360.refreshAccessToken = function () {
    var refresh = AT360.getRefreshToken();
    if (!refresh) return Promise.resolve(null);
    return fetch('/api/token/refresh/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: refresh }),
    })
      .then(function (r) {
        if (!r.ok) return null;
        return r.json().then(function (data) {
          if (data && data.access) {
            AT360.setToken(data.access);
            return data.access;
          }
          return null;
        });
      })
      .catch(function () { return null; });
  };

  AT360.authHeaders = function () {
    var token = AT360.getToken();
    var h = { 'Content-Type': 'application/json' };
    if (token) h['Authorization'] = 'Bearer ' + token;
    return h;
  };

  global.AT360 = AT360;
})(window);
