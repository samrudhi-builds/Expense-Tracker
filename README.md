# Expense Tracker

Expense Tracker is a Python desktop app for recording expenses and reviewing spending by category. It was developed during an undergraduate internship at K. J. Somaiya College of Engineering. The app uses Tkinter for the interface, MySQL for storage, and Matplotlib for the spending chart.

## Screenshots

The dashboard and chart use fictional expenses.

![Expense Tracker dashboard with a data entry form and saved sample expenses](screenshots/dashboard.png)

![Horizontal bar chart of sample spending totals by category](screenshots/spending-by-category.png)

![Expense Tracker dialog describing a selected expense in a sentence](screenshots/expense-in-words.png)

## Run locally

Use Python 3.11 or later with Tkinter and Docker Compose v2. Run `python3 -m tkinter` to check that Tkinter is available. On Debian or Ubuntu, install `python3-tk` if the check fails.

The shell commands below use Bash. On Windows with Git Bash, activate the virtual environment with `source .venv/Scripts/activate`.

```bash
git clone https://github.com/samrudhi-builds/Expense-Tracker.git
cd Expense-Tracker
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set distinct, strong values for `EXPENSE_DB_PASSWORD` and `MYSQL_ROOT_PASSWORD` in `.env`. Shell-safe values such as random hex strings work with the commands below. `EXPENSE_DB_USER` is the dedicated application account. The app reads its connection settings from the environment and `.env` is ignored by Git. If port 3306 is in use, change `EXPENSE_DB_PORT` in `.env`.

```bash
docker compose up -d --wait
set -a
source .env
set +a
unset MYSQL_ROOT_PASSWORD
python Login.py
```

Docker Compose starts MySQL 8.4 on the loopback address and runs [schema.sql](schema.sql) when it creates the data volume. `docker compose stop` stops MySQL while keeping saved expenses in the volume. Run `docker compose up -d --wait` to start it again.

### Use an existing MySQL server

For a fresh database, create the database and apply [schema.sql](schema.sql) using an administrator. Give a dedicated application account `SELECT`, `INSERT`, `UPDATE`, and `DELETE` on its `ExpenseTracker` table. Set the `EXPENSE_DB_*` values for that server in `.env`, export them as above, and run `python Login.py`.

For the original database, back it up before applying [migrate_legacy.sql](migrate_legacy.sql) once as a database administrator. The original descriptions stay available. Existing rows start as **Uncategorized**, and old floating-point amounts are converted to two decimal places. Edit a saved expense to assign its category. If the legacy MySQL password is still in use, rotate it. Older Git commits contain that value.

## Use the app

- Enter a date, payee, category, amount, and payment method. The description is optional. Select **Add expense**.
- Select a row to view its details, edit it, delete it, or read it as a sentence. **Preview expense sentence** shows the wording for the current form.
- Select **Spending by category** for totals across all saved expenses. MySQL stores amounts as `DECIMAL(12,2)` and calculates totals before the chart is rendered.
- **Delete all expenses** asks for confirmation and deletes every expense in the current database.

## Verify the database

[GitHub Actions](https://github.com/samrudhi-builds/Expense-Tracker/actions/workflows/verify.yml) runs the tests against a fresh MySQL database.

`python -m unittest discover -s tests -v` runs form validation checks. To also run the MySQL integration checks, set `EXPENSE_DB_NAME` to an empty, disposable database whose name ends in `_test` and initialize it with [schema.sql](schema.sql). The integration tests insert and delete records in that database.

## Acknowledgments

Developed under the guidance of Prof. Vaibhav Chunekar and Prof. Anagha Raich as part of the in-house internship at K. J. Somaiya College of Engineering, Department of Information Technology.

## License

[MIT](LICENSE.md)
