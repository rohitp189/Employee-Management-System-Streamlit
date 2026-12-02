"""Interactive analytics pages: workforce, salary, attendance and projects."""

from __future__ import annotations

from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from ems import analytics as an
from ems import repository as repo
from ems.auth import Role
from ems.session import require_role
from ems.ui import MONEY

PRIMARY = "#5C42FF"
ACCENT = "#FF8A3D"
PALETTE = ["#5C42FF", "#FF8A3D", "#2BB673", "#E5484D", "#0EA5E9", "#A855F7", "#F5B700", "#64748B"]
CACHE_SECONDS = 300
STATUS_SCALE = alt.Scale(
    domain=["Present", "Business Trip", "Absent", "Personal Leave", "Medical Leave"],
    range=[PRIMARY, "#0EA5E9", "#E5484D", ACCENT, "#F5B700"],
)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner="Loading data…")
def _load() -> dict[str, pd.DataFrame]:
    frames = repo.analysis_frames()
    employees = an.enrich_employees(frames["employees"])
    return {
        "employees": employees,
        "attendance": an.enrich_attendance(frames["attendance"], employees),
        "projects": frames["projects"],
        "assignments": frames["assignments"],
    }


def _header(title: str, caption: str) -> None:
    left, right = st.columns([5, 1], vertical_alignment="bottom")
    left.title(title)
    left.caption(caption)
    if right.button("Refresh", icon=":material/refresh:", help=f"Data is cached for {CACHE_SECONDS // 60} minutes"):
        _load.clear()
        st.rerun()


def _department_filter(employees: pd.DataFrame, key: str) -> pd.DataFrame:
    departments = sorted(employees["Dept_name"].dropna().unique())
    chosen = st.multiselect("Departments", departments, placeholder="All departments", key=key)
    return employees[employees["Dept_name"].isin(chosen)] if chosen else employees


def _complete_periods(rates: pd.DataFrame) -> pd.DataFrame:
    """Drop periods with under half the typical number of records, such as a week cut by the date range."""
    if rates.empty:
        return rates
    return rates[rates["Records"] >= rates["Records"].median() * 0.5].reset_index(drop=True)


def _money(value: float) -> str:
    if value >= 1e7:
        return f"₹{value / 1e7:.2f} Cr"
    if value >= 1e5:
        return f"₹{value / 1e5:.2f} L"
    return f"₹{value:,.0f}"


def _bar(
    df: pd.DataFrame,
    x: str,
    y: str,
    *,
    horizontal: bool = False,
    color: str = PRIMARY,
    x_title: str = "",
    y_title: str = "",
    tooltip: list | None = None,
) -> alt.Chart:
    if horizontal:
        enc = {"y": alt.Y(f"{x}:N", sort="-x", title=x_title), "x": alt.X(f"{y}:Q", title=y_title)}
    else:
        enc = {"x": alt.X(f"{x}:N", sort="-y", title=x_title), "y": alt.Y(f"{y}:Q", title=y_title)}
    return alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=4).encode(**enc, tooltip=tooltip or [x, y])


def _empty_guard(df: pd.DataFrame, message: str = "No data for this selection.") -> bool:
    if df.empty:
        st.info(message)
        return True
    return False


# Overview --------------------------------------------------------------------


