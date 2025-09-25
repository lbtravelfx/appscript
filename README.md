# Budżet domowy

Aplikacja webowa do zarządzania budżetem domowym z obsługą wielu użytkowników, importem wyciągów bankowych z Excela i przełącznikiem motywu jasny/ciemny.

## Funkcjonalności

- rejestracja i logowanie użytkowników,
- dashboard z podsumowaniami miesiąca, historią i kontrolą realizacji budżetu,
- zarządzanie transakcjami (dochody, koszty, oszczędności),
- import transakcji z arkuszy Excel (kolumny: data, transakcja, kwota, kategoria, podkategoria),
- zarządzanie kategoriami i ich typami,
- możliwość definiowania budżetów miesięcznych dla każdego rodzaju przepływów,
- przełączanie motywu jasny/ciemny zapamiętywane w przeglądarce.

## Wymagania

- Python 3.11+

## Szybki start krok po kroku

1. **Sklonuj repozytorium i przejdź do katalogu projektu**:
   ```bash
   git clone <URL_do_repozytorium>
   cd appscript
   ```
2. **(Opcjonalnie) utwórz i aktywuj wirtualne środowisko** – dzięki temu zależności projektu nie będą mieszały się z innymi
   projektami:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```
3. **Zainstaluj wymagane paczki**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Utwórz katalog `instance/` (jeśli jeszcze nie istnieje)** – tutaj będzie przechowywana baza danych SQLite:
   ```bash
   mkdir -p instance
   ```
5. **Zainicjalizuj bazę danych** (pierwsze uruchomienie). Komenda utworzy plik `instance/app.db` z tabelami aplikacji:
   ```bash
   flask --app app.py shell -c "from app import db; db.create_all()"
   ```
6. **Uruchom serwer deweloperski**:
   ```bash
   flask --app app.py run
   ```
7. **Wejdź w przeglądarce na `http://127.0.0.1:5000`** i załóż konto użytkownika, aby rozpocząć pracę z aplikacją.

> 💡 Jeśli chcesz restartować serwer automatycznie po zmianach w kodzie, ustaw zmienną środowiskową `FLASK_DEBUG=1`
> przed komendą `flask run`.

Domyślnie aplikacja używa lokalnej bazy SQLite (`instance/app.db`). Jeżeli chcesz użyć innej bazy danych, skonfiguruj zmienną
`DATABASE_URL` w środowisku systemowym zgodnie z dokumentacją SQLAlchemy.

## Co zrobić po pierwszym uruchomieniu?

1. **Utwórz kategorie** w zakładce **Kategorie** – możesz przygotować własny zestaw kategorii dla dochodów, kosztów i
   oszczędności. Każdy użytkownik zarządza swoimi kategoriami niezależnie.
2. **Dodaj budżety miesięczne** dla poszczególnych kategorii w zakładce **Budżety** (sekcja w dashboardzie). Pozwoli to
   monitorować realizację planu finansowego.
3. **Zaimportuj historię transakcji**:
   - przejdź do zakładki **Transakcje**,
   - w sekcji „Import z Excela” wybierz plik `.xls` lub `.xlsx` z kolumnami `data`, `transakcja`, `kwota`, `kategoria`,
     `podkategoria`,
   - potwierdź import. Nowe kategorie zostaną utworzone automatycznie (domyślnie jako koszty – w razie potrzeby zmień typ w
     zakładce **Kategorie**).
4. **Dodawaj i edytuj transakcje ręcznie** – formularz „Dodaj transakcję” znajduje się nad listą transakcji. Możesz filtrować
   dane po typie, kategorii, dacie i słowach kluczowych.
5. **Śledź wyniki na dashboardzie** – zakładka **Dashboard** pokazuje miesięczne podsumowania, wykres przepływów oraz stan
   realizacji budżetów.

## Przydatne wskazówki

- Przełącznik motywu jasny/ciemny znajduje się w pasku nawigacyjnym. Wybrany motyw jest zapisywany w pamięci przeglądarki.
- W przypadku problemów z importem Excela upewnij się, że daty są sformatowane w sposób rozpoznawalny przez Pandas (np.
  `YYYY-MM-DD`).
- Jeżeli chcesz zresetować dane, usuń plik `instance/app.db` i ponownie wykonaj krok 5 z sekcji „Szybki start”.
- Aplikacja korzysta z mechanizmu logowania wbudowanego we Flask-Login – aby zabezpieczyć konto w środowisku produkcyjnym,
  ustaw własny klucz `SECRET_KEY` w zmiennej środowiskowej przed uruchomieniem serwera.

## Import danych z Excela

1. Przygotuj plik Excel (`.xls` lub `.xlsx`) z arkuszem zawierającym kolumny: `data`, `transakcja`, `kwota`, `kategoria`, `podkategoria`.
2. Zaloguj się do aplikacji i przejdź do zakładki **Transakcje**.
3. W sekcji „Import z Excela” wybierz plik i prześlij go.
4. Nowe kategorie zostaną automatycznie utworzone jako koszty — w razie potrzeby zmień ich typ w zakładce **Kategorie**.

## Zmiana motywu

Przełącznik motywu znajduje się w pasku nawigacyjnym. Wybrany motyw jest zapamiętywany w pamięci przeglądarki.
