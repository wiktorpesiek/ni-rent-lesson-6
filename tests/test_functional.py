"""Testy funkcjonalne z perspektywy zarządcy najmu.

Sprawdzają całą ścieżkę biznesową:
get_apartment_costs -> get_settlement -> create_tenants_settlements.
"""
import pytest

from src.manager import Manager
from src.models import Bill, Parameters, Transfer


def _settle(manager: Manager, apartment_key: str, year: int, month: int):
    costs = manager.get_apartment_costs(apartment_key, year, month)
    settlement = manager.get_settlement(apartment_key, year, month)
    tenants_settlements = manager.create_tenants_settlements(settlement)
    return costs, settlement, tenants_settlements


# ---------------------------------------------------------------------------
# Integralność rozliczeń: "pieniądze nie znikają"
# ---------------------------------------------------------------------------

def test_integrity_base_data_polanka_2025_01():
    manager = Manager(Parameters())

    costs, settlement, tenants_settlements = _settle(manager, 'apart-polanka', 2025, 1)

    assert costs == 910.0
    assert settlement.total_due_pln == costs
    assert len(tenants_settlements) == 3
    assert sum(t.total_due_pln for t in tenants_settlements) == pytest.approx(910.0, abs=0.01)
    for tenant_settlement in tenants_settlements:
        assert tenant_settlement.total_due_pln == pytest.approx(910.0 / 3)


def test_integrity_amount_not_divisible_evenly():
    manager = Manager(Parameters())
    manager.bills.append(Bill(
        apartment='apart-polanka',
        date_due='2025-02-20',
        settlement_year=2025,
        settlement_month=1,
        amount_pln=90.0,
        type='water',
    ))

    costs, settlement, tenants_settlements = _settle(manager, 'apart-polanka', 2025, 1)

    assert costs == 1000.0
    assert len(tenants_settlements) == 3
    assert sum(t.total_due_pln for t in tenants_settlements) == pytest.approx(settlement.total_due_pln, abs=0.01)


def test_integrity_single_tenant_pays_everything():
    manager = Manager(Parameters())
    del manager.tenants['tenant-2']
    del manager.tenants['tenant-3']

    costs, settlement, tenants_settlements = _settle(manager, 'apart-polanka', 2025, 1)

    assert len(tenants_settlements) == 1
    assert tenants_settlements[0].tenant == 'Jan Nowak'
    assert tenants_settlements[0].total_due_pln == costs == 910.0


def test_integrity_month_without_bills():
    manager = Manager(Parameters())

    costs, settlement, tenants_settlements = _settle(manager, 'apart-polanka', 2025, 2)

    assert costs == 0.0
    assert settlement.total_due_pln == 0.0
    assert len(tenants_settlements) == 3
    assert sum(t.total_due_pln for t in tenants_settlements) == 0.0


# ---------------------------------------------------------------------------
# Podatek od najmu: Manager.get_tax(year, month, tax_rate) -> int
# ---------------------------------------------------------------------------

def test_tax_base_data_january_2025():
    manager = Manager(Parameters())
    # 3 x 2500 = 7500; 7500 * 0.085 = 637.5 -> 638 (HALF-UP)
    tax = manager.get_tax(2025, 1, 0.085)
    assert tax == 638
    assert isinstance(tax, int)


def test_tax_other_rate():
    manager = Manager(Parameters())
    assert manager.get_tax(2025, 1, 0.12) == 900


def test_tax_month_without_transfers_is_zero():
    manager = Manager(Parameters())
    tax = manager.get_tax(2025, 2, 0.085)
    assert tax == 0
    assert isinstance(tax, int)


def test_tax_transfer_without_settlement_uses_date():
    manager = Manager(Parameters())
    manager.transfers.append(Transfer(
        amount_pln=1000.0,
        date='2025-01-20',
        settlement_year=None,
        settlement_month=None,
        tenant='tenant-1',
    ))
    # (7500 + 1000) * 0.085 = 722.5 -> 723
    assert manager.get_tax(2025, 1, 0.085) == 723


def test_tax_ignores_transfers_from_other_periods():
    manager = Manager(Parameters())
    manager.transfers.append(Transfer(
        amount_pln=2500.0, date='2025-02-03',
        settlement_year=2025, settlement_month=2, tenant='tenant-1',
    ))
    manager.transfers.append(Transfer(
        amount_pln=2500.0, date='2024-01-04',
        settlement_year=2024, settlement_month=1, tenant='tenant-2',
    ))
    manager.transfers.append(Transfer(
        amount_pln=999.0, date='2025-03-01',
        settlement_year=None, settlement_month=None, tenant='tenant-3',
    ))
    assert manager.get_tax(2025, 1, 0.085) == 638
    assert manager.get_tax(2025, 2, 0.1) == 250
    assert manager.get_tax(2024, 1, 0.1) == 250