def overview() -> None:
    require_role(Role.HR)
    _header("Analytics overview", "Key numbers and automatically generated findings across the organisation.")
    data = _load()
    employees, attendance = data["employees"], data["attendance"]
    if _empty_guard(employees, "Add employees, or run scripts/generate_sample_data.py, to see analytics."):
        return

    kpi = an.workforce_kpis(employees)
    att = an.attendance_kpis(attendance)
    cols = st.columns(5)
    cols[0].metric("Headcount", kpi["headcount"])
    cols[1].metric("Median salary", _money(kpi["median_salary"]))
    cols[2].metric("Average tenure", f"{kpi['avg_tenure']} yrs")
    cols[3].metric("Women", f"{kpi['female_share']}%")
    cols[4].metric("Attendance rate", f"{att['attendance_rate']}%")

    st.subheader("Key findings")
    with st.container(border=True):
        for note in an.key_insights(employees, attendance):
            st.markdown(f"- {note}")

    left, right = st.columns(2)
    with left:
        st.subheader("Headcount growth")
        trend = an.hiring_trend(employees)
        line = (
            alt.Chart(trend)
            .mark_area(color=PRIMARY, opacity=0.25, line={"color": PRIMARY})
            .encode(
                x=alt.X("Period:T", title=""),
                y=alt.Y("Headcount:Q", title="Employees"),
                tooltip=[alt.Tooltip("Period:T", format="%b %Y"), "Hires", "Headcount"],
            )
        )
        st.altair_chart(line)
    with right:
        st.subheader("Monthly attendance rate")
        monthly = _complete_periods(an.attendance_rate_by(attendance, "Month", min_records=1))
        if not _empty_guard(monthly):
            chart = (
                alt.Chart(monthly)
                .mark_line(color=PRIMARY, point=True)
                .encode(
                    x=alt.X("Month:T", title=""),
                    y=alt.Y("Attendance_rate:Q", title="Attendance %", scale=alt.Scale(zero=False)),
                    tooltip=[alt.Tooltip("Month:T", format="%b %Y"), "Attendance_rate", "Absence_rate", "Leave_rate"],
                )
            )
            st.altair_chart(chart)


# Workforce -------------------------------------------------------------------


def workforce() -> None:
    require_role(Role.HR)
    _header("Workforce analytics", "Who works here: size, structure, demographics and hiring over time.")
    employees = _department_filter(_load()["employees"], "wf_depts")
    if _empty_guard(employees):
        return

    kpi = an.workforce_kpis(employees)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Employees", kpi["headcount"])
    c2.metric("Average age", f"{kpi['avg_age']} yrs")
    c3.metric("Average tenure", f"{kpi['avg_tenure']} yrs")
    c4.metric("Joined in last year", int((employees["Tenure_years"] < 1).sum()))

    left, right = st.columns(2)
    with left:
        st.subheader("Headcount by department")
        st.altair_chart(
            _bar(
                an.headcount_by(employees, "Dept_name"),
                "Dept_name",
                "Employees",
                horizontal=True,
                tooltip=["Dept_name", "Employees", "Share"],
            ),
            width="stretch",
        )
    with right:
        st.subheader("Gender split")
        gender = an.headcount_by(employees, "Gender")
        donut = (
            alt.Chart(gender)
            .mark_arc(innerRadius=70)
            .encode(
                theta="Employees:Q",
                color=alt.Color("Gender:N", scale=alt.Scale(range=PALETTE), legend=alt.Legend(orient="bottom")),
                tooltip=["Gender", "Employees", "Share"],
            )
        )
        st.altair_chart(donut)

    left, right = st.columns(2)
    with left:
        st.subheader("Age profile")
        ages = an.headcount_by(employees, "Age_band")
        st.altair_chart(
            alt.Chart(ages)
            .mark_bar(color=PRIMARY, cornerRadiusEnd=4)
            .encode(
                x=alt.X("Age_band:N", sort=an.AGE_LABELS, title=""),
                y=alt.Y("Employees:Q", title="Employees"),
                tooltip=["Age_band", "Employees", "Share"],
            ),
            width="stretch",
        )
    with right:
        st.subheader("Tenure profile")
        tenure = an.headcount_by(employees, "Tenure_band")
        st.altair_chart(
            alt.Chart(tenure)
            .mark_bar(color=ACCENT, cornerRadiusEnd=4)
            .encode(
                x=alt.X("Tenure_band:N", sort=an.TENURE_LABELS, title=""),
                y=alt.Y("Employees:Q", title="Employees"),
                tooltip=["Tenure_band", "Employees", "Share"],
            ),
            width="stretch",
        )

    st.subheader("Hiring per quarter")
    trend = an.hiring_trend(employees)
    bars = (
        alt.Chart(trend)
        .mark_bar(color=PRIMARY, opacity=0.8)
        .encode(
            x=alt.X("Period:T", title="", axis=alt.Axis(format="%Y", tickCount="year")),
            y=alt.Y("Hires:Q", title="Hires"),
            tooltip=[alt.Tooltip("Period:T", format="%b %Y"), "Hires", "Headcount"],
        )
    )
    st.altair_chart(bars)

    with st.expander("Department × gender table"):
        table = pd.crosstab(employees["Dept_name"], employees["Gender"], margins=True, margins_name="Total")
        st.dataframe(table)


