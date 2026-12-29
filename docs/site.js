'use strict';

const $ = selector => document.querySelector(selector);
const screens = {
  home: [$('#preview').alt, $('#caption').textContent],
  vinyl: ['Vinyl mode with sample cover art on the wooden stand and spinning record label', 'Tap the record to pause or play. The arm follows the track from the outer groove toward the label.'],
  music: ['PawDeck landscape player with sample artwork', 'Expand the Spotify player and tap the artwork to open your library.'],
  truck: ['Euro Truck Simulator 2 controls, sample indicators and GPS route', 'The GPS view mirrors a crop of the visible map; the optional telemetry plugin supplies switch feedback.'],
  ats: ['American Truck Simulator controls and example GPS route', 'The same 47 truck commands and independent saved GPS crop are available in American Truck Simulator.'],
  minecraft: ['PawDeck Litematica panel with Easy Place and Auto Pick enabled', 'Switch layers, manage schematics and see Easy Place and Auto Pick status.'],
  light: ['PawDeck Home in light mode with lavender accents', 'Try a lighter dashboard with a fixed lavender accent.'],
  settings: ['PawDeck appearance dialog with theme and color settings', 'Tap the cat to choose a music service, player style, truck simulator and installed Minecraft launcher.'],
  apps: ['Choose apps from an example Windows Start menu', 'Select up to eight installed apps, reorder the row, and save it from your tablet.'],
  output: ['Windows audio output picker with example devices', 'Switch the default Windows output without leaving your game.'],
  buttons: ['PawDeck custom buttons with sample command tiles', 'Create up to 20 buttons in the PC editor. Enable macros on the devices that should run them.'],
  devices: ['PawDeck device permissions with two sample devices', 'Match the device ID to your tablet, choose which controls to enable and revoke access from the PC.'],
  editor: ['PawDeck PC button editor with sample action steps', 'Validate, duplicate, undo and test on the PC. The tablet sees only the button and its label.']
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
