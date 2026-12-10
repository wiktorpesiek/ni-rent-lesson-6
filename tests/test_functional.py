"""Testy funkcjonalne z perspektywy zarządcy najmu.

Sprawdzają całą ścieżkę biznesową:
get_apartment_costs -> get_settlement -> create_tenants_settlements.
"""
import pytest

from src.manager import Manager
from src.models import Bill, Parameters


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
