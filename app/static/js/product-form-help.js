// field_toggle: oculta el texto de ayuda cuando el switch esta activo.
// El texto vive fuera del <label> que contiene el input (Tailwind solo aplica
// peer-checked entre hermanos), por eso la sincronizacion se hace con JS.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("input.sr-only.peer").forEach(function (input) {
    var row = input.closest("label") && input.closest("label").parentElement;
    if (!row) return;
    var helpEl = row.querySelector("[data-toggle-help]");

    function sync() {
      if (helpEl) helpEl.classList.toggle("hidden", input.checked);
    }

    input.addEventListener("change", sync);
    sync();
  });
});
