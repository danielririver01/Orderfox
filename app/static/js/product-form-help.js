// Oculta el texto de ayuda de los toggles cuando estan activos (Agotado, etc.)
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("input.sr-only.peer").forEach(function (input) {
    function sync() {
      var wrap = input.closest("label").parentElement.querySelector("[data-toggle-help]");
      if (wrap) wrap.classList.toggle("hidden", input.checked);
    }
    input.addEventListener("change", sync);
    sync();
  });
});
