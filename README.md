# NI rent

Aplikacja do rozliczania najmowanych mieszkań.

## Getting started

- Używając *Python3.12* utwórz *venv* i zainstaluj zależności

```sh
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```


## Testy a dane zewnętrzne

Testy, które wczytują pliki z katalogu `data/`, są kruche: wystarczy dopisać rachunek lub zmienić przelew, aby zaczęły failować, choć kod działa poprawnie. Taki test nie opisuje też własnych założeń, bo oczekiwane wartości (np. 910 PLN) wynikają z pliku, którego nie widać w kodzie testu. Rozwiązaniem jest fixture `make_manager` z `tests/conftest.py`: przyjmuje słowniki i listy (mieszkania, najemcy, przelewy, rachunki), zapisuje je jako JSON w katalogu tymczasowym `tmp_path` i zwraca gotowy `Manager`. Każdy test sam definiuje swoje dane, więc jest czytelny, powtarzalny i odizolowany od innych testów. Katalog tymczasowy jest tworzony osobno dla każdego testu i sprzątany przez pytest, dlatego testy nie modyfikują prawdziwych plików. Testy na prawdziwych danych warto zostawić w niewielkiej liczbie jako smoke testy, które sprawdzają, że pliki w `data/` w ogóle się wczytują i są spójne (np. klucze mieszkań u najemców). Logikę biznesową, taką jak podział kosztów czy podatek, lepiej sprawdzać na danych zdefiniowanych w teście.