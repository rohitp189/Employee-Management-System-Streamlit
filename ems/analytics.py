"""Workforce, salary, attendance and project analysis on pandas DataFrames.

Every function takes plain DataFrames (as returned by `repository.analysis_frames()` or read
from `data/*.csv`) and returns a DataFrame or a value, so the same analysis runs in the
Streamlit app, in the notebook and in tests.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

PRESENT_STATUSES = ("Present", "Business Trip")
LEAVE_STATUSES = ("Personal Leave", "Medical Leave")
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

AGE_BINS = [0, 25, 30, 35, 40, 50, 200]
AGE_LABELS = ["Under 25", "25-29", "30-34", "35-39", "40-49", "50+"]
TENURE_BINS = [-0.01, 1, 2, 3, 5, 100]
TENURE_LABELS = ["< 1 year", "1-2 years", "2-3 years", "3-5 years", "5+ years"]


def _years_between(start: pd.Series, end: pd.Timestamp) -> pd.Series:
    return (end - pd.to_datetime(start)).dt.days / 365.25


# Workforce -------------------------------------------------------------------


def enrich_employees(employees: pd.DataFrame, today: date | None = None) -> pd.DataFrame:
    """Add Age, Tenure_years, age/tenure bands and a full name."""
    now = pd.Timestamp(today or date.today())
    df = employees.copy()
    df["Age"] = np.floor(_years_between(df["DOB"], now)).astype(int)
    df["Tenure_years"] = _years_between(df["Join_date"], now).clip(lower=0).round(2)
    df["Age_band"] = pd.cut(df["Age"], AGE_BINS, labels=AGE_LABELS, right=False)
    df["Tenure_band"] = pd.cut(df["Tenure_years"], TENURE_BINS, labels=TENURE_LABELS)
    df["Name"] = df["First_name"] + " " + df["Last_name"]
    return df


def workforce_kpis(employees: pd.DataFrame) -> dict[str, float]:
    """Headline numbers for an enriched employee frame."""
    if employees.empty:
        return {"headcount": 0, "avg_age": 0, "avg_tenure": 0, "median_salary": 0, "payroll": 0, "female_share": 0}
    return {
        "headcount": len(employees),
        "avg_age": round(float(employees["Age"].mean()), 1),
        "avg_tenure": round(float(employees["Tenure_years"].mean()), 1),
        "median_salary": float(employees["Salary"].median()),
        "payroll": float(employees["Salary"].sum()),
        "female_share": round(float((employees["Gender"] == "Female").mean()) * 100, 1),
    }


def headcount_by(employees: pd.DataFrame, column: str) -> pd.DataFrame:
    """Employees per group, with each group's share of the total in percent."""
    counts = employees.groupby(column, observed=False).size().rename("Employees").reset_index()
    total = counts["Employees"].sum()
    counts["Share"] = (counts["Employees"] / total * 100).round(1) if total else 0.0
    return counts.sort_values("Employees", ascending=False, ignore_index=True)


def hiring_trend(employees: pd.DataFrame, freq: str = "QS") -> pd.DataFrame:
    """Hires per period and the running headcount at the end of each period."""
    if employees.empty:
        return pd.DataFrame(columns=["Period", "Hires", "Headcount"])
    hires = (
        employees.set_index(pd.to_datetime(employees["Join_date"]))
        .resample(freq)
        .size()
        .rename("Hires")
        .reset_index()
        .rename(columns={"Join_date": "Period"})
    )
    hires["Headcount"] = hires["Hires"].cumsum()
    return hires


# Salary ----------------------------------------------------------------------


def salary_summary(employees: pd.DataFrame, by: str) -> pd.DataFrame:
    """Count, mean, quartiles and spread of salary per group."""
    grouped = employees.groupby(by, observed=True)["Salary"]
    summary = grouped.agg(
        Employees="count",
        Mean="mean",
        Median="median",
        Min="min",
        Max="max",
        P25=lambda s: s.quantile(0.25),
        P75=lambda s: s.quantile(0.75),
    ).reset_index()
    summary["IQR"] = summary["P75"] - summary["P25"]
    return summary.sort_values("Median", ascending=False, ignore_index=True)


def gender_pay_gap(employees: pd.DataFrame, by: str = "Dept_name", min_group: int = 3) -> pd.DataFrame:
    """Median male and female salary per group and the gap as a percentage of the male median.

    Groups with fewer than `min_group` men or women are left out, because a median of one or
    two people says little.
    """
    subset = employees[employees["Gender"].isin(["Male", "Female"])]
    stats = subset.groupby([by, "Gender"], observed=True)["Salary"].agg(["median", "count"]).unstack("Gender")
    if stats.empty or "Male" not in stats["median"] or "Female" not in stats["median"]:
        return pd.DataFrame(columns=[by, "Male_median", "Female_median", "Gap_pct", "Men", "Women"])
    result = pd.DataFrame(
        {
            "Male_median": stats["median"]["Male"],
            "Female_median": stats["median"]["Female"],
            "Men": stats["count"]["Male"],
            "Women": stats["count"]["Female"],
        }
    ).dropna()
    result = result[(result["Men"] >= min_group) & (result["Women"] >= min_group)]
    result["Gap_pct"] = ((result["Male_median"] - result["Female_median"]) / result["Male_median"] * 100).round(1)
    result[["Men", "Women"]] = result[["Men", "Women"]].astype(int)
    return result.reset_index().sort_values("Gap_pct", ascending=False, ignore_index=True)


