/* Interacciones locales para revisar la propuesta; no hay backend ni IA. */
(() => {
  const form = document.querySelector('#composer');
  const input = document.querySelector('#question');
  const messages = document.querySelector('#new-messages');
  const conversation = document.querySelector('#conversation');
  const dialog = document.querySelector('#demo-dialog');
  const helpDialog = document.querySelector('#help-dialog');

  document.querySelector('#open-help').addEventListener('click', () => {
    helpDialog.showModal();
    document.querySelector('#help-title').focus();
  });

  function showExample(text) {
    const value = text.trim();
    if (!value) return;
    const userMessage = document.createElement('div');
    userMessage.className = 'user-bubble new-user';
    userMessage.textContent = value;
    const reply = document.createElement('div');
    reply.className = 'assistant-bubble new-assistant';
    reply.textContent = 'Esta es una maqueta: todavía no puedo buscar productos ni responder preguntas reales.';
    messages.append(userMessage, reply);
    input.value = '';
    conversation.scrollTop = conversation.scrollHeight;
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    showExample(input.value);
  });
  document.querySelectorAll('[data-suggestion]').forEach((button) => {
    button.addEventListener('click', () => showExample(button.dataset.suggestion));
  });
  const fromSearch = new URLSearchParams(window.location.search).get('origen') === 'busqueda';
  document.querySelectorAll('[data-demo-action]').forEach((button) => {
    const returnsToSearch = fromSearch && button.dataset.demoAction === 'Volver al Inicio';
    if (returnsToSearch) button.setAttribute('aria-label', 'Volver a Buscar');
    button.addEventListener('click', () => {
      if (returnsToSearch) {
        window.location.href = '../prototipo-stitch/busqueda/';
      } else {
        dialog.showModal();
      }
    });
  });
})();
