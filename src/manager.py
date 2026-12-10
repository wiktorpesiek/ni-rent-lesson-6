from src.models import Apartment, Bill, Parameters, Tenant, TenantSettlement, Transfer, ApartmentSettlement
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Tuple

class Manager:
    def __init__(self, parameters: Parameters):
        self.parameters = parameters 

        self.apartments = {}
        self.tenants = {}
        self.transfers = []
        self.bills = []
       
        self.load_data()

    def load_data(self):
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)

    def check_tenants_apartment_keys(self) -> bool:
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment_costs(self, apartment_key: str, year: int = None, month: int = None) -> float | None:
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if bill.apartment == apartment_key and (year is None or bill.settlement_year == year) and (month is None or bill.settlement_month == month):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(self, apartment_key: str, year: int, month: int) -> ApartmentSettlement | None:
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None
        
        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost
        )
    
    def create_tenants_settlements(self, apartment_settlement: ApartmentSettlement) -> List[TenantSettlement] | None:
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [tenant for tenant in self.tenants.values() if tenant.apartment == apartment_settlement.apartment]
        if not tenants_in_apartment:
            return []
        
        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln / len(tenants_in_apartment)
            )
        for tenant in tenants_in_apartment ]

    @staticmethod
    def _transfer_period(transfer: Transfer) -> Tuple[int, int]:
        """Zwraca (rok, miesiąc), do którego przypisany jest przelew.

        Priorytet ma okres rozliczeniowy (settlement_year/settlement_month);
        jeśli nie jest podany, okres wynika z daty przelewu (YYYY-MM-DD).
        """
        if transfer.settlement_year is not None and transfer.settlement_month is not None:
            return transfer.settlement_year, transfer.settlement_month
        year, month, _ = transfer.date.split('-')
        return int(year), int(month)

    def get_tax(self, year: int, month: int, tax_rate: float) -> int:
        """Oblicza podatek od najmu za wskazany miesiąc.

        Przychód to suma kwot wszystkich przelewów przypisanych do danego
        roku i miesiąca (każdy przelew jest opodatkowany). Przelew przypisuje
        się według settlement_year/settlement_month, a gdy ich brak - według
        daty przelewu.

        Podatek = przychód * tax_rate, zaokrąglony do pełnych złotych
        w trybie HALF-UP (np. 637.5 -> 638).

        :param year: rok rozliczenia
        :param month: miesiąc rozliczenia (1..12)
        :param tax_rate: stawka podatku z przedziału [0, 1], np. 0.085
        :return: kwota podatku w pełnych złotych (int); 0, gdy brak przelewów
        :raises ValueError: gdy miesiąc jest spoza 1..12 lub stawka spoza [0, 1]
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if tax_rate < 0 or tax_rate > 1:
            raise ValueError("Tax rate must be between 0 and 1")

        income = sum(
            (Decimal(str(transfer.amount_pln))
             for transfer in self.transfers
             if self._transfer_period(transfer) == (year, month)),
            Decimal('0'),
        )
        tax = income * Decimal(str(tax_rate))
        return int(tax.quantize(Decimal('1'), rounding=ROUND_HALF_UP))

    