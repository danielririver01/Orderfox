/* Maqueta aislada: no consulta IA, catálogo ni crea pedidos. */
(() => {
  const help = document.querySelector('#help-dialog');
  const demo = document.querySelector('#demo-dialog');
  document.querySelector('#open-help').addEventListener('click', () => {
    help.showModal();
    document.querySelector('#help-title').focus();
  });
  document.querySelector('#back-button').addEventListener('click', () => {
    // La navegación se limita a la otra maqueta, no a Inicio de Stitch.
    window.location.href = '../';
  });
  document.querySelector('#view-product').addEventListener('click', () => demo.showModal());
})();
