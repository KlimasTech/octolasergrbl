# Rozwiązywanie problemów

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| `$$` / Konfiguracja GRBL nic nie wczytuje (na wersji wgranej NA urządzenie) | Zwykłe komendy GRBL nie wracają w HTTP na tym firmware — realna odpowiedź leci przez WebSocket (port 81), nie HTTP | Upewnij się, że panel pokazuje "WS połączono" (zielony napis w konsoli). Jeśli nie — odśwież stronę. Jeśli korzystasz ze starszej kopii `index_device.html.gz` sprzed tej poprawki, wgraj świeżą wersję z `dist/` |
| Lista plików na Home pokazuje tylko `index.html.gz`/`preferences.json`/`config_default.nc` | Panel/proxy odpytuje `/files` (pamięć flash) zamiast `/upload` (karta SD) — dotyczy tylko kontrolerów z `"Direct SD"` | Sprawdź `[ESP800]` → `FW HW: Direct SD`. Jeśli tak, upewnij się że masz aktualną wersję panelu (ten fix jest już wbudowany) |
| Przycisk "Pobierz" dla pliku `.nc` nie działa / nie istnieje | To nie jest bug — ten firmware (ESP3D + stockowe `/files`/`/upload`) **w ogóle nie ma** endpointu do pobierania zawartości pliku z karty SD | Brak obejścia po stronie panelu. Pobierz plik inną drogą (np. wyjmując kartę SD fizycznie) |
| Po wgraniu nowego `index.html.gz` urządzenie nie odpowiada (restart się nie kończy) | Upload mógł zostać przerwany w trakcie (np. zerwane WiFi) i zepsuć plik na flashu, albo urządzenie się crashuje przy próbie serwowania uszkodzonego pliku | Poczekaj min. 1-2 minuty na pełny restart. Jeśli dalej nic — zrób fizyczny power-cycle kontrolera. W ostateczności wgraj `dist/index.html.gz` ponownie przez stockowe ESP3D WebUI (jeśli masz do niego dostęp) albo przez port szeregowy |
| Zakładka Konfiguracja ESP: pola `select`/suwaki wyglądają źle / białe tło | Przeglądarka może cache'ować starą wersję CSS | Twarde odświeżenie (Ctrl+Shift+R) |
| Panel dev (`localhost:8765`) nie startuje | Port zajęty przez poprzedni proces | `netstat -ano \| findstr 8765` (Windows) i zamknij stary proces, albo zmień `PORT` w `server.py` |
| `[ESP401]` zapis nie działa / błąd | Format komendy to `P=<id> T=<typ> V=<wartość>` ze **spacjami**, nie `&` | To już naprawione w kodzie panelu — jeśli robisz to ręcznie przez konsolę, pilnuj spacji |

## Jak zdiagnozować problem samodzielnie

1. Sprawdź, czy kontroler w ogóle odpowiada:
   ```bash
   curl http://<IP>/command?plain=%5BESP800%5D
   ```
   Powinno zwrócić linię z `FW target:grbl-embedded`.
2. Sprawdź tryb karty SD:
   ```bash
   curl "http://<IP>/upload?path=/"
   ```
   Powinno zwrócić listę plików i rozmiar karty SD (w GB, nie KB —
   jeśli widzisz rozmiar rzędu kilkuset KB, to pamięć wewnętrzna flash,
   nie SD).
3. Jeśli coś w panelu milczy mimo że HTTP działa, otwórz konsolę
   developerską przeglądarki (F12) → zakładka Network/Console — tam
   zobaczysz realne błędy JS.