def test_tax_settlement_period_has_priority_over_date():
    manager = Manager(Parameters())
    # przelew wykonany w lutym, ale zaksięgowany na styczeń
    manager.transfers.append(Transfer(
        amount_pln=500.0, date='2025-02-02',
        settlement_year=2025, settlement_month=1, tenant='tenant-1',
    ))
    assert manager.get_tax(2025, 1, 0.1) == 800
    assert manager.get_tax(2025, 2, 0.1) == 0


@pytest.mark.parametrize('month', [0, 13])
def test_tax_invalid_month_raises(month):
    manager = Manager(Parameters())
    with pytest.raises(ValueError):
        manager.get_tax(2025, month, 0.085)


@pytest.mark.parametrize('tax_rate', [-0.1, 1.5])
def test_tax_invalid_rate_raises(tax_rate):
    manager = Manager(Parameters())
    with pytest.raises(ValueError):
        manager.get_tax(2025, 1, tax_rate)

# ---------------------------------------------------------------------------
# Testy niezależne od plików data/ (dane zdefiniowane w teście, fixture make_manager)
# ---------------------------------------------------------------------------

APARTMENT = {
    'apart-test': {
        'key': 'apart-test',
        'name': 'Testowe',
        'location': 'Testowa 1',
        'area_m2': 50,
        'rooms': {
            'room-a': {'name': 'Room A', 'area_m2': 15},
            'room-b': {'name': 'Room B', 'area_m2': 12},
            'room-c': {'name': 'Room C', 'area_m2': 10},
        },
    }
}


def _tenant(name: str, room: str, rent: float) -> dict:
    return {
        'name': name,
        'apartment': 'apart-test',
        'room': room,
        'rent_pln': rent,
        'deposit_pln': 2 * rent,
        'date_agreement_from': '2025-01-01',
        'date_agreement_to': '2025-12-31',
    }


TENANTS = {
    't-1': _tenant('Anna Testowa', 'room-a', 1200.0),
    't-2': _tenant('Piotr Testowy', 'room-b', 1100.0),
    't-3': _tenant('Ola Testowa', 'room-c', 1000.0),
}


def _transfer(amount: float, date: str, tenant: str, year=None, month=None) -> dict:
    return {
        'amount_pln': amount,
        'date': date,
        'settlement_year': year,
        'settlement_month': month,
        'tenant': tenant,
    }


def test_isolated_integrity_uneven_split(make_manager):
    manager = make_manager(
        apartments=APARTMENT,
        tenants=TENANTS,
        bills=[
            {'amount_pln': 700.0, 'date_due': '2025-04-10', 'apartment': 'apart-test',
             'settlement_year': 2025, 'settlement_month': 3, 'type': 'rent'},
            {'amount_pln': 300.0, 'date_due': '2025-04-12', 'apartment': 'apart-test',
             'settlement_year': 2025, 'settlement_month': 3, 'type': 'electricity'},
        ],
    )

    costs, settlement, tenants_settlements = _settle(manager, 'apart-test', 2025, 3)

    assert costs == 1000.0
    assert len(tenants_settlements) == 3
    assert {t.tenant for t in tenants_settlements} == {'Anna Testowa', 'Piotr Testowy', 'Ola Testowa'}
    assert sum(t.total_due_pln for t in tenants_settlements) == pytest.approx(settlement.total_due_pln, abs=0.01)


def test_isolated_tax_half_up_and_date_fallback(make_manager):
    manager = make_manager(
        apartments=APARTMENT,
        tenants=TENANTS,
        transfers=[
            _transfer(1500.0, '2025-03-02', 't-1', 2025, 3),
            _transfer(1250.0, '2025-03-05', 't-2'),            # brak okresu -> data (03/2025)
            _transfer(1000.0, '2025-04-01', 't-3', 2025, 3),   # data z kwietnia, okres marzec
            _transfer(5000.0, '2025-04-03', 't-1', 2025, 4),   # inny miesiąc
        ],
    )

    # przychód 03/2025 = 3750; 3750 * 0.085 = 318.75 -> 319
    assert manager.get_tax(2025, 3, 0.085) == 319
    # 04/2025: 5000 * 0.085 = 425
    assert manager.get_tax(2025, 4, 0.085) == 425


def test_isolated_tax_rounds_half_up_not_bankers(make_manager):
    manager = make_manager(
        apartments=APARTMENT,
        tenants=TENANTS,
        transfers=[_transfer(25.0, '2025-05-10', 't-1', 2025, 5)],
    )

    # 25 * 0.1 = 2.5 -> 3 (round() dałby 2)
    assert manager.get_tax(2025, 5, 0.1) == 3
    assert manager.get_tax(2025, 6, 0.1) == 0