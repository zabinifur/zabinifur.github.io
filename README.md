# Pellicceria Zabini Ferrara by Z Fur Design

Sito statico di [www.zabinifur.it](https://www.zabinifur.it).

## Struttura

| Percorso | Contenuto |
|---|---|
| `index.html` | Unica pagina del sito |
| `css/reset_html5.css`, `css/screen.css` | Stili del sito |
| `css/questrial.css`, `fonts/questrial/` | Font Questrial servito dal sito (SIL OFL 1.1) |
| `vendor/fontawesome-free/` | Font Awesome Free 7.3.1 (icone dei pulsanti, licenza in `LICENSE.txt`) |
| `img/logo.png`, `img/sfondo.jpg` | Immagini del sito |
| `favicon.ico`, `img/icon.svg`, `img/apple-touch-icon.png` | Icone del sito (Z bianca su nero) |
| `img/icon-512.png`, `img/icon-framed.svg` | Icona con cornice per l'avatar dell'organizzazione GitHub (non pubblicate) |
| `tools/make-icons.py` | Rigenera tutte le icone dalla Z di Questrial (`fonttools`, `brotli`, `pillow`) |
| `img/facebook/` | Copertine per la pagina Facebook (non pubblicate) |

## Pubblicazione

Il workflow [`.github/workflows/pages.yml`](.github/workflows/pages.yml) pubblica il sito
su GitHub Pages a ogni push sul ramo indicato in `on.push.branches`, oppure a mano da
*Actions → Publish to GitHub Pages → Run workflow*.

Vengono pubblicati solo i file e le cartelle elencati in [`site-files.txt`](site-files.txt):
un file nuovo che il sito deve servire va aggiunto lì.

Non serve alcuna build: per provare il sito in locale basta aprire `index.html` o
servire la cartella con un qualsiasi server statico.

## Storia

Le release sono taggate (`v1.0.0` …) e descritte nelle
[Releases](https://github.com/zabinifur/zabinifur.github.io/releases).
I tag `zfurdesign-2020-05` e `backup-2019-08-13` conservano, come archivio, la versione
per il dominio dismesso zfurdesign.it e il caricamento iniziale dal repository di backup.