# Salary ----------------------------------------------------------------------


def salary() -> None:
    require_role(Role.HR)
    _header("Salary analytics", "Pay distribution, pay equity and salaries that fall outside the normal range.")
    employees = _department_filter(_load()["employees"], "sal_depts")
    if _empty_guard(employees):
        return

    kpi = an.workforce_kpis(employees)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total payroll", _money(kpi["payroll"]))
    c2.metric("Median salary", _money(kpi["median_salary"]))
    c3.metric("Mean salary", _money(float(employees["Salary"].mean())))
    corr = an.tenure_salary_correlation(employees)
    c4.metric(
        "Tenure ↔ pay (r)",
        "n/a" if pd.isna(corr) else f"{corr:.2f}",
        help="Pearson correlation between tenure and salary relative to the job's median",
    )

    st.subheader("Salary distribution by department")
    order = an.salary_summary(employees, "Dept_name")["Dept_name"].tolist()
    box = (
        alt.Chart(employees)
        .mark_boxplot(color=PRIMARY, extent=1.5, size=22)
        .encode(
            x=alt.X("Dept_name:N", sort=order, title=""),
            y=alt.Y("Salary:Q", title="Salary (₹)", scale=alt.Scale(type="log")),
        )
    )
    st.altair_chart(box)
    st.caption("Log scale. Boxes show the middle 50% of salaries; dots are outliers beyond 1.5 × IQR.")

    group_by = (
        st.segmented_control(
            "Summarise by",
            ["Dept_name", "Job_desig", "Gender", "Tenure_band"],
            default="Dept_name",
            format_func={
                "Dept_name": "Department",
                "Job_desig": "Job",
                "Gender": "Gender",
                "Tenure_band": "Tenure",
            }.get,
        )
        or "Dept_name"
    )
    summary = an.salary_summary(employees, group_by)
    st.dataframe(
        summary,
        hide_index=True,
        column_config={c: MONEY for c in ("Mean", "Median", "Min", "Max", "P25", "P75", "IQR")},
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Gender pay gap by job")
        gap = an.gender_pay_gap(employees, "Job_desig")
        if not _empty_guard(gap, "Not enough men and women in the same jobs to compare."):
            chart = (
                alt.Chart(gap)
                .mark_bar(cornerRadiusEnd=4)
                .encode(
                    y=alt.Y("Job_desig:N", sort="-x", title=""),
                    x=alt.X("Gap_pct:Q", title="Gap (% of male median)"),
                    color=alt.condition(alt.datum.Gap_pct > 0, alt.value(ACCENT), alt.value(PRIMARY)),
                    tooltip=["Job_desig", "Male_median", "Female_median", "Gap_pct", "Men", "Women"],
                )
            )
            st.altair_chart(chart)
            st.caption("Positive: women's median is lower. Jobs with fewer than 3 men or 3 women are left out.")
    with right:
        st.subheader("Tenure vs salary")
        scatter = (
            alt.Chart(employees)
            .mark_circle(size=45, opacity=0.6)
            .encode(
                x=alt.X("Tenure_years:Q", title="Tenure (years)"),
                y=alt.Y("Salary:Q", title="Salary (₹)", scale=alt.Scale(type="log")),
                color=alt.Color("Dept_name:N", title="Department", scale=alt.Scale(range=PALETTE)),
                tooltip=["Name", "Job_desig", "Dept_name", "Tenure_years", "Salary"],
            )
        )
        st.altair_chart(scatter)

    st.subheader("Salary outliers")
    st.caption("Employees paid outside Tukey's fences (Q1 − 1.5 IQR, Q3 + 1.5 IQR) for their job. Worth a review.")
    outliers = an.salary_outliers(employees)
    if not _empty_guard(outliers, "No salary outliers found."):
        st.dataframe(
            outliers[
                [
                    "Emp_id",
                    "Name",
                    "Job_desig",
                    "Dept_name",
                    "Salary",
                    "Group_median",
                    "Diff_from_median_pct",
                    "Direction",
                ]
            ],
            hide_index=True,
            column_config={
                "Salary": MONEY,
                "Group_median": st.column_config.NumberColumn("Job median", format="₹ %.0f"),
                "Diff_from_median_pct": st.column_config.NumberColumn("vs median", format="%+.1f%%"),
            },
        )


# Attendance ------------------------------------------------------------------


def attendance() -> None:
    require_role(Role.HR)
    _header("Attendance analytics", "Attendance trends, absence patterns and who may need support.")
    data = _load()
    attendance = data["attendance"]
    if _empty_guard(attendance):
        return

    c1, c2 = st.columns([2, 1])
    with c1:
        employees = _department_filter(data["employees"], "att_depts")
    last_day = attendance["Date"].max().date()
    with c2:
        period = st.date_input(
            "Period",
            value=(last_day - timedelta(days=180), last_day),
            min_value=attendance["Date"].min().date(),
            max_value=max(last_day, date.today()),
        )
    start, end = (period[0], period[-1]) if period else (None, None)
    df = attendance[attendance["Emp_id"].isin(employees["Emp_id"])]
    if start and end:
        df = df[(df["Date"] >= pd.Timestamp(start)) & (df["Date"] <= pd.Timestamp(end))]
    if _empty_guard(df):
        return

    kpi = an.attendance_kpis(df)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Days recorded", f"{kpi['records']:,}")
    k2.metric("Attendance rate", f"{kpi['attendance_rate']}%")
    k3.metric("Unplanned absence", f"{kpi['absence_rate']}%")
    k4.metric("Leave", f"{kpi['leave_rate']}%")

    st.subheader("Weekly trend")
    weekly = df.assign(Week=df["Date"].dt.to_period("W").dt.start_time)
    weekly = _complete_periods(an.attendance_rate_by(weekly, "Week", min_records=1))
    long = weekly.melt(id_vars="Week", value_vars=["Absence_rate", "Leave_rate"], var_name="Type", value_name="Rate")
    long["Type"] = long["Type"].map({"Absence_rate": "Unplanned absence", "Leave_rate": "Leave"})
    st.altair_chart(
        alt.Chart(long)
        .mark_line(point=True)
        .encode(
            x=alt.X("Week:T", title=""),
            y=alt.Y("Rate:Q", title="% of days"),
            color=alt.Color("Type:N", scale=alt.Scale(range=[ACCENT, PRIMARY]), legend=alt.Legend(orient="bottom")),
            tooltip=[alt.Tooltip("Week:T", format="%d %b %Y"), "Type", "Rate"],
        ),
        width="stretch",
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Absence by weekday")
        weekday = an.attendance_rate_by(df, "Weekday")
        st.altair_chart(
            alt.Chart(weekday)
            .mark_bar(color=ACCENT, cornerRadiusEnd=4)
            .encode(
                x=alt.X("Weekday:N", sort=an.WEEKDAYS, title=""),
                y=alt.Y("Absence_rate:Q", title="Absence %"),
                tooltip=["Weekday", "Absence_rate", "Leave_rate", "Records"],
            ),
            width="stretch",
        )
    with right:
        st.subheader("How days are spent")
        mix = an.status_mix(df)
        st.altair_chart(
            alt.Chart(mix)
            .mark_arc(innerRadius=70)
            .encode(
                theta="Days:Q",
                color=alt.Color("Status:N", scale=STATUS_SCALE, legend=alt.Legend(orient="bottom")),
                tooltip=["Status", "Days", "Share"],
            ),
            width="stretch",
        )

    st.subheader("Absence heatmap: department × month")
    heat = (
        df.groupby(["Dept_name", "Month"], observed=True)
        .agg(Is_absent=("Is_absent", "mean"), Records=("Status", "size"))
        .reset_index()
    )
    full_months = _complete_periods(an.attendance_rate_by(df, "Month", min_records=1))["Month"]
    heat = heat[(heat["Records"] >= 20) & heat["Month"].isin(full_months)]
    heat = heat.assign(Is_absent=lambda d: (d["Is_absent"] * 100).round(2))
    heat["Month_label"] = heat["Month"].dt.strftime("%b %Y")
    month_order = heat.sort_values("Month")["Month_label"].unique().tolist()
    st.altair_chart(
        alt.Chart(heat)
        .mark_rect(cornerRadius=3)
        .encode(
            x=alt.X("Month_label:O", sort=month_order, title=""),
            y=alt.Y("Dept_name:N", title=""),
            color=alt.Color("Is_absent:Q", title="Absence %", scale=alt.Scale(scheme="purples")),
            tooltip=[
                "Dept_name",
                alt.Tooltip("Month_label:O", title="Month"),
                alt.Tooltip("Is_absent:Q", title="Absence %"),
                "Records",
            ],
        ),
        width="stretch",
    )

    st.caption("Partial months, and department-months with fewer than 20 recorded days, are left out.")

    st.subheader("Bradford factor ranking")
    st.caption(
        "Bradford factor = spells² × absent days. It highlights frequent short absences, which disrupt work "
        "more than a single long one. Use it to start a supportive conversation, not as a verdict."
    )
    st.dataframe(an.bradford_factor(df, top=15), hide_index=True)


# Projects --------------------------------------------------------------------


def projects() -> None:
    require_role(Role.HR, Role.MANAGER)
    _header("Project analytics", "Budgets, team sizes and how much of each department is staffed on projects.")
    data = _load()
    portfolio = an.project_portfolio(data["projects"], data["assignments"], data["employees"])
    if _empty_guard(portfolio):
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Projects", len(portfolio))
    c2.metric("Total budget", _money(float(portfolio["Budget"].sum())))
    c3.metric("Active", int(portfolio["Status"].isin(["Created", "In Progress", "Delayed", "On Hold"]).sum()))
    c4.metric("Average team size", f"{portfolio['Team_size'].mean():.1f}")

    left, right = st.columns(2)
    with left:
        st.subheader("Budget by status")
        st.altair_chart(
            _bar(
                an.budget_by_status(portfolio),
                "Status",
                "Budget",
                y_title="Budget (₹)",
                tooltip=["Status", "Projects", "Budget", "Budget_share"],
            ),
            width="stretch",
        )
    with right:
        st.subheader("Budget vs team size")
        st.altair_chart(
            alt.Chart(portfolio)
            .mark_circle(opacity=0.75)
            .encode(
                x=alt.X("Team_size:Q", title="Team size"),
                y=alt.Y("Budget:Q", title="Budget (₹)"),
                size=alt.Size("Months:Q", title="Months"),
                color=alt.Color("Status:N", scale=alt.Scale(range=PALETTE)),
                tooltip=["Project_name", "Status", "Budget", "Team_size", "Timespan"],
            ),
            width="stretch",
        )

    st.subheader("Project staffing by department")
    load = an.project_load(data["assignments"], data["employees"])
    st.altair_chart(
        _bar(
            load,
            "Dept_name",
            "Utilisation_pct",
            horizontal=True,
            y_title="% of department on a project",
            tooltip=["Dept_name", "Employees", "On_projects", "Avg_projects", "Utilisation_pct"],
        ),
        width="stretch",
    )

    st.subheader("Portfolio")
    st.dataframe(
        portfolio[
            [
                "Project_id",
                "Project_name",
                "Status",
                "Timespan",
                "Budget",
                "Team_size",
                "Team_salary",
                "Budget_per_member",
            ]
        ],
        hide_index=True,
        column_config={"Budget": MONEY, "Team_salary": MONEY, "Budget_per_member": MONEY},
    )
