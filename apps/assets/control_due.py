"""Calcul calendaire de prochaine echeance : conserve les fins de mois."""
import calendar
from datetime import date

PERIODS = (3, 6, 12, 24)


def next_due_date(performed_on: date, months: int) -> date:
    if months not in PERIODS:
        raise ValueError("Periodicite non reconnue.")
    target_month = performed_on.month - 1 + months
    year = performed_on.year + target_month // 12
    month = target_month % 12 + 1
    day = min(performed_on.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)
