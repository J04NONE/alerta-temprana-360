(function () {
  var storage = null;
  try {
    if (window && window.localStorage && typeof window.localStorage.setItem === 'function') {
      storage = window.localStorage;
    }
  } catch (e) {}

  var node = document.getElementById('redirect-data');
  if (!node) return;

  var accessToken = node.getAttribute('data-access-token') || '';
  var refreshToken = node.getAttribute('data-refresh-token') || '';
  var dashboardUrl = node.getAttribute('data-dashboard-url') || '/';

  try {
    if (storage && accessToken) storage.setItem('access_token', accessToken);
    if (storage && refreshToken) storage.setItem('refresh_token', refreshToken);
  } catch (e) {
    // Ignore localStorage failures and continue with redirect.
  }

  window.location.replace(dashboardUrl);
})();
