/* Local-only simulation. No delivery, analytics, persistence or network calls. */
(() => {
  'use strict';
  const fr = document.documentElement.lang === 'fr-CA';
  const messages = fr ? {
    warning: 'Simulation hors ligne. N’utilisez que des données fictives.',
    success: 'Simulation hors ligne terminée. Aucune demande n’a été envoyée ni enregistrée.',
    phone: 'Veuillez entrer un numéro de téléphone valide.',
    required: 'Veuillez remplir correctement les champs obligatoires.'
  } : {
    warning: 'Offline simulation. Use sample data only.',
    success: 'Offline simulation complete. No request was sent or saved.',
    phone: 'Please enter a valid phone number.',
    required: 'Please fill in the required fields correctly.'
  };
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function normalizePhone(input) {
    const value = input.trim().replace(/[^\d+]/g, '');
    const digits = value.replace(/\D/g, '');
    if (value.startsWith('+')) return digits.length >= 8 && digits.length <= 15 ? '+' + digits : null;
    if (digits.length === 10) return '+1' + digits;
    if (digits.length === 11 && digits.startsWith('1')) return '+' + digits;
    return null;
  }

  function error(parent, text) {
    const alert = document.createElement('p');
    alert.setAttribute('role', 'alert');
    alert.style.cssText = 'font-size:13px;color:#b91c1c';
    if (parent.tagName !== 'FORM') alert.style.marginTop = '6px';
    alert.textContent = text;
    parent.appendChild(alert);
  }

  function confirmation(form) {
    const panel = document.createElement('div');
    panel.setAttribute('role', 'status');
    panel.tabIndex = -1;
    panel.style.cssText = 'scroll-margin-top:96px;outline:none;background:var(--accent-tint-bg);border:1px solid var(--accent-tint-border);border-radius:4px;padding:20px;color:var(--navy-700);font-size:15px';
    panel.textContent = '✓ ' + messages.success;
    form.replaceWith(panel);
    requestAnimationFrame(() => {
      const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
      panel.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
      panel.focus({ preventScroll: true });
    });
  }

  for (const form of document.forms) {
    const named = key => form.elements.namedItem(key);
    const selector = named('product');
    if (selector) {
      const slug = new URLSearchParams(location.search).get('product');
      const product = navigation.groups.find(group => group.key === 'products').items.find(item => item.slug === slug);
      if (product) selector.value = product.name;
    }
    form.autocomplete = 'off';
    form.querySelector('button[type="submit"]').title = messages.warning;
    // Keep the initial design intact. Reveal the warning when the form is active.
    const notice = document.createElement('p');
    notice.textContent = messages.warning;
    notice.className = 'simulation';
    notice.setAttribute('role', 'note');
    form.appendChild(notice);
    for (const field of form.querySelectorAll('input, select, textarea')) {
      const label = field.previousElementSibling;
      if (label?.tagName === 'LABEL' && !field.id) {
        field.id = 'quote-' + field.name;
        label.htmlFor = field.id;
      }
      field.addEventListener('input', () => {
        if (field.hasAttribute('aria-invalid')) field.setAttribute('aria-invalid', 'false');
        if (field.name === 'phone') field.parentElement.querySelector('[role=alert]')?.remove();
        if (!form.querySelector('[aria-invalid=true]:required')) form.querySelector(':scope > [role=alert]')?.remove();
      });
    }
    form.addEventListener('submit', event => {
      event.preventDefault();
      form.querySelectorAll('[role=alert]').forEach(alert => alert.remove());
      const invalid = [];
      for (const field of form.querySelectorAll('[required]')) {
        const value = field.value.trim();
        const bad = !value || field.name === 'email' && !emailPattern.test(value);
        field.setAttribute('aria-invalid', String(bad));
        if (bad) invalid.push(field);
      }
      if (invalid.length) {
        error(form, messages.required);
        return;
      }
      const phone = named('phone');
      if (phone.value.trim()) {
        const normalized = normalizePhone(phone.value);
        phone.setAttribute('aria-invalid', String(!normalized));
        if (!normalized) {
          error(phone.parentElement, messages.phone);
          return;
        }
        phone.value = normalized;
      }
      confirmation(form);
    });
  }
})();
