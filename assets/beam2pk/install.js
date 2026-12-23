(() => {
  const command = document.getElementById('bpk-command');
  const options = document.getElementById('bpk-options');
  const copy = document.getElementById('bpk-copy');
  const status = document.getElementById('bpk-status');
  const space = document.getElementById('bpk-space');
  const original = command.textContent;
  if (!/echo "[a-f0-9]{64}  \$f" \| sha256sum -c -; \/opt\/bin\/sh "\$f" --quick\)$/.test(original)) {
    command.hidden = true;
    status.textContent = 'Проверьте доступность выпуска в инструкции на GitHub.';
    return;
  }
  const hints = {
    '': space.textContent,
    xray: '100 МиБ и место для резервной копии. Для подписки с полными профилями Xray JSON.',
    mihomo: '100 МиБ и место для резервной копии. Для ссылок VLESS, списков Base64 и совместимых YAML.'
  };
  const buttons = options.querySelectorAll('button');
  let selected = original;
  options.hidden = copy.hidden = false;
  for (const button of buttons) {
    button.addEventListener('click', () => {
      for (const other of buttons) other.setAttribute('aria-pressed', String(other === button));
      selected = button.value ? original.slice(0, -1) + ' ' + button.value + ')' : original;
      command.textContent = selected;
      space.textContent = hints[button.value];
      status.textContent = '';
    });
  }
  copy.addEventListener('click', async () => {
    const text = selected;
    try {
      await navigator.clipboard.writeText(text);
      if (text === selected) status.textContent = 'Команда скопирована.';
    } catch {
      if (text !== selected) return;
      window.getSelection()?.selectAllChildren(command);
      status.textContent = 'Скопируйте выделенную команду вручную.';
    }
  });
})();
