from datetime import date

import pandas as pd

from scripts.generate_sample_data import GENERATED_EMP_START, JOBS, build_dataset

END = date(2025, 6, 30)
NO_EXISTING = pd.DataFrame(columns=["Emp_id", "Join_date", "email"])


def test_dataset_is_repeatable_for_a_seed():
    first = build_dataset(40, seed=1, end=END, existing_employees=NO_EXISTING)
    second = build_dataset(40, seed=1, end=END, existing_employees=NO_EXISTING)
    for name in first:
        pd.testing.assert_frame_equal(first[name], second[name])


def test_generated_rows_are_consistent():
    data = build_dataset(60, seed=3, end=END, existing_employees=NO_EXISTING)
    emp, att = data["employees"], data["attendance"]

    assert len(emp) == 60 and emp["Emp_id"].min() == GENERATED_EMP_START
    assert emp["email"].is_unique
    assert set(emp["Job_id"]) <= set(JOBS)
    assert all(JOBS[j][1] == d for j, d in zip(emp["Job_id"], emp["Dept_id"], strict=True))
    assert (emp["Join_date"] <= END).all() and (emp["DOB"] < emp["Join_date"]).all()
    assert (emp["Salary"] > 0).all()

    assert not att.duplicated(["Emp_id", "Date"]).any()
    assert all(d.weekday() < 5 for d in att["Date"])
    joined = att.merge(emp[["Emp_id", "Join_date"]], on="Emp_id")
    assert (joined["Date"] >= joined["Join_date"]).all()

    assignments = data["assignments"]
    assert not assignments.duplicated(["Emp_id", "Project_id"]).any()
    assert set(assignments["Project_id"]) <= set(data["projects"]["Project_id"])
