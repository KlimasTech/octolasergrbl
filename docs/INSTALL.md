# Instalacja

## Wariant 1: lokalnie na komputerze (proxy)

Najprostszy sposób — panel działa u Ciebie na komputerze i gada z
kontrolerem przez sieć lokalną.

1. Zainstaluj Python 3 (jeśli go nie masz).
2. Sklonuj/pobierz to repo.
3. Uruchom:
   ```bash
   python server.py
   ```
4. Otwórz `http://localhost:8765` w przeglądarce.
5. W polu **IP** u góry wpisz adres IP kontrolera (np. `192.168.1.50`) —
   znajdziesz go np. w ustawieniach routera albo w logu szeregowym
   kontrolera przy starcie.

Serwer serwuje plik na żywo — po każdej edycji `index.html` wystarczy
odświeżyć stronę (F5), bez restartu `server.py`.

## Wariant 2: wgranie panelu NA kontroler (zastąpienie stockowego WebUI)

Dzięki temu panel otwiera się bezpośrednio pod adresem IP kontrolera,
bez potrzeby trzymania włączonego komputera z `server.py`.

### Przez panel (zalecane)

1. Uruchom panel lokalnie (Wariant 1) i połącz się z kontrolerem (wpisz
   jego IP, upewnij się że widzisz status `Idle`/`Alarm` w prawym górnym rogu).
2. Przejdź do zakładki **Update**.
3. Kliknij **Update**, wybierz plik `dist/index.html.gz` z tego repo
   (albo wygeneruj świeży — patrz niżej).
4. Po wgraniu kliknij **Restart** — kontroler zrestartuje ESP3D (strona
   na chwilę zniknie, wróci po ok. 10-15 s).
5. Otwórz `http://<IP kontrolera>` — powinieneś zobaczyć ten sam panel,
   teraz serwowany bezpośrednio z urządzenia.

### Ręcznie (bez panelu), np. przez stockowy ESP3D WebUI

1. Zbuduj gzip z `index_device.html`:
   ```bash
   python -c "import gzip; open('index.html.gz','wb').write(gzip.compress(open('index_device.html','rb').read(), 9))"
   ```
2. W stockowym ESP3D WebUI → zakładka plików → wgraj `index.html.gz` do
   katalogu głównego (root `/`) pamięci wewnętrznej urządzenia (SPIFFS),
   NIE na kartę SD.
3. Zrestartuj ESP3D (np. komendą `[ESP444]RESTART` albo power-cycle).

## Weryfikacja po instalacji

- `http://<IP>/command?plain=%5BESP800%5D` powinno zwrócić linię z
  `FW target:grbl-embedded`.
- Zakładka **Konfiguracja GRBL** → **Wczytaj** powinna pokazać ok. 30-50
  parametrów `$N=wartość`.
- Zakładka **Home** → lista plików powinna pokazać realną zawartość
  karty SD (jeśli kontroler ma `Direct SD` w `[ESP800]`) albo pamięci
  wewnętrznej.

Jeśli coś nie działa, zobacz `TROUBLESHOOTING.md`.
