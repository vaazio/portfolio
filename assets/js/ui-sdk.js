const lightbox = document.getElementById('lightbox-modal');

if (lightbox) {
  await customElements.whenDefined('ui-dialog-trigger');

  lightbox.addEventListener('payloadchange', event => {
    const { src, alt } = event.detail.value || {};
    const image = document.getElementById('lightbox-img');
    if (!image || !src) return;
    image.src = src;
    image.alt = alt || 'Ampliação do projeto';
  });

  document.querySelectorAll('.module-img-container').forEach(button => {
    const image = button.querySelector('img');
    if (!image) return;
    const trigger = Object.assign(document.createElement('ui-dialog-trigger'), {
      payload: { src: image.currentSrc || image.src, alt: image.alt },
    });
    trigger.setAttribute('for', 'lightbox-modal');
    trigger.append(button);
    button.replaceWith(trigger);
  });
}
