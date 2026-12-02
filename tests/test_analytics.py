from datetime import date

import pandas as pd
import pytest

from ems import analytics as an

TODAY = date(2025, 1, 1)


@pytest.fixture
def employees() -> pd.DataFrame:
    rows = [
        # Emp_id, first, gender, dob, joined, job, dept, salary
        (1, "Asha", "Female", "1995-01-01", "2024-07-01", "Engineer", "IT", 90_000),
        (2, "Ravi", "Male", "1990-06-15", "2020-01-01", "Engineer", "IT", 100_000),
        (3, "Meera", "Female", "1988-03-10", "2018-01-01", "Engineer", "IT", 95_000),
        (4, "Karan", "Male", "1992-09-09", "2022-01-01", "Engineer", "IT", 98_000),
        (5, "Neha", "Female", "1999-12-31", "2024-12-01", "Engineer", "IT", 92_000),
        (6, "Arjun", "Male", "1985-01-01", "2016-05-01", "Engineer", "IT", 104_000),
        (7, "Priya", "Female", "1993-02-02", "2021-03-01", "Accountant", "Finance", 50_000),
        (8, "Vikram", "Male", "1994-04-04", "2023-03-01", "Accountant", "Finance", 52_000),
        (9, "Divya", "Female", "1991-05-05", "2019-03-01", "Accountant", "Finance", 400_000),
    ]
    df = pd.DataFrame(
        rows, columns=["Emp_id", "First_name", "Gender", "DOB", "Join_date", "Job_desig", "Dept_name", "Salary"]
    )
    df["Last_name"] = "Test"
    df["DOB"] = pd.to_datetime(df["DOB"])
    df["Join_date"] = pd.to_datetime(df["Join_date"])
    return an.enrich_employees(df, today=TODAY)


@pytest.fixture
def attendance(employees) -> pd.DataFrame:
    days = pd.bdate_range("2024-12-02", "2024-12-13")  # two working weeks
    rows = [(emp, d, "Present") for emp in employees["Emp_id"] for d in days]
    df = pd.DataFrame(rows, columns=["Emp_id", "Date", "Status"])
    # Employee 1: three separate one-day absences. Employee 2: one three-day absence.
    for day in ("2024-12-02", "2024-12-04", "2024-12-06"):
        df.loc[(df.Emp_id == 1) & (df.Date == day), "Status"] = "Absent"
    for day in ("2024-12-09", "2024-12-10", "2024-12-11"):
        df.loc[(df.Emp_id == 2) & (df.Date == day), "Status"] = "Absent"
    df.loc[(df.Emp_id == 3) & (df.Date == "2024-12-13"), "Status"] = "Medical Leave"
    return an.enrich_attendance(df, employees)


def test_enrich_employees_adds_age_tenure_and_bands(employees):
    asha = employees.set_index("Emp_id").loc[1]
    assert asha["Age"] == 30
    assert asha["Tenure_years"] == pytest.approx(0.5, abs=0.01)
    assert asha["Tenure_band"] == "< 1 year"
    assert asha["Age_band"] == "30-34"
    assert asha["Name"] == "Asha Test"


def test_workforce_kpis(employees):
    kpi = an.workforce_kpis(employees)
    assert kpi["headcount"] == 9
    assert kpi["median_salary"] == 95_000
    assert kpi["female_share"] == pytest.approx(55.6)


def test_headcount_by_department_shares_sum_to_100(employees):
    counts = an.headcount_by(employees, "Dept_name")
    assert counts.iloc[0].to_dict() == {"Dept_name": "IT", "Employees": 6, "Share": 66.7}
    assert counts["Share"].sum() == pytest.approx(100, abs=0.1)


def test_hiring_trend_running_total(employees):
    trend = an.hiring_trend(employees, freq="YS")
    assert trend["Hires"].sum() == 9
    assert trend["Headcount"].iloc[-1] == 9
    assert trend["Headcount"].is_monotonic_increasing


