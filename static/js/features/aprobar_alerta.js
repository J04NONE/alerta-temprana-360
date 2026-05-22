(function () {
  "use strict";

  var state = {
    alertaId: null,
    yaValidada: false,
    yaCerrada: false,
    checklistCompleto: false,
  };

  function byId(id) { return document.getElementById(id); }

  function flash(msg, type) {
    var el = byId("flashContainer");
    if (!el) return;
    if (!msg) { el.classList.add("hidden"); return; }
    el.textContent = msg;
    el.className = "flash-msg " + (type || "error");
    el.classList.remove("hidden");
  }

  function openModal() {
    var modal = byId("pinModal");
    if (modal) modal.classList.add("open");
    var input = byId("pinInput");
    if (input) { input.value = ""; input.focus(); }
    byId("modalError").classList.add("hidden");
    byId("confirmModalBtn").disabled = true;
  }

  function closeModal() {
    byId("pinModal").classList.remove("open");
  }

  function mostrarResultado(data) {
    byId("approvalCard").classList.add("hidden");
    var resultCard = byId("resultCard");
    resultCard.classList.remove("hidden");
    byId("hashValue").textContent = data.hash_sha256 || "—";
    var badge = byId("statusBadge");
    if (badge) {
      badge.textContent = "validada";
      badge.className = "status-badge validada";
    }
  }

  function aprobar(pin) {
    var confirmBtn = byId("confirmModalBtn");
    confirmBtn.disabled = true;
    confirmBtn.innerHTML = '<span class="spinner-inline"></span> Validando...';

    AT360.api.request("/api/v1/alertas/" + state.alertaId + "/validar/", {
      method: "POST",
      authRequired: true,
      body: JSON.stringify({ pin: pin }),
    }).then(function (res) {
      confirmBtn.disabled = false;
      confirmBtn.innerHTML = "Confirmar y aprobar";

      if (res.ok && res.data && res.data.exito) {
        closeModal();
        mostrarResultado(res.data);
        flash(null);
      } else if (res.status === 400) {
        var msg = res.data && res.data.detail ? res.data.detail : "Error al validar. Verifique el PIN e intente de nuevo.";
        byId("modalError").textContent = msg;
        byId("modalError").classList.remove("hidden");
        confirmBtn.disabled = false;
      } else if (res.status === 404) {
        closeModal();
        flash("La alerta no fue encontrada o ya no est\u00e1 disponible.", "error");
      } else if (res.status === 403) {
        closeModal();
        flash("No tienes permisos para aprobar esta alerta.", "error");
      } else if (res.status === 401) {
        closeModal();
        flash("Tu sesi\u00f3n expir\u00f3. Inicia sesi\u00f3n nuevamente.", "error");
        setTimeout(function () { window.location.href = "/"; }, 1500);
      } else {
        closeModal();
        flash("Error al validar la alerta. Intente de nuevo.", "error");
      }
    }).catch(function () {
      closeModal();
      flash("No se pudo conectar con el servidor.", "error");
      confirmBtn.disabled = false;
      confirmBtn.innerHTML = "Confirmar y aprobar";
    });
  }

  function init(config) {
    state.alertaId = config.alertaId;
    state.yaValidada = config.yaValidada;
    state.yaCerrada = config.yaCerrada;
    state.checklistCompleto = config.checklistCompleto;

    if (!state.alertaId) return;
    if (state.yaValidada || state.yaCerrada || !state.checklistCompleto) return;

    var openBtn = byId("openModalBtn");
    var cancelBtn = byId("cancelModalBtn");
    var confirmBtn = byId("confirmModalBtn");
    var pinInput = byId("pinInput");
    var modal = byId("pinModal");

    if (openBtn) {
      openBtn.addEventListener("click", openModal);
    }
    if (cancelBtn) {
      cancelBtn.addEventListener("click", closeModal);
    }
    if (modal) {
      modal.addEventListener("click", function (e) {
        if (e.target === modal) closeModal();
      });
    }
    if (pinInput) {
      pinInput.addEventListener("input", function () {
        var val = this.value.trim();
        confirmBtn.disabled = val.length < 4;
      });
      pinInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && !confirmBtn.disabled) {
          confirmBtn.click();
        }
        if (e.key === "Escape") {
          closeModal();
        }
      });
    }
    if (confirmBtn) {
      confirmBtn.addEventListener("click", function () {
        var pin = (pinInput ? pinInput.value.trim() : "");
        if (pin.length < 4) return;
        aprobar(pin);
      });
    }

    var copyBtn = byId("copyHashBtn");
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var hash = byId("hashValue");
        if (!hash) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(hash.textContent).catch(function () {});
        } else {
          var range = document.createRange();
          range.selectNodeContents(hash);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
        }
      });
    }
  }

  window.AT360 = window.AT360 || {};
  window.AT360.aprobarAlerta = { init: init };
})();
