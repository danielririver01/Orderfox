const template = document.getElementById('phone-template');
const selector = document.getElementById('preview-state');
const phone = document.getElementById('primary-phone');
const message = document.getElementById('preview-message');
phone.append(template.content.cloneNode(true));

/* Textos y jerarquía de cada estado. Datos de muestra explícitos. */
const states = {
  ready: {
    tone: 'neutral', mark: 'receipt_long', chip: 'Por pagar',
    title: 'Paga tu pedido.',
    intro: 'Te llevaremos a Mercado Pago para completar el pago.',
    detailIcon: 'shield', detailTitle: 'Pago procesado por Mercado Pago.',
    detailText: 'Tus datos de tarjeta se ingresan allá; GO no los guarda.',
    secondDetail: true,
    main: 'Pagar con Mercado Pago', mainIcon: 'open_in_new',
    hint: 'Se abrirá Mercado Pago en tu navegador.',
    secondary: 'Volver al carrito',
  },
  opening: {
    tone: 'loading', mark: 'hourglass_empty', chip: 'Abriendo',
    title: 'Abriendo Mercado Pago…',
    intro: 'Estamos preparando el pago de tu pedido. No cierres esta pantalla.',
    detailIcon: 'shield', detailTitle: 'Pago procesado por Mercado Pago.',
    detailText: 'La apertura del navegador no confirma el pago.',
    secondDetail: true,
    main: 'Abriendo Mercado Pago…', mainIcon: 'hourglass_empty', disabled: true,
    hint: 'Puede tardar unos segundos.',
    secondary: 'Cancelar y volver',
  },
  pending: {
    tone: 'warning', mark: 'hourglass_empty', chip: 'Pago pendiente',
    title: 'Tu pago está en revisión.',
    intro: 'Mercado Pago todavía no confirma el pago. Te avisaremos cuando se acredite.',
    notice: 'No vuelvas a pagar: primero consulta el estado de este pedido.',
    detailIcon: 'receipt_long', detailTitle: 'Pedido #VZ-1042 en espera.',
    detailText: 'El comercio lo preparará cuando el pago se confirme.',
    secondDetail: false,
    main: 'Consultar estado', mainIcon: 'refresh',
    hint: 'Consultar no repite el cobro.',
    secondary: 'Volver a mis pedidos',
  },
  confirmed: {
    tone: 'success', mark: 'check', chip: 'Pago confirmado',
    title: 'Pago confirmado.',
    intro: 'Tu pedido quedó pagado. El comercio ya puede prepararlo.',
    detailIcon: 'receipt_long', detailTitle: 'Pago acreditado.',
    detailText: 'Puedes consultar el detalle en el pedido.',
    secondDetail: false,
    main: 'Ver mi pedido', mainIcon: 'north_east',
    hint: 'Abre el seguimiento del pedido.',
    secondary: 'Volver al inicio',
  },
  failure: {
    tone: 'error', mark: 'info', chip: 'No completado',
    title: 'El pago no se completó.',
    intro: 'Mercado Pago rechazó o canceló el pago. No se realizó ningún cobro.',
    notice: 'Tu pedido sigue sin pagar. Puedes intentarlo otra vez.',
    detailIcon: 'shield', detailTitle: 'No se cobró nada.',
    detailText: 'No se realizó ningún cargo a tu medio de pago.',
    secondDetail: false,
    main: 'Intentar de nuevo', mainIcon: 'refresh',
    hint: 'Vuelve a la confirmación del pedido para reintentar.',
    secondary: 'Volver al carrito',
  },
  uncertain: {
    tone: 'warning', mark: 'info', chip: 'Sin confirmar',
    title: 'No pudimos confirmar tu pago.',
    intro: 'No sabemos si el cobro se realizó. Consulta el estado antes de intentarlo otra vez.',
    notice: 'No repitas el pago sin consultar: podrías pagar dos veces.',
    detailIcon: 'receipt_long', detailTitle: 'Tu pedido sigue reservado.',
    detailText: 'Espera la confirmación del servidor.',
    secondDetail: false,
    main: 'Consultar estado', mainIcon: 'refresh',
    hint: 'Consultar no repite el cobro.',
    secondary: 'Volver a mis pedidos',
  },
  unavailable: {
    tone: 'error', mark: 'link_off', chip: 'No disponible',
    title: 'Este pedido ya no está disponible.',
    intro: 'El pedido expiró o fue cancelado. No se realizó ningún cobro.',
    notice: 'Vuelve al carrito para armar un pedido nuevo.',
    detailIcon: 'receipt_long', detailTitle: 'No se guardó ningún cobro.',
    detailText: 'Puedes revisar tus pedidos anteriores cuando quieras.',
    secondDetail: false,
    main: 'Volver al carrito', mainIcon: 'arrow_back',
    hint: 'No se enviará ninguna solicitud de pago.',
    secondary: 'Ver mis pedidos',
  },
};

