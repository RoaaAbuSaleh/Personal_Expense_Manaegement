# Personal_Expense_Manaegement
Personal Expenses & Monthly Budget Management System 
Software Engineering 901341 - Stage 3 MVP

What it dose: 
  Small web app that helps you keep track of your money. you add your income and expenses, set a   budget for the month , and see how much you spent and saved. If you go over your budget , the bar turns red.

There are two types of accounts:
  -User: adds, views, filters and deletes their own transactions, sets a monthly budget and sees the        report.
  -Admin: manages users and categories.

What we used:
  -HTML, CSS and JavaScript for the pages.
  -Python with Flask for the backend.
  -SQLite for the database (Users, Categories, Transactions, Budgets).

How to run it:
  you need Python 3.
  "pip install -r requirements.txt
  python app.py"
  Then open http://127.0.0.1:5000

The database is created the first time you run the app. If you want to start over, stop the app and delete database/moneywise.db.


Test accounts:
All of them use the password "1234".

Uusername:            Role:
_____________________________________
sara123              User
_____________________________________
rayan_admin          Admin

The sample data is from November 2026, so pick that month on the Budget page to see it.


Project files:
  app.py: connects the pages to the backend code.
  frontend/: the pages, styling and JavaScript.
  src/: login, search, transactions, budget and admin code.
  database/schema.sql: tables and sample data.
  tests/: unit and API tests.


Testing:
  python -m unittest discover -s tests -t . -v
  
There are 78 tests and they all pass. They use a temporary database, so your data is not changed.
