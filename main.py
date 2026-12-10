import sys

from src.manager import Manager
from src.models import Parameters


def print_section_header(title: str):
    """Print a formatted section header"""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}")


def print_subsection_header(title: str):
    """Print a formatted subsection header"""
    print(f"\n  {title}")
    print(f"  {'-' * 40}")


def format_currency(amount: float) -> str:
    """Format amount as currency"""
    return f"{amount:,.2f} PLN"


def display_apartments(manager):
    """Display all apartments with their rooms and bills"""
    print_section_header("APARTMENTS")
    
    for apartment in manager.apartments.values():
        print(f"\n📍 {apartment.name} ({apartment.key})")
        print(f"   Location: {apartment.location}")
        print(f"   Total Area: {apartment.area_m2} m²")
        
        print_subsection_header("Rooms")
        for room in apartment.rooms.values():
            print(f"      • {room.name:<25} {room.area_m2:>6} m²")
        
        # Find bills for this apartment
        apartment_bills = [bill for bill in manager.bills if bill.apartment == apartment.key]
        if apartment_bills:
            print_subsection_header("Bills")
            for bill in apartment_bills:
                month_year = f"{bill.settlement_month}/{bill.settlement_year}" if bill.settlement_month and bill.settlement_year else "N/A"
                print(f"      • {bill.type:<15} {format_currency(bill.amount_pln):>15}  Due: {bill.date_due}  Period: {month_year}")


def display_tenants(manager):
    """Display all tenants with their details and transfers"""
    print_section_header("TENANTS")
    
    for tenant in manager.tenants.values():
        print(f"\n👤 {tenant.name}")
        print(f"   Apartment: {tenant.apartment}")
        print(f"   Room: {tenant.room}")
        print(f"   Rent: {format_currency(tenant.rent_pln)}/month")
        print(f"   Deposit: {format_currency(tenant.deposit_pln)}")
        print(f"   Agreement: {tenant.date_agreement_from} to {tenant.date_agreement_to}")
        
        # Find transfers for this tenant
        tenant_transfers = [transfer for transfer in manager.transfers if transfer.tenant == tenant.name]
        if tenant_transfers:
            print_subsection_header("Transfers")
            for transfer in tenant_transfers:
                month_year = f"{transfer.settlement_month}/{transfer.settlement_year}" if transfer.settlement_month and transfer.settlement_year else "N/A"
                print(f"      • {format_currency(transfer.amount_pln):>15}  Date: {transfer.date}  Period: {month_year}")


USAGE = "Użycie: python main.py [<apartment_key> <year> <month>]"


def display_summary(manager):
    """Display full summary of apartments and tenants"""
    display_apartments(manager)
    display_tenants(manager)
    print(f"\n{'=' * 70}\n")


def display_monthly_settlement(manager, apartment_key: str, year: int, month: int):
    """Display settlement of a single apartment for a given month"""
    apartment = manager.apartments[apartment_key]
    print_section_header(f"ROZLICZENIE: {apartment.name} ({apartment.key}) - {month:02d}/{year}")

    print_subsection_header("Rachunki")
    bills = [bill for bill in manager.bills
             if bill.apartment == apartment_key and bill.settlement_year == year and bill.settlement_month == month]
    if not bills:
        print("      (brak rachunków w tym miesiącu)")
    for bill in bills:
        print(f"      • {bill.type:<15} {format_currency(bill.amount_pln):>15}  Termin: {bill.date_due}")
    settlement = manager.get_settlement(apartment_key, year, month)
    print(f"      {'SUMA':<17} {format_currency(settlement.total_due_pln):>15}")

    print_subsection_header("Najemcy")
    tenants_settlements = manager.create_tenants_settlements(settlement)
    name_to_key = {tenant.name: key for key, tenant in manager.tenants.items()
                   if tenant.apartment == apartment_key}

    header = f"      {'Najemca':<18} {'Udział':>12} {'Czynsz':>12} {'Wpłaty':>12} {'Saldo':>12}  Status"
    print(header)
    print(f"      {'-' * (len(header) - 6)}")

    total_rent = total_transfers = total_balance = 0.0
    for tenant_settlement in tenants_settlements:
        tenant_key = name_to_key[tenant_settlement.tenant]
        tenant = manager.tenants[tenant_key]
        transfers = sum(transfer.amount_pln for transfer in manager.transfers
                        if transfer.tenant == tenant_key
                        and manager.transfer_period(transfer) == (year, month))
        balance = transfers - (tenant.rent_pln + tenant_settlement.total_due_pln)
        status = "OK" if balance >= -0.005 else "ZALEGŁOŚĆ"
        total_rent += tenant.rent_pln
        total_transfers += transfers
        total_balance += balance
        print(f"      {tenant.name:<18} {tenant_settlement.total_due_pln:>12,.2f} {tenant.rent_pln:>12,.2f} "
              f"{transfers:>12,.2f} {balance:>12,.2f}  {status}")

    print_subsection_header("Podsumowanie mieszkania")
    print(f"      Rachunki:          {format_currency(settlement.total_due_pln):>15}")
    print(f"      Czynsze:           {format_currency(total_rent):>15}")
    print(f"      Należność razem:   {format_currency(settlement.total_due_pln + total_rent):>15}")
    print(f"      Wpłaty:            {format_currency(total_transfers):>15}")
    print(f"      Saldo:             {format_currency(total_balance):>15}")
    print(f"\n{'=' * 70}\n")


def main(argv: list[str]) -> int:
    if len(argv) == 0:
        display_summary(Manager(Parameters()))
        return 0

    if len(argv) != 3:
        print("Błąd: nieprawidłowa liczba argumentów.", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 1

    apartment_key, year_arg, month_arg = argv
    try:
        year = int(year_arg)
        month = int(month_arg)
    except ValueError:
        print("Błąd: rok i miesiąc muszą być liczbami całkowitymi.", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 1

    if month < 1 or month > 12:
        print(f"Błąd: miesiąc musi być z zakresu 1..12 (podano {month}).", file=sys.stderr)
        return 1

    manager = Manager(Parameters())
    if apartment_key not in manager.apartments:
        print(f"Błąd: mieszkanie '{apartment_key}' nie istnieje.", file=sys.stderr)
        return 1

    display_monthly_settlement(manager, apartment_key, year, month)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))