'use strict';
const menu = document.querySelector('[data-menu-toggle]');
if (menu) menu.addEventListener('click', () => {
  const nav = document.querySelector('[data-nav]');
  const open = nav.classList.toggle('open');
  menu.setAttribute('aria-expanded', String(open));
});
document.querySelectorAll('form[data-confirm]').forEach(form => form.addEventListener('submit', event => {
  if (!window.confirm(form.dataset.confirm)) event.preventDefault();
}));
document.querySelectorAll('[data-print]').forEach(button => button.addEventListener('click', () => window.print()));
document.querySelectorAll('input[name="check_in"]').forEach(input => input.addEventListener('change', () => {
  const output = input.closest('form').querySelector('input[name="check_out"]');
  if (output) { output.min = input.value; if (output.value && output.value <= input.value) output.value = ''; }
}));
