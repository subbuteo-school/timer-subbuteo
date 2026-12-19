# Come modificare il timer

Il file da modificare è `sviluppo/index.src.html` (con `legacy.css` per i browser vecchi).
Poi si genera la pagina pubblicata, che contiene anche le regole per i browser vecchi:

```
python3 sviluppo/compat.py sviluppo/index.src.html ./
```

Dopo ogni modifica cambia il numero di versione in `sw.js` (`VERSION`) e, se vuoi, quello visibile
nella pagina (`appVer` in `index.src.html`): così i telefoni con l'app installata si aggiornano.
