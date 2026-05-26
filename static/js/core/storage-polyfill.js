(function () {
  if (typeof window.localStorage !== 'undefined') return;

  var KEY_PREFIX = 'at360_ls_';

  function encode(v) { return encodeURIComponent(v || ''); }
  function decode(v) { try { return decodeURIComponent(v || ''); } catch (e) { return ''; } }
  function read(name) {
    var match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return match ? decode(match[1]) : null;
  }
  function write(name, value) {
    document.cookie = name + '=' + encode(value) + '; path=/; max-age=2592000; SameSite=Lax';
  }
  function remove(name) {
    document.cookie = name + '=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax';
  }

  window.localStorage = {
    getItem: function (key) { return read(KEY_PREFIX + key); },
    setItem: function (key, value) { write(KEY_PREFIX + key, String(value)); },
    removeItem: function (key) { remove(KEY_PREFIX + key); },
    clear: function () {
      var parts = document.cookie ? document.cookie.split(';') : [];
      for (var i = 0; i < parts.length; i++) {
        var raw = parts[i].trim();
        if (!raw) continue;
        var eq = raw.indexOf('=');
        var name = eq === -1 ? raw : raw.slice(0, eq);
        if (name.indexOf(KEY_PREFIX) === 0) remove(name);
      }
    }
  };
})();
