'use strict';

const $ = selector => document.querySelector(selector);
const screens = {
  home: [$('#preview').alt, $('#caption').textContent],
  music: ['PawDeck landscape player with sample artwork', 'Expand the Spotify player and tap the artwork to open your library.'],
  truck: ['PawDeck truck controls, live indicators and an illustrative GPS route', 'This sample route illustrates where your own in-game GPS crop appears.'],
  minecraft: ['PawDeck Litematica panel with Easy Place and Auto Pick enabled', 'Switch layers, manage schematics and see Easy Place and Auto Pick status.'],
  light: ['PawDeck Home in light mode with lavender accents', 'Try a lighter dashboard with a fixed lavender accent.'],
  settings: ['PawDeck appearance dialog with theme and color settings', 'Tap the cat to change the panel name, theme or color source.']
};
const prompts = {
  replace: $('#prompt').textContent,
  hide: 'Remove the performance strip from my PawDeck Home screen. Give its space to the mixer and stop collecting unused sensor data. Keep volume, app controls and both game panels working. Check the result at 1024 × 600.',
  game: 'Add a racing game panel to PawDeck with buttons for headlights, pit limiter and camera. Ask me for the game executable and three bindings first. Allow only these actions while the game is in focus. Switch back to Home on exit and test focus loss.',
  tablet: 'Adapt PawDeck for an 800 × 480 landscape tablet. Keep the four apps I use most, enlarge the mixer controls and avoid horizontal scrolling. Preserve the existing layout on larger screens. Check both themes.',
  profiles: 'Add Work and Gaming layouts to PawDeck. Let me reorder or hide approved tiles per layout and switch profiles from the cat menu. Save profiles on the PC, keep existing preferences and test after restarting the server.'
};

function choose(group, change) {
  const buttons = document.querySelectorAll(group);
  buttons.forEach(button => button.addEventListener('click', () => {
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    change(button.dataset);
  }));
}
choose('[data-view]', ({view}) => {
  $('#preview').src = 'assets/' + view + '.png';
  $('#preview').alt = screens[view][0];
  $('#caption').textContent = screens[view][1];
});
const dialog = $('dialog');
$('#enlarge').onclick = () => {
  if (!dialog.showModal) return window.open($('#preview').src, '_blank', 'noopener');
  $('#detail').src = $('#preview').src;
  $('#detail').alt = $('#preview').alt;
  dialog.showModal();
};
$('#dismiss').onclick = () => dialog.close();
dialog.onclick = event => { if (event.target === dialog) dialog.close(); };

let reset;
choose('[data-prompt]', ({prompt}) => {
  $('#prompt').textContent = prompts[prompt];
  $('#copy').textContent = 'Copy prompt';
});
$('#copy').onclick = async () => {
  clearTimeout(reset);
  try {
    await navigator.clipboard.writeText($('#prompt').textContent);
    $('#copy').textContent = 'Copied ✓';
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents($('#prompt'));
    selection.removeAllRanges();
    selection.addRange(range);
    $('#copy').textContent = 'Select Copy';
  }
  reset = setTimeout(() => { $('#copy').textContent = 'Copy prompt'; }, 3000);
};