def salary_outliers(employees: pd.DataFrame, by: str = "Job_desig", k: float = 1.5) -> pd.DataFrame:
    """Employees paid outside Q1 - k*IQR .. Q3 + k*IQR of their own group (Tukey's fences)."""
    df = employees.copy()
    group = df.groupby(by, observed=True)["Salary"]
    q1, q3 = group.transform(lambda s: s.quantile(0.25)), group.transform(lambda s: s.quantile(0.75))
    iqr = q3 - q1
    df["Group_median"] = group.transform("median")
    df["Low_fence"], df["High_fence"] = q1 - k * iqr, q3 + k * iqr
    outliers = df[(df["Salary"] < df["Low_fence"]) | (df["Salary"] > df["High_fence"])].copy()
    outliers["Direction"] = np.where(outliers["Salary"] > outliers["High_fence"], "Above range", "Below range")
    outliers["Diff_from_median_pct"] = ((outliers["Salary"] / outliers["Group_median"] - 1) * 100).round(1)
    return outliers.sort_values("Diff_from_median_pct", key=abs, ascending=False, ignore_index=True)


def tenure_salary_correlation(employees: pd.DataFrame) -> float:
    """Pearson correlation between tenure and salary within each job, averaged across jobs.

    Comparing within a job removes the effect of senior roles simply paying more.
    """
    df = employees.copy()
    group = df.groupby("Job_desig")["Salary"]
    df["Salary_vs_job"] = df["Salary"] / group.transform("median")
    if len(df) < 3 or df["Tenure_years"].nunique() < 2:
        return float("nan")
    return round(float(df["Tenure_years"].corr(df["Salary_vs_job"])), 3)


# Attendance ------------------------------------------------------------------


