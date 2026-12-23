/* Accessible validation, an isolated demonstration and the production AJAX adapter. */
(() => {
  'use strict';
  const form = document.getElementById('inquiry');
  const french = document.documentElement.lang.startsWith('fr');
  const t = (en, fr) => (french ? fr : en);
  const submit = form.querySelector('[type=submit]');
  const buttonText = submit.querySelector('span');
  const original = buttonText.textContent;
  const confirm = document.querySelector('[data-fs-success]');
  const alert = form.querySelector('[data-fs-error=""]');
  const controls = Array.from(form.querySelectorAll('[data-fs-field]'));
  const product = form.elements.namedItem('product');
  const links = Array.from(document.querySelectorAll('[data-switch]'));
  const live = form.dataset.live === '1';
  const preview =
    !live ||
    ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname) ||
    location.protocol === 'file:';
  const problem = t(
    'We could not confirm delivery. Your entries are still here. Check your connection and try again, or call us.',
    'Envoi non confirmé. Vos données sont conservées dans le formulaire. Vérifiez la connexion et réessayez ou appelez-nous.',
  );
  const handoffKey = 'chloride.transfer.' + form.dataset.kind;
  function take(key) {
    try {
      const value = JSON.parse(sessionStorage.getItem(key));
      sessionStorage.removeItem(key);
      return value && value.path === location.pathname && value.until > Date.now() ? value : null;
    } catch {
      return null;
    }
  }
  function clear(key) {
    try {
      sessionStorage.removeItem(key);
    } catch {
      /* Optional. */
    }
  }
  function preset(slug) {
    if (!product) return;
    const option = Array.from(product.options).find((o) => o.dataset.slug === slug);
    product.value = option ? option.value : '';
  }
  function selected() {
    return product?.selectedOptions[0]?.dataset.slug || '';
  }
  function translatedLinks() {
    for (const link of links) {
      const url = new URL(link.href);
      const slug = selected();
      url.search = '';
      if (slug && slug !== 'advice') url.searchParams.set('product', slug);
      if (product && location.hash === '#quote-form') url.hash = 'quote-form';
      link.href = url.pathname + url.search + url.hash;
    }
  }
  if (product) {
    const city = take('chloride.city');
    if (city) form.elements.deliveryPoint.value = String(city.city || '').slice(0, 120);
    preset(new URLSearchParams(location.search).get('product'));
    product.addEventListener('change', translatedLinks);
  }
  // A one-use handoff lives only in this tab, never in a URL or request.
  const transfer = take(handoffKey);
  if (transfer) {
    for (const field of controls) {
      if (field === product) preset(transfer.slug);
      else if (typeof transfer.values?.[field.name] === 'string')
        field.value = transfer.values[field.name];
    }
  }
  translatedLinks();
  for (const link of links) {
    link.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || form.hidden) return;
      if (form.getAttribute('aria-busy') === 'true') {
        e.preventDefault();
        return;
      }
      const values = Object.fromEntries(
        controls.filter((el) => el !== product).map((el) => [el.name, el.value]),
      );
      try {
        sessionStorage.setItem(
          handoffKey,
          JSON.stringify({
            values,
            slug: selected(),
            path: link.pathname,
            until: Date.now() + 60000,
          }),
        );
        setTimeout(() => clear(handoffKey), 60000);
      } catch {
        /* A visitor may have disabled session storage. */
      }
    });
  }
  function issue(el, message = '') {
    const box = document.getElementById(el.id + '-error');
    box.textContent = message;
    box.toggleAttribute('data-fs-active', Boolean(message));
    if (message) el.setAttribute('aria-invalid', 'true');
    else el.removeAttribute('aria-invalid');
  }
  function banner(message = '') {
    alert.textContent = message;
    alert.toggleAttribute('data-fs-active', Boolean(message));
    if (message) alert.focus();
  }
  function check(el) {
    const value = el.value.trim();
    if (el.required && !value) return t('Complete this field.', 'Remplissez ce champ.');
    if (
      el.type === 'email' &&
      (el.validity.typeMismatch || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value))
    ) {
      return t(
        'Use an email like name@company.ca.',
        'Exemple de courriel valide : nom@entreprise.ca.',
      );
    }
    if (
      el.type === 'tel' &&
      value &&
      !/^(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?:\s*(?:ext\.?|x|poste)\s*\d{1,8})?$/i.test(
        value,
      )
    ) {
      return t(
        'Include the area code and 10 digits, or leave this blank.',
        'Entrez les 10 chiffres avec indicatif régional ou laissez ce champ vide.',
      );
    }
    if (el.name === 'message' && value.length < 10)
      return t('Enter at least 10 characters.', 'Entrez au moins 10 caractères.');
    return '';
  }
  function busy(isBusy) {
    submit.disabled = isBusy;
    form.setAttribute('aria-busy', String(isBusy));
    buttonText.textContent = isBusy ? t('Sending…', 'Envoi…') : original;
    // Inert leaves the successful controls available to FormData.
    form.querySelector('.fields').inert = isBusy;
  }
  function success() {
    clear(handoffKey);
    form.reset();
    translatedLinks();
    form.hidden = true;
    confirm.hidden = false;
    confirm.focus();
  }
  confirm.querySelector('button').onclick = () => {
    confirm.hidden = true;
    form.hidden = false;
    controls[0].focus();
  };
  for (const el of controls)
    el.addEventListener('input', () => {
      issue(el);
      banner();
    });
  form.addEventListener('submit', (e) => {
    const reject = () => {
      e.preventDefault();
      e.stopImmediatePropagation();
    };
    if (submit.disabled || form.hidden) return reject();
    banner();
    for (const el of controls) issue(el, check(el));
    const first = form.querySelector('[aria-invalid=true]');
    if (first) {
      reject();
      first.focus();
      return;
    }
    if (preview) {
      reject();
      if (live)
        banner(t('Delivery disabled on local copies.', 'Envoi désactivé sur les copies locales.'));
      else success();
    }
    // If the optional adapter failed to load, production uses native POST.
  });
  form.noValidate = true;
  if (!preview && typeof window.formspree === 'function') {
    window.formspree('initForm', {
      formElement: form,
      formId: new URL(form.action).pathname.split('/').pop(),
      useDefaultStyles: false,
      disable: () => busy(true),
      enable: () => busy(false),
      renderSuccess: () => {},
      renderFormError: (_, message) => banner(message ? problem : ''),
      renderFieldErrors: (_, error) => {
        for (const el of controls) {
          const errors = error?.getFieldErrors(el.name) || [];
          issue(
            el,
            errors.length ? t('Please check this entry.', 'Veuillez vérifier cette valeur.') : '',
          );
        }
      },
      onSuccess: success,
      onError: () => {
        const first = form.querySelector('[aria-invalid=true]');
        if (first) queueMicrotask(() => first.focus());
        else banner(problem);
      },
      onFailure: () => banner(problem),
    });
  }
})();
