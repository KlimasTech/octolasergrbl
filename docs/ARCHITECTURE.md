# Architektura

## Dlaczego dwa pliki HTML, a nie jeden?

Panel może działać w dwóch rolach, a każda ma inne ograniczenia protokołu:

1. **`index.html`** (przez `server.py`, lokalnie na komputerze) — tu
   przeglądarka rozmawia z `server.py` (ten sam origin, więc bez CORS),
   a `server.py` dopiero robi właściwe zapytania do kontrolera.
2. **`index_device.html`** (wgrany na kontroler jako `index.html.gz`) —
   tu nie ma żadnego proxy. Przeglądarka rozmawia z kontrolerem
   bezpośrednio, więc podlega wszystkim ograniczeniom, jakie ESP3D
   faktycznie narzuca przez HTTP.

Różnica w kodzie sprowadza się głównie do funkcji `sendCommand()` i
sposobu pobierania/wysyłania plików — reszta UI jest identyczna.

## Dlaczego `server.py` jest w ogóle potrzebny (proxy)

Dwa niezależne problemy, które rozwiązuje:

- **CORS.** ESP3D nie wysyła nagłówków CORS, więc strona otwarta jako
  plik lokalny (albo z innego originu) nie mogłaby odczytać odpowiedzi
  z `/command?plain=...` w przeglądarce. `server.py` serwuje panel i
  robi zapytania do urządzenia po stronie Pythona, gdzie CORS nie ma
  zastosowania.
- **Surowy TCP do portu 8080.** Przeglądarka nie potrafi otworzyć
  zwykłego gniazda TCP. HTTP `/command` na tym firmware rozumie TYLKO
  komendy w nawiasach kwadratowych (`[ESP400]`, `[ESP220]`...) — prawdziwe
  komendy GRBL (`$$`, `?`, `G1`, `M3`...) idą przez osobny, surowy kanał
  TCP na porcie 8080 (`send_grbl_command()` w `server.py`). Stąd
  dev/proxy wersja (`index.html`) może słać dowolne komendy GRBL wprost
  i czytać odpowiedź synchronicznie z HTTP-response naszego proxy.

## Jak `index_device.html` radzi sobie bez proxy

Bez `server.py` nie ma jak otworzyć gniazda TCP do portu 8080. Zamiast
tego wykorzystujemy to, co faktycznie oferuje HTTP + WebSocket tego
firmware:

- Komendy `[ESPxxx]` (bracket) → `GET /command?plain=...` i odpowiedź
  wraca **wprost w ciele HTTP**. Działa normalnie.
- Zwykłe komendy GRBL (`$$`, `?`, `G1`, `M3`, `$H`, `$X`...) → HTTP
  zwraca pustą odpowiedź (firmware tylko *przyjmuje* komendę), a
  **prawdziwa odpowiedź GRBL przychodzi asynchronicznie przez
  WebSocket** (`ws://<ip>:81/`) jako ramka binarna. Panel trzyma
  otwarte połączenie WS (używane też do statusu `<Idle|MPos:...>` na
  żywo) i podpina do niego "odbiorcę" (`pendingCmd`) na czas trwania
  komendy — buforuje przychodzący tekst aż napotka `ok`/`error`/`ALARM`
  albo upłynie timeout (4 s).

To odkrycie wymagało przechwycenia prawdziwego ruchu WS (patrz commit
historia) — stockowy ESP3D WebUI robi dokładnie to samo, tylko swoim
(znacznie większym) kodem.

## Pliki na karcie SD — endpoint `/upload`, nie `/files`

Kontrolery z `"Direct SD"` w odpowiedzi `[ESP800]` (np. MKS DLC32) listują,
kasują i wgrywają pliki na karcie SD przez `GET/POST /upload?path=...`
(opcjonalnie `&action=delete|deletedir&filename=...`), **nie** przez
`/files?action=...`. Ten drugi endpoint istnieje też na tym firmware, ale
zwraca tylko zawartość **wewnętrznej pamięci flash (SPIFFS)** — tam, gdzie
mieszka sam plik `index.html.gz` panelu, `preferences.json` i domyślny
plik konfiguracyjny. Pomylenie tych dwóch endpointów to najłatwiejszy
sposób, żeby lista plików na karcie SD wyglądała na pustą/błędną,
pokazując zamiast tego 2-3 pliki systemowe.

`server.py` i `index_device.html` rozróżniają cel uploadu parametrem
`target` (`sd` → `/upload`, `webui` → `/files`), bo **oba** typy
uploadu (plik `.nc` na SD i aktualizacja samego panelu) idą przez ten
sam, jeden endpoint proxy `/api/upload`.

## Przepływ danych (skrót)

```
Przeglądarka (index.html)
   │  fetch /api/command?ip=...&plain=...
   ▼
server.py (localhost:8765)
   │  bracket "[...]"  → HTTP GET http://<ip>/command?plain=...
   │  plain GRBL cmd   → surowy TCP do <ip>:8080
   ▼
Kontroler (ESP3D + GRBL)
```

```
Przeglądarka (index_device.html, serwowany PRZEZ kontroler)
   │  fetch /command?plain=...         (ESP bracket: odpowiedź w HTTP)
   │  fetch /command?plain=...         (plain GRBL: HTTP pusty ACK)
   │  WebSocket ws://<ip>:81/          (plain GRBL: prawdziwa odpowiedź tu)
   ▼
Kontroler (ESP3D + GRBL)
```

## Konfiguracja ESP3D jako tabela (`[ESP400]`/`[ESP401]`)

Odpowiedź `[ESP400]` to `{"EEPROM":[{P,T,V,H,F,M,S,O},...]}`:

| Pole | Znaczenie |
|---|---|
| `P` | identyfikator parametru (pozycja) |
| `T` | typ: `B`=bajt (0-255), `S`=string, `A`=adres IP, `I`=integer |
| `V` | aktualna wartość (`********` dla pól hasła — nie nadpisuj pustym) |
| `H` | etykieta po angielsku (opis) |
| `F` | grupa (`network`/`printer`) |
| `M`/`S` | min/max (dla `S`=string to min/max długość) |
| `O` | opcje listy rozwijanej, jako tablica `{"Etykieta":"wartość"}` |

Zapis: `[ESP401]P=<id> T=<typ> V=<wartość>` (spacje, nie `&` — to
częsty błąd, bo wygląda jak query string, ale to jest treść jednej
komendy tekstowej, nie URL).
