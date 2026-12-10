import json

import pytest

from src.manager import Manager
from src.models import Parameters


@pytest.fixture
def make_manager(tmp_path):
    """Fabryka Managera na danych zdefiniowanych w teście.

    Zapisuje przekazane słowniki/listy jako pliki JSON w katalogu tymczasowym
    (tmp_path) i zwraca Manager wczytujący dane właśnie z tych plików.
    Dzięki temu test nie zależy od zawartości katalogu data/.
    """
    def _make_manager(apartments=None, tenants=None, transfers=None, bills=None) -> Manager:
        files = {
            'apartments': (apartments if apartments is not None else {}),
            'tenants': (tenants if tenants is not None else {}),
            'transfers': (transfers if transfers is not None else []),
            'bills': (bills if bills is not None else []),
        }
        paths = {}
        for name, content in files.items():
            path = tmp_path / f'{name}.json'
            path.write_text(json.dumps(content), encoding='utf-8')
            paths[f'{name}_json_path'] = str(path)
        return Manager(Parameters(**paths))

    return _make_manager