def test_salary_summary(employees):
    summary = an.salary_summary(employees, "Dept_name").set_index("Dept_name")
    assert summary.loc["IT", "Median"] == 96_500
    assert summary.loc["IT", "Employees"] == 6
    assert summary.loc["IT", "IQR"] == summary.loc["IT", "P75"] - summary.loc["IT", "P25"]


def test_gender_pay_gap_requires_enough_people(employees):
    gap = an.gender_pay_gap(employees, "Job_desig", min_group=3)
    assert gap["Job_desig"].tolist() == ["Engineer"]
    row = gap.iloc[0]
    assert row["Male_median"] == 100_000 and row["Female_median"] == 92_000
    assert row["Gap_pct"] == 8.0
    assert an.gender_pay_gap(employees, "Job_desig", min_group=4).empty


def test_salary_outliers_flags_extreme_pay(employees):
    engineers = employees[employees["Job_desig"] == "Engineer"].copy()
    assert an.salary_outliers(engineers).empty

    engineers.loc[engineers["Emp_id"] == 6, "Salary"] = 300_000
    outliers = an.salary_outliers(engineers)
    assert outliers["Emp_id"].tolist() == [6]
    assert outliers.iloc[0]["Direction"] == "Above range"


def test_attendance_kpis_and_rates(attendance):
    kpi = an.attendance_kpis(attendance)
    assert kpi["records"] == 90
    assert kpi["absence_rate"] == pytest.approx(6.7)
    assert kpi["leave_rate"] == pytest.approx(1.1)

    by_weekday = an.attendance_rate_by(attendance, "Weekday", min_records=1)
    assert by_weekday["Weekday"].tolist() == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    assert by_weekday["Records"].sum() == 90


def test_attendance_rate_by_drops_small_groups(attendance):
    assert an.attendance_rate_by(attendance, "Weekday", min_records=100).empty


def test_bradford_factor_weights_frequent_short_absences(attendance):
    ranking = an.bradford_factor(attendance, top=None).set_index("Emp_id")
    assert ranking.loc[1, "Spells"] == 3 and ranking.loc[1, "Bradford_factor"] == 27
    assert ranking.loc[2, "Spells"] == 1 and ranking.loc[2, "Bradford_factor"] == 3
    assert ranking.index[0] == 1
    assert 3 not in ranking.index  # leave is not unplanned absence


def test_project_portfolio_and_load(employees):
    projects = pd.DataFrame(
        {
            "Project_id": [1, 2],
            "Project_name": ["A", "B"],
            "Timespan": ["6 months", "1 month"],
            "Budget": [600_000.0, 100_000.0],
            "Status": ["In Progress", "Created"],
        }
    )
    assignments = pd.DataFrame({"Emp_id": [1, 2, 7], "Project_id": [1, 1, 1], "Job_id": 0, "Manager_id": 101})
    portfolio = an.project_portfolio(projects, assignments, employees).set_index("Project_id")
    assert portfolio.loc[1, "Team_size"] == 3
    assert portfolio.loc[1, "Team_salary"] == 240_000
    assert portfolio.loc[1, "Budget_per_member"] == 200_000
    assert portfolio.loc[2, "Team_size"] == 0 and pd.isna(portfolio.loc[2, "Budget_per_member"])
    assert portfolio.loc[1, "Months"] == 6

    load = an.project_load(assignments, employees).set_index("Dept_name")
    assert load.loc["IT", "On_projects"] == 2 and load.loc["IT", "Utilisation_pct"] == 33.3
    assert load.loc["Finance", "Utilisation_pct"] == 33.3


def test_key_insights_mentions_largest_department(employees, attendance):
    notes = an.key_insights(employees, attendance)
    assert notes[0].startswith("IT is the largest department")
    assert any("absence rate" in note for note in notes)


def test_empty_frames_are_handled(employees):
    empty = employees.iloc[0:0]
    assert an.workforce_kpis(empty)["headcount"] == 0
    assert an.key_insights(empty, pd.DataFrame()) == []
    assert an.hiring_trend(empty).empty
