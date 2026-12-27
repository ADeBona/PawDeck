const details={
 home:'Anteprima con dati dimostrativi. Seleziona un pannello per esplorarlo.',
 music:'Il colore del lettore segue la copertina del brano.',
 truck:'Il navigatore mostra il riquadro di gioco scelto sul tablet.',
 minecraft:'Le spie di Easy Place e Auto Pick seguono i comandi da tastiera.',
 light:'Il tema chiaro e il colore fisso si sincronizzano sui dispositivi abbinati.',
 settings:'Tocca il gatto in alto a sinistra per personalizzare il pannello.'
};
const buttons=document.querySelectorAll('[data-page]');
buttons.forEach(b=>b.onclick=()=>{
 const page=b.dataset.page;
 buttons.forEach(el=>el.setAttribute('aria-pressed',String(el===b)));
 const img=document.getElementById('preview');
 img.src='assets/'+page+'.png';
 img.alt=b.textContent+' su TIMO Deck';
 document.getElementById('caption').textContent=details[page];
});