const text = (field, value) => {
  const node = phone.querySelector(`[data-field="${field}"]`);
  if (node) node.textContent = value;
};

/* El total se rotula según lo que realmente representa el estado. */
const totalLabels = {
  ready: 'Total a pagar', opening: 'Total a pagar', pending: 'Total a pagar',
  confirmed: 'Total pagado', failure: 'Total a pagar',
  uncertain: 'Total a pagar', unavailable: 'Total del pedido',
};

function render(name) {
  const value = states[name];
  if (!value) return;
  phone.dataset.state = name;
  phone.dataset.tone = value.tone;

  text('mark-icon', value.mark);
  text('chip', value.chip);
  text('total-label', totalLabels[name]);
  text('title', value.title);
  text('intro', value.intro);
  text('detail-icon', value.detailIcon);
  text('detail-title', value.detailTitle);
  text('detail-text', value.detailText);
  text('hint', value.hint);  text('main', value.main);
  text('main-icon', value.mainIcon);

  phone.querySelector('[data-detail-secondary]').hidden = !value.secondDetail;
  phone.querySelector('[data-detail]').hidden = false;

  const notice = phone.querySelector('[data-field="notice"]');
  notice.hidden = !value.notice;
  notice.textContent = value.notice || '';

  const main = phone.querySelector('[data-action="main"]');
  main.disabled = Boolean(value.disabled);
  main.setAttribute('aria-label', value.disabled ? `${value.main}. Procesando` : value.main);

  phone.querySelector('[data-action="secondary"]').textContent = value.secondary;
  selector.value = name;
}

for (const width of document.querySelectorAll('.widths button')) {
  width.addEventListener('click', () => {
    for (const button of document.querySelectorAll('.widths button')) {
      button.setAttribute('aria-pressed', String(button === width));
    }
    document.documentElement.style.setProperty('--phone-w', `${width.dataset.width}px`);
  });
}

phone.querySelector('[data-action="back"]').addEventListener('click', () => {
  message.textContent = phone.dataset.state === 'confirmed'
    ? 'Simulación: volvería a Pedidos conservando el pago confirmado.'
    : 'Simulación: volvería atrás sin perder el pedido. No se cobra nada.';
});

phone.querySelector('[data-action="main"]').addEventListener('click', () => {
  const current = phone.dataset.state;
  if (current === 'ready') {
    render('opening');
    message.textContent = 'Simulación: se abriría Mercado Pago. No se envía ninguna solicitud ni se cobra.';
  } else if (current === 'failure') {
    render('ready');
    message.textContent = 'Simulación: volvería a la confirmación del pedido para reintentar.';
  } else if (current === 'unavailable') {
    message.textContent = 'Simulación: volvería al carrito. No hay ningún cobro asociado.';
  } else if (current === 'confirmed') {
    message.textContent = 'Simulación: abriría el pedido en Pedidos (C11).';
  } else {
    message.textContent = 'Simulación: aquí se consultaría el estado real en el servidor. No se repite el cobro.';
  }
});

phone.querySelector('[data-action="secondary"]').addEventListener('click', () => {
  if (phone.dataset.state === 'ready') {
    message.textContent = 'Simulación: volvería al carrito sin perder los productos.';
  } else if (phone.dataset.state === 'confirmed') {
    message.textContent = 'Simulación: volvería al inicio de GO.';
  } else {
    message.textContent = 'Simulación: abriría la lista de pedidos. No se modifica ningún pago.';
  }
});

selector.addEventListener('change', () => {
  render(selector.value);
  message.textContent = '';
});

render('ready');
