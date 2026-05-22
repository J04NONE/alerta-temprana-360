(function () {
  "use strict";

  function getToken() { return AT360.auth.getAccessToken(); }

  document.addEventListener("DOMContentLoaded", function () {
    var token = getToken();
    if (!token) { window.location.href = "/"; return; }
  });
})();
