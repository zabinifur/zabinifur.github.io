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
| `tools/make-icons.py` | Rigenera tutte le icone dalla Z di Questrial |
| `tools/build-site.py` | Prepara la versione minificata del sito da pubblicare |
| `tools/requirements.txt` | Pacchetti Python per i due script |
| `img/facebook/` | Copertine per la pagina Facebook (non pubblicate) |

## Pubblicazione

Il workflow [`.github/workflows/pages.yml`](.github/workflows/pages.yml) pubblica il sito
su GitHub Pages a ogni push su `master`, oppure a mano da
*Actions → Publish to GitHub Pages → Run workflow*.

Vengono pubblicati solo i file e le cartelle elencati in [`site-files.txt`](site-files.txt):
un file nuovo che il sito deve servire va aggiunto lì.

Prima di pubblicarli, [`tools/build-site.py`](tools/build-site.py) li riduce al minimo
senza cambiarne l'aspetto. Nel repository i file restano leggibili e si modificano come sempre.

- HTML, CSS, JavaScript e SVG vengono minificati.
- Font Awesome viene ridotto alle sole icone usate in `index.html`, sia nel CSS sia nei font.
  I font ridotti si chiamano *Zabini Icons*, perché la licenza SIL OFL riserva il nome
  "Font Awesome" ai font originali. Per usare un'icona nuova basta scrivere la sua classe
  in `index.html`: la build la include da sola.
- Questrial viene ridotto ai soli caratteri presenti in `index.html`.
- Le immagini JPEG e PNG vengono ricompresse senza perdita: i pixel restano identici.

Il sito funziona anche senza build: per provarlo in locale basta servire la cartella con
un qualsiasi server statico. Per vedere la versione minificata:

```
pip install -r tools/requirements.txt
python tools/build-site.py
```

Il risultato finisce in `_site/`, che è ignorata da git.

## Dominio

Il sito è pubblicato su GitHub Pages all'indirizzo principale `www.zabinifur.it`.
`zabinifur.it` e `zabinifur.github.io` rimandano lì.

Il dominio si imposta in *Settings → Pages → Custom domain* del repository, non con un file
`CNAME`: quando si pubblica con GitHub Actions quel file viene ignorato.

Record DNS su Aruba:

| Nome | Tipo | Valore |
| --- | --- | --- |
| `www` | CNAME | `zabinifur.github.io.` |
| `@` (zabinifur.it) | A | `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` |
| `@` (zabinifur.it) | AAAA | `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153` |
| `_github-pages-challenge-zabinifur` | TXT | codice di verifica del dominio fornito da GitHub |

I record della posta (`MX`, `mx`, il TXT `v=spf1 …`) non riguardano il sito e restano invariati.

## Storia

Le release sono taggate (`v1.0.0` …) e descritte nelle
[Releases](https://github.com/zabinifur/zabinifur.github.io/releases).
I tag `zfurdesign-2020-05` e `backup-2019-08-13` conservano, come archivio, la versione
per il dominio dismesso zfurdesign.it e il caricamento iniziale dal repository di backup.
