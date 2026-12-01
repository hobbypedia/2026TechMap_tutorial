/* Full-file copying for every AirAR tutorial, including SPA navigation. */
(() => {
  const allowed = /\/tutorials\/airar\/step-(01-project-setup|02-location-and-api|03-data-ui|04-ar-particles|05-uv-integration)\/?$/i;
  const pages = new Map();
  async function sourceFor(identifier) {
    const path = location.pathname.replace(/\/$/, '');
    const marker = path.toLowerCase().indexOf('/tutorials/');
    // Preserve the hosting base's case; GitHub Pages paths are case-sensitive.
    const url = `${path.slice(0, marker)}/data${path.slice(marker).toLowerCase()}.json`;
    if (!pages.has(url)) {
      pages.set(url, fetch(url).then(response => {
        if (!response.ok) throw new Error('Source unavailable');
        return response.json();
      }).catch(error => { pages.delete(url); throw error; }));
    }
    const page = await pages.get(url);
    const file = page.references[identifier];
    if (!file || !Array.isArray(file.content)) throw new Error('File unavailable');
    return file.content.join('\n') + '\n';
  }
  async function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try { await navigator.clipboard.writeText(text); return; } catch (_) { /* Try fallback. */ }
    }
    const focus = document.activeElement;
    const field = document.createElement('textarea');
    field.value = text;
    field.style.cssText = 'position:fixed;left:-9999px;top:0';
    document.body.append(field);
    field.select();
    const success = document.execCommand('copy');
    field.remove();
    if (focus && focus.focus) focus.focus({ preventScroll: true });
    if (!success) throw new Error('Copy failed');
  }
  function enhance() {
    const enabled = allowed.test(location.pathname);
    document.querySelectorAll('.airar-copy-toolbar, .airar-copy-footer').forEach(bar => { bar.hidden = !enabled; });
    if (!enabled) return;
    document.querySelectorAll('.code-listing[identifier]').forEach(panel => {
      if (panel.querySelector('.airar-copy-toolbar')) return;
      let resetTimer;
      const buttons = [];
      async function copyCurrentFile() {
        clearTimeout(resetTimer);
        buttons.forEach(button => { button.disabled = true; });
        try {
          // DocC reuses panels between steps; resolve the file when clicked.
          await copy(await sourceFor(panel.getAttribute('identifier')));
          buttons.forEach(button => { button.textContent = '복사 완료'; });
        } catch (_) {
          buttons.forEach(button => { button.textContent = '복사 실패, 다시 시도'; });
        } finally {
          buttons.forEach(button => { button.disabled = false; });
        }
        resetTimer = setTimeout(() => {
          buttons.forEach(button => { button.textContent = '전체 코드 복사'; });
        }, 2000);
      }
      for (const position of ['toolbar', 'footer']) {
        const bar = document.createElement('div');
        bar.className = `airar-copy-${position}`;
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'airar-copy-code';
        button.textContent = '전체 코드 복사';
        button.title = '현재 보고 있는 파일의 전체 코드 복사';
        button.setAttribute('aria-live', 'polite');
        button.addEventListener('click', copyCurrentFile);
        buttons.push(button);
        bar.append(button);
        if (position === 'toolbar') panel.prepend(bar);
        else panel.append(bar);
      }
    });
  }
  let scheduled = false;
  new MutationObserver(() => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => { scheduled = false; enhance(); });
  }).observe(document.body, { childList: true, subtree: true });
  window.addEventListener('popstate', enhance);
  enhance();
})();
