"""Defined benefit pension valuation.

Plain Python with no Django imports. Uses the mortality and annuity
functions from life.engine.

Benefit: yearly pension = accrual rate x years of service x final salary,
paid yearly in advance for life from retirement age.

Method: projected unit credit.
  - Liability: pension earned for service to date, on salary projected to retirement.
  - Service cost: the extra pension earned by one more year of service.
Members at or over retirement age are treated as pensioners already being paid.

Mortality: PMA92C20 for men and PFA92C20 for women (Orange Book).
"""

from dataclasses import dataclass

from life.engine import annuity_due, deferred_annuity_due

TABLE_FOR_SEX = {"M": "PMA92C20", "F": "PFA92C20"}


@dataclass
class Assumptions:
    discount_rate: float = 0.04
    salary_growth: float = 0.03
    accrual_rate: float = 1 / 60


@dataclass
class MemberData:
    name: str
    age: int
    salary: float
    service: float  # years of service so far
    retirement_age: int = 65
    sex: str = "M"  # "M" or "F"


def value_member(m: MemberData, a: Assumptions) -> dict:
    table = TABLE_FOR_SEX[m.sex]
    years_to_retirement = max(m.retirement_age - m.age, 0)
    if years_to_retirement > 0:
        status = "Active"
        final_salary = m.salary * (1 + a.salary_growth) ** years_to_retirement
        factor = deferred_annuity_due(m.age, a.discount_rate, years_to_retirement, table)
        service_cost = a.accrual_rate * final_salary * factor
    else:
        status = "Pensioner"
        final_salary = m.salary
        factor = annuity_due(m.age, a.discount_rate, None, table)
        service_cost = 0.0
    pension = a.accrual_rate * m.service * final_salary
    return {
        "name": m.name,
        "status": status,
        "table": table,
        "age": m.age,
        "final_salary": final_salary,
        "pension": pension,
        "annuity_factor": factor,
        "liability": pension * factor,
        "service_cost": service_cost,
    }


def value_scheme(members: list[MemberData], a: Assumptions) -> dict:
    results = [value_member(m, a) for m in members]
    return {
        "members": results,
        "total_liability": sum(r["liability"] for r in results),
        "total_service_cost": sum(r["service_cost"] for r in results),
        "total_salary": sum(m.salary for m in members),
    }
