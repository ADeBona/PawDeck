# TIMO Deck

Controlla Windows dal browser del tablet, sulla rete di casa. Puoi regolare il volume delle singole app, gestire Spotify e Discord e tenere i comandi di gioco sul secondo schermo.

**[Guarda le anteprime](https://milktimo6.github.io/TIMO-Deck/)** · **[Scarica TIMO Deck per Windows](https://github.com/milktimo6/TIMO-Deck/releases/latest/download/TIMO-Deck-Windows.zip)** · [Guida e compatibilità](guide/CONFIGURAZIONE.md)

![Home scura di TIMO Deck con dati dimostrativi](docs/assets/home.png)

## Inizia

1. Sul PC Windows 10 o 11 a 64 bit installa [Python 3.14 o 3.13](https://www.python.org/downloads/windows/) con il launcher Python. Estrai lo ZIP della release in una cartella personale.
2. Esegui **Avvia.bat**. Al primo avvio viene creato un ambiente Python locale e vengono scaricate le dipendenze. Lascia aperta la finestra. Se Windows chiede di consentire le connessioni, scegli solo le reti private.
3. Collega il tablet alla stessa rete privata del PC. Apri nel browser l’indirizzo indicato dalla finestra e inserisci il PIN mostrato da **Mostra-PIN.bat**.
4. Tocca il gatto in alto a sinistra per scegliere nome, tema e colore. Le preferenze si sincronizzano sui dispositivi abbinati.

Per l’avvio silenzioso a ogni accesso a Windows esegui **Avvio-automatico.bat** dopo il primo avvio riuscito.

## Pannelli

| Pannello | Cosa puoi fare |
| --- | --- |
| Home | Apri le app, richiama la finestra attiva e tieni premuta un’icona per ridurre o chiudere. Controlla mixer, voce Discord e prestazioni. |
| Spotify | Usa il lettore orizzontale, cambia brano, attiva shuffle o ripeti. Tocca la copertina per sfogliare la libreria del client desktop compatibile. |
| Euro Truck Simulator 2 | Inquadra il GPS di gioco, usa 47 comandi e leggi otto segnali del camion con il plugin SCS opzionale. |
| Minecraft | Apri Prism Launcher e richiama 25 azioni Litematica. La mod Fabric opzionale legge Easy Place e Pick Block anche dopo una modifica da tastiera. |

Il pannello passa al gioco rilevato e ritorna alla Home quando chiudi l’ultimo gioco. Alt+Tab sospende i tasti e la cattura. Puoi comunque scegliere manualmente un altro pannello.

| Minecraft e Litematica | Euro Truck Simulator 2 |
| --- | --- |
| ![Comandi di costruzione](docs/assets/minecraft.png) | ![Comandi del camion](docs/assets/truck.png) |

Le schermate usano dati dimostrativi. Le integrazioni dipendono dalle versioni e dalle impostazioni delle applicazioni. Consulta [le istruzioni per le app e i giochi](guide/CONFIGURAZIONE.md).

## Rete e dati

Il server usa HTTP sulla porta 8787. Usalo soltanto su una rete privata fidata. Chi dispone di una sessione abbinata può controllare il PC e, con ETS2 in primo piano, vedere l’immagine del navigatore e la finestra di calibrazione. Non inoltrare la porta sul router. [Dati locali e revoca delle sessioni](guide/CONFIGURAZIONE.md#dati-locali).

## Sviluppo

- **app/** contiene il server Python, le integrazioni Windows e l’interfaccia HTML, CSS e JavaScript.
- **integrations/** contiene i sorgenti del plugin SCS e della mod Fabric. I binari sono nello ZIP della release.
- **tools/** raccoglie gli strumenti di installazione e compilazione.
- **tests/** contiene i test per Windows. Dalla radice del progetto esegui `.venv\Scripts\python.exe -m unittest discover -s tests`.
- **docs/** contiene il sito statico GitHub Pages e le immagini dimostrative.

Per avviare il codice sorgente usa **Avvia.bat**. Per compilare i componenti opzionali segui la [guida alle integrazioni](guide/CONFIGURAZIONE.md#compilazione).

Progetto indipendente. I nomi e i marchi delle applicazioni appartengono ai rispettivi titolari. Le icone delle app vengono lette localmente dal PC durante la configurazione.
