# Configurare TIMO Deck

[Home del progetto](../README.md) · [Download per Windows](https://github.com/milktimo6/TIMO-Deck/releases/latest/download/TIMO-Deck-Windows.zip)

## Tablet e personalizzazione

Apri sul tablet l’indirizzo mostrato da Avvia.bat. Usa il pulsante in alto a destra per entrare e uscire dallo schermo intero. Il browser deve supportare la modalità a schermo intero. Il logo del gatto apre le impostazioni. Con **Salva modifiche** il nome, il tema chiaro o scuro e la sorgente del colore si applicano ai dispositivi abbinati. Scegli la copertina oppure uno degli otto colori fissi.

Le app mostrate dipendono dagli identificativi di Windows nel file `app/backend_windows.py`. Le scorciatoie per Spotify e Telegram sono pensate per le versioni Microsoft Store. Per rigenerare le icone dopo aver installato un’app esegui `.venv\Scripts\python.exe tools\icons.py` da PowerShell. Se sul PC manca un’icona, viene usata il simbolo di TIMO Deck.

## Discord e Spotify

In Discord desktop apri le associazioni tasti e configura le due combinazioni globali. Esci dalla schermata di configurazione prima di provarle.

| Comando | Tasti |
| --- | --- |
| Microfono | Ctrl sinistro + Maiusc destro + F11 |
| Audio | Ctrl sinistro + Maiusc destro + F10 |

Lettura dello stato Discord e libreria Spotify usano le funzioni di accessibilità di Windows. Le finestre minimizzate, la lingua del programma o modifiche all’interfaccia possono limitare le informazioni disponibili. Le azioni multimediali dipendono dalla sessione esposta a Windows.

## ETS2

1. Chiudi ETS2. Dallo ZIP della release copia `integrations/ets2/TimoLights.dll` nella cartella `bin/win_x64/plugins` del gioco. Crea la cartella plugins se manca. Conferma l’avviso SDK del gioco se vuoi caricare il plugin.
2. Lascia visibile il navigatore nella vista di guida. Dal tablet scegli **Inquadra** e tocca i due angoli del GPS, dall’alto a sinistra al basso a destra. Il riquadro è salvato nel browser. In caso di immagine nera prova la finestra senza bordi.
3. Controlla i tasti in Opzioni. Il pannello usa le associazioni elencate in `KEYS` dentro `app/truck.py`. I tasti principali sono E per il motore, L per le luci, K per gli abbaglianti, P per i tergicristalli, F per le quattro frecce, O per il girofaro, Spazio per il freno a mano e H per il clacson. Per il cruise control usa +, − e / del tastierino numerico per aumentare, diminuire e riprendere.

I tre pallini indicano luci spente, posizione e anabbaglianti. Gli abbaglianti hanno una spia blu separata. Il plugin legge otto canali di telemetria e comunica con il pannello attraverso memoria condivisa locale. La cattura di Windows fornisce il GPS e può evidenziare la finestra con un bordo. Il gioco deve essere in primo piano.

## Minecraft e Litematica

TIMO Deck cerca le istanze nelle cartelle minecraft e .minecraft dentro `Documenti/PrismLauncher/instances` del profilo Windows. Per altre installazioni modifica PRISM e ROOT in `app/litematica.py`.

1. In Prism prepara un’istanza Fabric con [Litematica](https://modrinth.com/mod/litematica) e [MaLiLib](https://modrinth.com/mod/malilib) compatibili. Il riferimento per i tasti è Minecraft 26.3.
2. Chiudi Minecraft. Nel pannello **Giochi → Minecraft → Configura tasti** scegli la tua istanza. Controlla le associazioni proposte. Il comando di aggiunta conserva quelle esistenti e salva una copia di litematica.json, se presente.
3. Premi **Installa le spie per Easy Place e Auto Pick**. Il pannello copia `app/Minecraft/timodeck.jar` nella cartella mods dell’istanza selezionata. In alternativa copia il file manualmente. Avvia il gioco.
4. Easy Place legge la modalità di posizionamento facilitato. Auto Pick legge Pick Block. Per ottenere la selezione automatica al piazzamento verifica che pickBlockLast coincida con Usa. Con i comandi standard il pannello propone il tasto destro se disponibile.

Il colore verde indica Easy Place attivo, l’azzurro Auto Pick attivo. Un puntino grigio indica una funzione disattivata. Se la mod non comunica i valori, il pannello segnala che le spie non sono collegate. La mod legge due valori dal client e scrive un piccolo file locale solo quando cambiano. Le versioni future di Litematica potrebbero modificare questa interfaccia. I comandi richiedono la finestra del gioco in primo piano. Evita di azionarli mentre scrivi in chat o nei menu del gioco.

## Dati locali

Il PC conserva le preferenze in `app/config.json`, il PIN e la sessione in `app/secrets.json`. Non condividere questi file o i log. La connessione HTTP locale non è cifrata. Limita la regola del firewall alla rete privata e ai dispositivi di casa. Per revocare tutti gli abbinamenti arresta TIMO Deck, sposta secrets.json fuori dalla cartella e riavvia. Tutti i dispositivi dovranno usare il nuovo PIN.

Per disattivare l’avvio automatico apri `shell:startup` e rimuovi il collegamento TIMO Deck. Per disinstallare le integrazioni chiudi i giochi e rimuovi solo TimoLights.dll e timodeck.jar dalle rispettive cartelle.

## Compilazione

Parti dalla radice del repository. Per il plugin ETS2 usa Zig 0.14.1 e gli header del [Telemetry SDK di SCS](https://modding.scssoft.com/wiki/Documentation/Engine/SDK/Telemetry). Per Fabric usa un JDK con supporto Java 17 e il JAR di Fabric Loader, ad esempio 0.20.1. Sostituisci i percorsi indicativi.

```powershell
.\integrations\ets2\build.ps1 -SdkInclude 'C:\SDK\scs\include'
.\integrations\minecraft\build.ps1 -Loader 'C:\SDK\fabric-loader.jar'
New-Item app\Minecraft -ItemType Directory -Force
Copy-Item integrations\minecraft\timodeck.jar app\Minecraft
```

La build ETS2 genera TimoLights.dll nella cartella integrations/ets2. Per il codice SCS si applica il [testo di licenza incluso](../integrations/ets2/SCS-license.txt).
