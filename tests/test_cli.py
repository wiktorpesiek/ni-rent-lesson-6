import pytest

from main import main


def test_cli_monthly_settlement_ok(capsys):
    exit_code = main(['apart-polanka', '2025', '1'])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert 'Polanka' in out
    assert '01/2025' in out
    assert '910' in out
    for name in ['Jan Nowak', 'Adam Kowalski', 'Ewa Adamska']:
        assert name in out
    assert 'ZALEGŁOŚĆ' not in out


def test_cli_without_arguments_prints_summary(capsys):
    exit_code = main([])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert 'APARTMENTS' in out
    assert 'TENANTS' in out


@pytest.mark.parametrize('argv', [
    ['apart-polanka'],
    ['apart-polanka', '2025'],
    ['apart-polanka', '2025', '1', 'extra'],
])
def test_cli_wrong_number_of_arguments(argv, capsys):
    exit_code = main(argv)
    err = capsys.readouterr().err

    assert exit_code == 1
    assert 'Użycie: python main.py [<apartment_key> <year> <month>]' in err


def test_cli_month_out_of_range(capsys):
    assert main(['apart-polanka', '2025', '13']) == 1
    assert 'miesiąc' in capsys.readouterr().err


def test_cli_year_not_a_number(capsys):
    assert main(['apart-polanka', 'abc', '1']) == 1
    assert 'liczbami' in capsys.readouterr().err


def test_cli_unknown_apartment(capsys):
    assert main(['apart-nieistniejace', '2025', '1']) == 1
    assert 'nie istnieje' in capsys.readouterr().err