def enrich_attendance(attendance: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """Add department, weekday, month and present/leave flags to attendance records."""
    df = attendance.merge(employees[["Emp_id", "Dept_name", "Name"]], on="Emp_id", how="left")
    df["Date"] = pd.to_datetime(df["Date"])
    df["Weekday"] = pd.Categorical(df["Date"].dt.day_name(), categories=WEEKDAYS, ordered=True)
    df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    df["Is_present"] = df["Status"].isin(PRESENT_STATUSES)
    df["Is_absent"] = df["Status"].eq("Absent")
    df["Is_leave"] = df["Status"].isin(LEAVE_STATUSES)
    return df


def attendance_kpis(attendance: pd.DataFrame) -> dict[str, float]:
    if attendance.empty:
        return {"records": 0, "attendance_rate": 0, "absence_rate": 0, "leave_rate": 0}
    return {
        "records": len(attendance),
        "attendance_rate": round(float(attendance["Is_present"].mean()) * 100, 1),
        "absence_rate": round(float(attendance["Is_absent"].mean()) * 100, 1),
        "leave_rate": round(float(attendance["Is_leave"].mean()) * 100, 1),
    }


def attendance_rate_by(attendance: pd.DataFrame, column: str, min_records: int = 20) -> pd.DataFrame:
    """Attendance, absence and leave rates (percent of recorded days) per group.

    Groups with fewer than `min_records` records (for example the odd weekend entry) are
    dropped, because a rate over a handful of days is mostly noise.
    """
    grouped = attendance.groupby(column, observed=True)
    result = grouped.agg(
        Records=("Status", "size"),
        Attendance_rate=("Is_present", "mean"),
        Absence_rate=("Is_absent", "mean"),
        Leave_rate=("Is_leave", "mean"),
    ).reset_index()
    for rate in ("Attendance_rate", "Absence_rate", "Leave_rate"):
        result[rate] = (result[rate] * 100).round(2)
    return result[result["Records"] >= min_records].reset_index(drop=True)


def status_mix(attendance: pd.DataFrame) -> pd.DataFrame:
    mix = attendance["Status"].value_counts().rename_axis("Status").reset_index(name="Days")
    mix["Share"] = (mix["Days"] / mix["Days"].sum() * 100).round(1)
    return mix


def bradford_factor(attendance: pd.DataFrame, top: int | None = 10) -> pd.DataFrame:
    """Rank employees by Bradford factor: spells² × days of unplanned absence.

    A spell is a run of consecutive recorded days marked Absent. The score weighs many short,
    unplanned absences more heavily than one long one, which is how HR teams commonly use it.
    """
    df = attendance.sort_values(["Emp_id", "Date"])
    previous_absent = df.groupby("Emp_id")["Is_absent"].shift(fill_value=False)
    df = df.assign(New_spell=df["Is_absent"] & ~previous_absent)
    scores = df.groupby("Emp_id").agg(
        Name=("Name", "first"),
        Department=("Dept_name", "first"),
        Spells=("New_spell", "sum"),
        Absent_days=("Is_absent", "sum"),
    )
    scores = scores[scores["Absent_days"] > 0]
    scores["Bradford_factor"] = scores["Spells"] ** 2 * scores["Absent_days"]
    scores = scores.sort_values(["Bradford_factor", "Absent_days"], ascending=False).reset_index()
    return scores.head(top) if top else scores


# Projects --------------------------------------------------------------------


def project_portfolio(projects: pd.DataFrame, assignments: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """Per project: team size, the team's combined annual salary and budget per team member."""
    team = assignments.merge(employees[["Emp_id", "Salary"]], on="Emp_id", how="left")
    team_stats = team.groupby("Project_id").agg(Team_size=("Emp_id", "nunique"), Team_salary=("Salary", "sum"))
    df = projects.merge(team_stats, on="Project_id", how="left")
    df[["Team_size", "Team_salary"]] = df[["Team_size", "Team_salary"]].fillna(0)
    df["Team_size"] = df["Team_size"].astype(int)
    df["Budget_per_member"] = np.where(df["Team_size"] > 0, df["Budget"] / df["Team_size"].replace(0, 1), np.nan)
    df["Months"] = pd.to_numeric(df["Timespan"].str.extract(r"(\d+)")[0], errors="coerce")
    return df.sort_values("Budget", ascending=False, ignore_index=True)


def budget_by_status(portfolio: pd.DataFrame) -> pd.DataFrame:
    result = portfolio.groupby("Status").agg(Projects=("Project_id", "count"), Budget=("Budget", "sum")).reset_index()
    result["Budget_share"] = (result["Budget"] / result["Budget"].sum() * 100).round(1)
    return result.sort_values("Budget", ascending=False, ignore_index=True)


def project_load(assignments: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """How many projects each employee works on, counted per department."""
    per_emp = assignments.groupby("Emp_id")["Project_id"].nunique().rename("Projects")
    df = employees[["Emp_id", "Dept_name"]].merge(per_emp, on="Emp_id", how="left").fillna({"Projects": 0})
    df["Projects"] = df["Projects"].astype(int)
    return (
        df.groupby("Dept_name")
        .agg(
            Employees=("Emp_id", "count"),
            On_projects=("Projects", lambda s: int((s > 0).sum())),
            Avg_projects=("Projects", "mean"),
        )
        .assign(
            Utilisation_pct=lambda d: (d["On_projects"] / d["Employees"] * 100).round(1),
            Avg_projects=lambda d: d["Avg_projects"].round(2),
        )
        .reset_index()
        .sort_values("Utilisation_pct", ascending=False, ignore_index=True)
    )


# Insights --------------------------------------------------------------------


def key_insights(employees: pd.DataFrame, attendance: pd.DataFrame) -> list[str]:
    """Plain-language findings for an enriched employee frame and enriched attendance frame."""
    notes: list[str] = []
    if employees.empty:
        return notes

    dept = headcount_by(employees, "Dept_name")
    top = dept.iloc[0]
    notes.append(f"{top['Dept_name']} is the largest department with {top['Employees']} people ({top['Share']}%).")

    pay = salary_summary(employees, "Dept_name")
    notes.append(
        f"{pay.iloc[0]['Dept_name']} has the highest median salary (₹{pay.iloc[0]['Median']:,.0f}), "
        f"{pay.iloc[-1]['Dept_name']} the lowest (₹{pay.iloc[-1]['Median']:,.0f})."
    )

    recent = (employees["Tenure_years"] < 1).mean() * 100
    notes.append(f"{recent:.0f}% of employees joined in the last 12 months.")

    gap = gender_pay_gap(employees, "Job_desig")
    if not gap.empty:
        weighted = np.average(gap["Gap_pct"], weights=gap["Men"] + gap["Women"])
        direction = "less" if weighted > 0 else "more"
        notes.append(
            f"Within the same job, women are paid {abs(weighted):.1f}% {direction} than men at the median "
            f"(across {len(gap)} jobs with enough people to compare)."
        )

    corr = tenure_salary_correlation(employees)
    if not np.isnan(corr):
        strength = "strong" if abs(corr) >= 0.5 else "moderate" if abs(corr) >= 0.3 else "weak"
        notes.append(f"Tenure and pay within the same job have a {strength} correlation (r = {corr:.2f}).")

    if not attendance.empty:
        working_days = attendance[attendance["Date"].dt.weekday < 5]
        weekday = attendance_rate_by(working_days, "Weekday", min_records=10)
        if not weekday.empty:
            worst = weekday.sort_values("Absence_rate", ascending=False).iloc[0]
            notes.append(
                f"{worst['Weekday']} has the highest absence rate ({worst['Absence_rate']:.1f}% of recorded days)."
            )
    return notes
