# Employee Management System & Workforce Analytics

[![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![pandas](https://img.shields.io/badge/pandas-analysis-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Jupyter](https://img.shields.io/badge/Jupyter-notebook-F37626?logo=jupyter&logoColor=white)](notebooks/workforce_analysis.ipynb)
[![Tests](https://github.com/rohitp189/Employee-Management-System/actions/workflows/tests.yml/badge.svg)](https://github.com/rohitp189/Employee-Management-System/actions/workflows/tests.yml)

> **A Streamlit data analysis project.** An interactive Streamlit web app on top of a MySQL database that both runs day-to-day HR operations and analyses the workforce: headcount and hiring trends, salary distribution and pay equity, attendance patterns and project budgets. A Jupyter notebook walks through the same analysis step by step.

![Analytics overview](assets/screenshots/overview.png)

## What it analyses

| Area | Questions answered | Methods |
|------|--------------------|---------|
| **Workforce** | How big is each department? How fast are we hiring? What do age and tenure look like? | Group-bys, quarterly resampling, binning |
| **Salary** | How is pay spread across departments and jobs? Is there a gender pay gap in the same job? Does tenure pay? Who is paid outside the normal range? | Quartiles and IQR, within-job medians, Pearson correlation, Tukey's fences for outliers |
| **Attendance** | What is the attendance rate? Which weekdays, months and departments see most absence? Who has frequent short absences? | Rates by group, weekly trends, heatmap, chi-square test, Bradford factor |
| **Projects** | Where is the budget? Does budget follow team size? How much of each department is staffed on projects? | Portfolio aggregation, utilisation, correlation |

The app also writes plain-language **key findings** automatically, for example *"Monday has the highest absence rate (3.7% of recorded days)"*.

| Salary analytics | Attendance analytics |
|---|---|
| ![Salary analytics](assets/screenshots/salary.png) | ![Attendance analytics](assets/screenshots/attendance.png) |

## Quick start

```bash
# 0. Create and activate a virtual environment (Windows: .venv\Scripts\activate)
python -m venv .venv
source .venv/bin/activate

# 1. Install the dependencies
pip install -r requirements.txt

# 2. Add your MySQL login (Windows: copy instead of cp), then edit the file
cp .streamlit/secrets.toml.example .streamlit/secrets.toml

# 3. Create the database, load the data and generate the analysis dataset
#    (pure Python, no mysql command-line client needed)
python -m scripts.setup_database --sample-data

# 4. Start the Streamlit app
streamlit run app.py
```

Streamlit opens the app at <http://localhost:8501>. Sign in as `hr1` (password `123456`) and open the **Analytics** section in the sidebar. For the full step-by-step guide, including Windows, MySQL Workbench and troubleshooting, see [Getting started](#getting-started).

## Data analysis notebook

[`notebooks/workforce_analysis.ipynb`](notebooks/workforce_analysis.ipynb) is a full exploratory analysis with charts, statistical tests and written takeaways. It reads the CSV export in [`data/`](data/), so you can open it **without MySQL**:

```bash
pip install -r requirements-dev.txt
jupyter notebook notebooks/workforce_analysis.ipynb
```

Sections: data loading and quality checks → workforce structure → salary and pay equity → attendance patterns (with a chi-square test for the weekday effect) → project portfolio → summary and next steps.

## Dataset

`scripts/generate_sample_data.py` builds a realistic, repeatable (seeded) dataset on top of `database/seed.sql` and exports every table to `data/*.csv`:

| File | Rows | Contents |
|------|------|----------|
| `employees.csv` | ~310 | Employee, gender, date of birth, joining date, job, department, monthly salary |
| `attendance.csv` | ~67,000 | One record per employee per working day for the last 12 months |
| `projects.csv` | ~30 | Project, timespan, budget, status |
| `assignments.csv` | ~190 | Which employee works on which project, and the assigning manager |

The data is synthetic but has real-world patterns built in, such as department size differences, salary bands per job, faster recent hiring, more absence on Mondays and Fridays and more leave in December, so the analysis has something to find. Options: `--employees 500`, `--seed 7`, `--end-date 2026-03-31`.

## App features

**Analytics** (HR; managers see project analytics)
- Overview with KPIs, automatic key findings, headcount growth and monthly attendance
- Workforce: department, gender, age and tenure breakdowns and hiring per quarter, filterable by department
- Salary: box plots, summary statistics by department, job, gender or tenure, gender pay gap, tenure vs pay, outlier list
- Attendance: date range and department filters, weekly trend, weekday pattern, department × month heatmap, Bradford factor ranking
- Projects: budget by status, budget vs team size, department utilisation, portfolio table

**HR operations**
- Dashboard with headcount, active projects, today's attendance and charts
- Search, add, edit and remove employees, with validation and CSV export
- Manage departments and jobs, attendance reports, and login accounts

**Managers**
- Create projects, update their status, assign and remove team members

**Employees**
- Personal profile, their own projects, mark attendance and review their history

**Everyone**
- One sign-in page (the role comes from the account) and password change

## Security

- Every query is parameterised, so user input can never change a SQL statement.
- Passwords are stored as bcrypt hashes. Plain-text passwords from older databases still work and are re-hashed automatically on the next sign-in.
- Database credentials live in `.streamlit/secrets.toml` or environment variables, never in the code.
- Employees can only see their own projects and attendance.

## Getting started

A complete, step-by-step setup. Commands are shown for **Windows (Command Prompt)**; macOS/Linux equivalents are noted where they differ.

### Prerequisites

| Tool | Version | Check with |
|------|---------|------------|
| Python | 3.10 or newer | `python --version` |
| MySQL Server | 8.0 or newer (or MariaDB 10.4+) | MySQL Workbench, or `mysql --version` |
| Git (optional) | any | `git --version` |

Make sure the MySQL server is running and you know the password of a MySQL user, usually `root`, that you chose when installing MySQL.

### Step 1: Get the code

```bat
git clone https://github.com/rohitp189/Employee-Management-System.git
cd Employee-Management-System
```

Or download the ZIP from GitHub, extract it and open Command Prompt in the folder that contains `app.py`. Every command below is run from that folder. The order is: virtual environment → packages → MySQL login → database → app.

### Step 2: Create and activate a virtual environment

```bat
python -m venv .venv
.venv\Scripts\activate
```

| Shell | Activate command |
|-------|------------------|
| Command Prompt | `.venv\Scripts\activate` |
| PowerShell | `.venv\Scripts\Activate.ps1` (if blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once) |
| macOS / Linux | `source .venv/bin/activate` |

Your prompt now starts with `(.venv)`. Activate it again whenever you open a new terminal. Leave it with `deactivate`.

### Step 3: Install the Python packages

```bat
pip install -r requirements.txt
```

For the notebook and tests, also run `pip install -r requirements-dev.txt`.

### Step 4: Tell the app how to connect to MySQL

Create `.streamlit\secrets.toml` from the example and open it:

```bat
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
notepad .streamlit\secrets.toml
```

On macOS/Linux, use `cp .streamlit/secrets.toml.example .streamlit/secrets.toml` instead of `copy`.

Edit it so it matches your MySQL login, then save:

```toml
[mysql]
host = "localhost"
port = 3306
user = "root"
password = "your-mysql-password"
database = "EmployeeDBMS"
```

This file is git-ignored, so your password never gets committed. Instead of the file, you can also set the environment variables `EMS_DB_HOST`, `EMS_DB_PORT`, `EMS_DB_USER`, `EMS_DB_PASSWORD` and `EMS_DB_DATABASE`, which take priority.

### Step 5: Create the database

**Option A: one Python command (recommended, no `mysql` command needed)**

```bat
python -m scripts.setup_database --sample-data
```

This uses the login from step 4 (it asks for the password if the file has none), then:

1. runs `database\schema.sql`, which creates the `EmployeeDBMS` database and its tables,
2. runs `database\seed.sql`, which loads the sample data and demo logins,
3. generates the analysis dataset (about 300 employees and a year of attendance) and exports `data\*.csv`.

Expected output:

```
Connecting to MySQL at localhost:3306 as 'root'...
Created 'EmployeeDBMS' and loaded the sample data and demo accounts.
Added 300 employees, 20 projects and 67,0xx attendance records. CSV export written to ...\data
Done. Start the app with: streamlit run app.py
```

If the database already has tables, it asks before replacing them. Leave out `--sample-data` to load only the small original sample. If you have a database from the old `Database.sql`, run `python -m scripts.setup_database --migrate` instead to upgrade it and keep your data.

**What the SQL files do**, if you prefer to run them yourself:

| File | What it does | When to run it |
|------|--------------|----------------|
| `schema.sql` | Creates the `EmployeeDBMS` database and all tables. **Deletes existing tables.** | Fresh setup |
| `seed.sql` | Adds the sample departments, jobs, employees, projects and demo logins | After `schema.sql` |
| `migrations/001_upgrade_existing_database.sql` | Upgrades a database created from the old `Database.sql`, keeping your data | Only if you used an earlier version of this project |

**Option B: MySQL Workbench**

1. Open MySQL Workbench and connect to your local server (usually *Local instance MySQL80*).
2. Choose **File → Open SQL Script…**, select `database\schema.sql`, and click the ⚡ *Execute* button.
3. Open `database\seed.sql` the same way and execute it.
4. Click the refresh icon in the *Schemas* panel. You should see `employeedbms` with 8 tables.
5. Run `python -m scripts.generate_sample_data` for the analysis dataset (step 6).

**Option C: the `mysql` command-line client**

```bat
mysql -u root -p < database\schema.sql
mysql -u root -p EmployeeDBMS < database\seed.sql
```

If Windows says `'mysql' is not recognized`, the client is not on your PATH. Use option A, or give the full path to `mysql.exe` (adjust the version folder to yours):

```bat
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\schema.sql
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p EmployeeDBMS < database\seed.sql
```

The `<` redirection works in Command Prompt but **not in PowerShell**.

**Check it worked** (in Workbench):

```sql
USE EmployeeDBMS;
SELECT COUNT(*) FROM employee;   -- 11 with the original sample, about 311 with the analysis dataset
```

### Step 6: Generate the analysis dataset (skip if you used option A with `--sample-data`)

```bat
python -m scripts.generate_sample_data
```

Expected output:

```
Added 300 employees, 20 projects and 67,0xx attendance records. CSV export written to ...\data
```

This adds about 300 employees, 20 projects and a year of daily attendance, and refreshes `data\*.csv`. Re-running it replaces the generated rows and never touches the original records or the demo logins. Options: `--employees 500`, `--seed 7`, `--end-date 2026-03-31`.

### Step 7: Run the Streamlit app

```bat
streamlit run app.py
```

Your browser opens <http://localhost:8501>. Click **Sign in** and use one of the demo accounts:

| Role | Username | Password | What to look at |
|------|----------|----------|-----------------|
| HR | `hr1` | `123456` | **Analytics** section, Dashboard, Employees |
| Manager | `mr1` | `123456` | Projects, Project teams, Project analytics |
| Employee | `emp1` | `123456` | My profile, My projects, My attendance |

Stop the app with `Ctrl+C`. To use another port, run `streamlit run app.py --server.port 8502`. Change or remove the demo accounts before using real data.

### Step 8 (optional): Open the analysis notebook

```bat
pip install -r requirements-dev.txt
jupyter notebook notebooks\workforce_analysis.ipynb
```

The notebook reads `data\*.csv`, so it works even without MySQL.

### Running it again later

```bat
cd path\to\Employee-Management-System
.venv\Scripts\activate
streamlit run app.py
```

Steps 2 to 6 only need to be done once.

### Troubleshooting

| Error | Cause and fix |
|-------|---------------|
| `'mysql' is not recognized as an internal or external command` | The MySQL client is not on your PATH. Use `python -m scripts.setup_database` (step 5, option A) instead, or use Workbench. |
| `Access denied for user 'root'@'localhost' (using password: NO)` | The app has no password. Create `.streamlit\secrets.toml` (step 4) and run the command from the project folder. |
| `Access denied ... (using password: YES)` | The password or user in `secrets.toml` is wrong. Use the same login that works in Workbench. |
| `Can't connect to MySQL server on 'localhost:3306'` | MySQL is not running. Start it from *Services* (`services.msc` → MySQL80 → Start) or with `net start MySQL80` in an admin prompt. |
| `Unknown database 'EmployeeDBMS'` or `Table ... doesn't exist` | Create the database: `python -m scripts.setup_database` (step 5). |
| `ModuleNotFoundError: No module named 'streamlit'` (or `ems`) | The virtual environment is not active, or you are not in the project folder. Run `.venv\Scripts\activate` from the folder that contains `app.py`. |
| `The system cannot find the file specified` with `<` in PowerShell | PowerShell does not support `<`. Use Command Prompt or Workbench for the SQL files. |
| Port 8501 is already in use | Another Streamlit app is running. Close it, or use `--server.port 8502`. |

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Unit tests always run. The database tests run only when `EMS_TEST_DATABASE` is set; they rebuild that database from `database/schema.sql` and `database/seed.sql`, so point it at a throwaway database:

```bash
EMS_TEST_DATABASE=ems_test EMS_DB_USER=root EMS_DB_PASSWORD=secret pytest
```

GitHub Actions runs the full suite against MySQL 8 on every push and pull request.

## Project structure

```
├── app.py                    # Entry point and navigation
├── ems/
│   ├── analytics.py          # Workforce, salary, attendance and project analysis (pandas)
│   ├── auth.py               # Password hashing and sign-in
│   ├── config.py             # Database settings from secrets / env vars
│   ├── db.py                 # Connection pool and query helpers
│   ├── navigation.py         # Which pages each role sees
│   ├── repository.py         # All SQL queries
│   ├── session.py            # Signed-in user helpers
│   ├── ui.py                 # Shared UI helpers
│   ├── validation.py         # Form validation
│   └── views/                # One module per role, plus analytics pages
├── data/                     # CSV export of the dataset, used by the notebook
├── notebooks/
│   └── workforce_analysis.ipynb
├── scripts/
│   ├── generate_sample_data.py   # Analysis dataset + CSV export
│   └── setup_database.py         # Creates the database without the mysql client
├── database/
│   ├── schema.sql            # Tables, keys and constraints
│   ├── seed.sql              # Sample data and demo accounts
│   └── migrations/           # Upgrades for existing databases
├── assets/                   # Images, video and screenshots
├── tests/
└── .streamlit/               # Theme and secrets template
```

## Database schema

![Entity relationship diagram](assets/er-diagram.png)

| Table              | Purpose                                                      |
|--------------------|--------------------------------------------------------------|
| `employee`         | Employee details, job, department and salary                 |
| `department`       | Departments and their managers                               |
| `job`              | Job designations per department                              |
| `manager`          | Managers                                                     |
| `project`          | Projects, budget and status                                  |
| `assigned_project` | Which employees work on which project, and who assigned them |
| `attendance`       | One attendance entry per employee per day                    |
| `userlogin`        | Login accounts (1 = HR, 2 = Manager, 3 = Employee)           |

## Tech stack

- [Streamlit](https://streamlit.io/) for the interactive web app and dashboards
- [pandas](https://pandas.pydata.org/) and NumPy for the analysis
- [Altair](https://altair-viz.github.io/) for charts in the app, Matplotlib and SciPy in the notebook
- [MySQL](https://www.mysql.com/) for storage, via `mysql-connector-python`
- bcrypt for password hashing

## License

Released under the [MIT License](LICENSE).

Developed by Rohit Pawra.
