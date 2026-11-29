# OctoLaserGRBL

Lekki, własny panel webowy do sterowania laserem/CNC opartym na kontrolerze
z modułem WiFi ESP3D (np. MKS DLC32, GRBL 1.1) — zastępuje (lub uzupełnia)
stockowy WebUI ESP3D jednym plikiem HTML, bez żadnych zależności, frameworków
ani instalacji. Powstał, bo stockowy interfejs ESP3D jest ciężki, wolny
i nie ma kilku rzeczy, które się realnie przydają przy obsłudze lasera
(suwak mocy, lista plików `.nc` z kartą SD, edytor ustawień GRBL/ESP3D jako
tabela zamiast surowego `$$`).

Panel istnieje w dwóch wariantach:

- **`index.html` + `server.py`** — wersja deweloperska uruchamiana lokalnie
  na komputerze (`python server.py`, potem `http://localhost:8765`).
  `server.py` pełni rolę proxy, bo przeglądarka nie może ominąć CORS ani
  otworzyć surowego gniazda TCP do portu 8080 (kanał komend GRBL).
- **`index_device.html`** — samodzielna wersja wgrywana bezpośrednio na
  kartę pamięci ESP3D jako `index.html.gz`, zastępująca stockowy WebUI.
  Gotowy, wygenerowany plik `index.html.gz` jest w `dist/`.

## Szybki start

```bash
python server.py
# otwórz http://localhost:8765, wpisz IP swojego kontrolera i działaj
```

Żeby wgrać panel NA sam kontroler (zamiast/obok stockowego ESP3D WebUI),
użyj zakładki **Update** w panelu (przycisk "Update" + wybór pliku
`dist/index.html.gz`), albo zobacz `docs/INSTALL.md` po kroku ręcznym.

## Funkcje

| Zakładka | Co robi |
|---|---|
| Home | Jog (X/Y), Home/Unlock, SET HOME (`G92 X0 Y0`), suwak mocy lasera + M4/M5/Test, lista plików `.nc` z karty SD (👁️ podgląd ścieżek / start / usuń), okno podglądu G-code z pozycją lasera na żywo |
| Konfiguracja GRBL | Wczytaj/edytuj/zapisz `$$`, import/export do pliku |
| Konfiguracja ESP | Wczytaj/edytuj/zapisz ustawienia sieciowe ESP3D (`[ESP400]`/`[ESP401]`) jako tabela z polami/suwakami/listami zamiast surowego JSON |
| Info | Dane urządzenia (`[ESP420]`/`[ESP800]`) |
| Update | Aktualizacja WebGui (`index.html.gz`) na urządzeniu, restart ESP3D, podgląd plików na karcie |

## Dokumentacja

| Plik | Opis |
|---|---|
| `docs/INSTALL.md` | Instalacja krok po kroku (lokalnie i na urządzeniu) |
| `docs/ARCHITECTURE.md` | Jak to działa, dlaczego proxy, przepływ danych |
| `docs/TROUBLESHOOTING.md` | Typowe problemy i jak je rozwiązać |

## Zrzuty ekranu

![Home](assets/screenshots/01_panel_home.png)

Praca lasera: podgląd ścieżek G-code ze śledzeniem pozycji, podgląd z kamery i konsola z aktualnie wykonywanymi komendami.

![Praca lasera](assets/screenshots/02_panel_praca_lasera.jpg)

## Wymagania

- Python 3.x (tylko biblioteka standardowa — żadnych zależności)
- Kontroler z firmware ESP3D w trybie GRBL (`FW target: grbl-embedded`)
- Nowoczesna przeglądarka

## Licencja

MIT — zobacz [LICENSE](LICENSE).
