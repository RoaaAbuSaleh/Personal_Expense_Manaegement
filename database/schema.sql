-- MoneyWise schema (SQLite). Four approved tables only.
PRAGMA foreign_keys = ON;

CREATE TABLE Users (
    id_user    INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    username   TEXT NOT NULL UNIQUE,
    password   TEXT NOT NULL,                       -- SHA-256 hash, never plain text
    role       TEXT NOT NULL CHECK (role IN ('User','Admin'))
);

CREATE TABLE Categories (
    id_category   INTEGER PRIMARY KEY AUTOINCREMENT,
    name_category TEXT NOT NULL UNIQUE,
    type          TEXT NOT NULL CHECK (type IN ('Income','Expense'))
);

CREATE TABLE Transactions (
    id_transaction   INTEGER PRIMARY KEY AUTOINCREMENT,
    id_user          INTEGER NOT NULL REFERENCES Users(id_user) ON DELETE CASCADE,
    id_category      INTEGER NOT NULL REFERENCES Categories(id_category),
    amount           REAL NOT NULL CHECK (amount > 0),
    date_transaction TEXT NOT NULL,                 -- YYYY-MM-DD
    note             TEXT DEFAULT ''
);

CREATE TABLE Budgets (
    id_budget  INTEGER PRIMARY KEY AUTOINCREMENT,
    id_user    INTEGER NOT NULL REFERENCES Users(id_user) ON DELETE CASCADE,
    month      INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    year       INTEGER NOT NULL,
    budget_cap REAL NOT NULL CHECK (budget_cap > 0),
    UNIQUE (id_user, month, year)
);

CREATE INDEX idx_tx_user_date ON Transactions(id_user, date_transaction);

-- Demo data (all demo passwords are 1234)
INSERT INTO Users (full_name, username, password, role) VALUES
 ('Sara Ahmad','sara123','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','User'),
 ('Noor Khaled','noor456','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','User'),
 ('Rayan Hassan','rayan_admin','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','Admin');

INSERT INTO Categories (name_category, type) VALUES
 ('Food','Expense'),('Transport','Expense'),('Study','Expense'),
 ('Shopping','Expense'),('Salary','Income'),('Gift','Income');

INSERT INTO Transactions (id_user,id_category,amount,date_transaction,note) VALUES
 (1,1,15,'2026-11-02','Lunch'),
 (1,5,900,'2026-11-05','Monthly salary'),
 (1,2,25,'2026-11-08','Bus'),
 (1,6,100,'2026-11-10','Gift'),
 (2,5,500,'2026-11-03','Allowance'),
 (2,1,120,'2026-11-06','Groceries');

INSERT INTO Budgets (id_user,month,year,budget_cap) VALUES (1,11,2026,1000),(2,11,2026,300);

