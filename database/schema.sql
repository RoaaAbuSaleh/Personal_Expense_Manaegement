BEGIN TRANSACTION;
CREATE TABLE IF NOT EXISTS "Budgets" (
    "id_budget" INTEGER PRIMARY KEY AUTOINCREMENT,
    "id_user" INTEGER NOT NULL,
    "month" INTEGER NOT NULL
        CHECK("month" BETWEEN 1 AND 12),
    "year" INTEGER NOT NULL,
    "budget_cap" DECIMAL(10, 2) NOT NULL
        CHECK("budget_cap" > 0),
    UNIQUE("id_user", "month", "year"),
    FOREIGN KEY("id_user")
        REFERENCES "Users"("id_user") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "Categories" (
    "id_category" INTEGER PRIMARY KEY AUTOINCREMENT,
    "name_category" VARCHAR(50) NOT NULL UNIQUE,
    "type" VARCHAR(10) NOT NULL
        CHECK("type" IN ('Income', 'Expense'))
);
CREATE TABLE IF NOT EXISTS "Transactions" (
    "id_transaction" INTEGER PRIMARY KEY AUTOINCREMENT,
    "id_user" INTEGER NOT NULL,
    "id_category" INTEGER NOT NULL,
    "amount" DECIMAL(10, 2) NOT NULL
        CHECK("amount" > 0),
    "date_transaction" DATE NOT NULL
        CHECK("date_transaction" GLOB
        '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    "note" VARCHAR(255),
    FOREIGN KEY("id_category")
        REFERENCES "Categories"("id_category"),
    FOREIGN KEY("id_user")
        REFERENCES "Users"("id_user") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "Users" (
    "id_user" INTEGER PRIMARY KEY AUTOINCREMENT,
    "full_name" VARCHAR(100) NOT NULL,
    "username" VARCHAR(50) NOT NULL UNIQUE,
    "password" VARCHAR(255) NOT NULL,
    "role" VARCHAR(10) NOT NULL DEFAULT 'User'
        CHECK("role" IN ('Admin', 'User'))
);
INSERT INTO "Budgets" ("id_budget","id_user","month","year","budget_cap") VALUES (1,1,11,2026,1000);
INSERT INTO "Budgets" ("id_budget","id_user","month","year","budget_cap") VALUES (2,2,11,2026,300);
INSERT INTO "Categories" ("id_category","name_category","type") VALUES (1,'Food','Expense');
INSERT INTO "Categories" ("id_category","name_category","type") VALUES (2,'Transport','Expense');
INSERT INTO "Categories" ("id_category","name_category","type") VALUES (3,'Study','Expense');
INSERT INTO "Categories" ("id_category","name_category","type") VALUES (4,'Shopping','Expense');
INSERT INTO "Categories" ("id_category","name_category","type") VALUES (5,'Salary','Income');
INSERT INTO "Categories" ("id_category","name_category","type") VALUES (6,'Gift','Income');
INSERT INTO "Transactions" ("id_transaction","id_user","id_category","amount","date_transaction","note") VALUES (1,1,5,900,'2026-11-05','Monthly');
INSERT INTO "Transactions" ("id_transaction","id_user","id_category","amount","date_transaction","note") VALUES (2,1,6,100,'2026-11-10','Gift');
INSERT INTO "Transactions" ("id_transaction","id_user","id_category","amount","date_transaction","note") VALUES (3,1,1,25,'2026-11-02','Lunch');
INSERT INTO "Transactions" ("id_transaction","id_user","id_category","amount","date_transaction","note") VALUES (4,1,2,15,'2026-11-08','Bus');
INSERT INTO "Transactions" ("id_transaction","id_user","id_category","amount","date_transaction","note") VALUES (5,2,5,500,'2026-11-01','Monthly');
INSERT INTO "Transactions" ("id_transaction","id_user","id_category","amount","date_transaction","note") VALUES (6,2,4,120,'2026-11-15','Clothes');
INSERT INTO "Users" ("id_user","full_name","username","password","role") VALUES (1,'Sara Ahmad','sara123','45ef426ce9eb1b97a7e50405056ab73a67eeda88013ff5e87470aeecfdfc1714','User');
INSERT INTO "Users" ("id_user","full_name","username","password","role") VALUES (2,'Noor Ali','noor456','53cea2cca0636cb30061324bd87e710931cb77154605188abdf5c577562cdf20','User');
INSERT INTO "Users" ("id_user","full_name","username","password","role") VALUES (3,'Rayan Admin','rayan_admin','054eff6ef923797ac42d1ea652d4d204fef31a08b449a43c74e58047a0e091e6','Admin');
COMMIT;
