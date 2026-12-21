"""
build.py — builds db/database.duckdb from the CSVs in db/data/.

Run with: uv run python db/build.py
(requires `uv add duckdb` first -- see README)
"""
from pathlib import Path
import duckdb

HERE = Path(__file__).parent
DATABASE = HERE / "database.duckdb"
DATA_DIR = HERE / "data"

DATABASE.unlink(missing_ok=True)

with duckdb.connect(DATABASE) as con:
    # ---- Instrument_Catalog: THE REAL-DATA TABLE -------------------------
    # Model/Category/SourceURL are real Leica Biosystems product names.
    # db/fetch_real_data.py fetches Leica's own public product pages live,
    # every run, and parses the product names out of that live response.
    # See README for the source links.
    con.execute("""
        CREATE TABLE Instrument_Catalog (
            Model VARCHAR PRIMARY KEY,
            Category VARCHAR NOT NULL,
            SourceURL VARCHAR NOT NULL
        )
    """)

    # ---- Price_List: synthetic tier pricing for each real model -----------
    con.execute("""
        CREATE TABLE Price_List (
            PriceID INTEGER PRIMARY KEY,
            Model VARCHAR NOT NULL REFERENCES Instrument_Catalog(Model),
            Tier VARCHAR NOT NULL CHECK (Tier IN ('Bronze', 'Silver', 'Gold')),
            TierIncludes VARCHAR NOT NULL,
            Currency VARCHAR NOT NULL,
            Cost DECIMAL(10,2) NOT NULL CHECK (Cost >= 0),
            SalesPrice DECIMAL(10,2) NOT NULL CHECK (SalesPrice > 0),
            MarginPct DECIMAL(5,3) NOT NULL,
            ValidFrom DATE NOT NULL,
            ValidTo DATE NOT NULL,
            NewPrice DECIMAL(10,2)
        )
    """)

    # ---- Customers / Contacts / Instruments / Contracts: synthetic --------
    con.execute("""
        CREATE TABLE Customers (
            CustomerID INTEGER PRIMARY KEY,
            CustomerName VARCHAR NOT NULL,
            City VARCHAR NOT NULL,
            State VARCHAR NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE Contacts (
            ContactID INTEGER PRIMARY KEY,
            CustomerID INTEGER NOT NULL REFERENCES Customers(CustomerID),
            FirstName VARCHAR NOT NULL,
            LastName VARCHAR NOT NULL,
            Title VARCHAR NOT NULL,
            Email VARCHAR NOT NULL,
            Phone VARCHAR NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE Instruments (
            InstrumentID INTEGER PRIMARY KEY,
            CustomerID INTEGER NOT NULL REFERENCES Customers(CustomerID),
            Model VARCHAR NOT NULL REFERENCES Instrument_Catalog(Model),
            SerialNumber VARCHAR NOT NULL,
            InstallDate DATE NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE Contracts (
            ContractID INTEGER PRIMARY KEY,
            InstrumentID INTEGER NOT NULL REFERENCES Instruments(InstrumentID),
            CustomerID INTEGER NOT NULL REFERENCES Customers(CustomerID),
            Tier VARCHAR CHECK (Tier IS NULL OR Tier IN ('Bronze', 'Silver', 'Gold')),
            ContractStart DATE,
            ContractEnd DATE,
            Notes VARCHAR NOT NULL
        )
    """)

    con.execute(f"INSERT INTO Instrument_Catalog BY NAME SELECT * FROM read_csv_auto('{DATA_DIR / 'instrument_catalog.csv'}')")
    con.execute(f"INSERT INTO Price_List BY NAME SELECT * FROM read_csv_auto('{DATA_DIR / 'price_list.csv'}')")
    con.execute(f"INSERT INTO Customers BY NAME SELECT * FROM read_csv_auto('{DATA_DIR / 'customers.csv'}')")
    con.execute(f"INSERT INTO Contacts BY NAME SELECT * FROM read_csv_auto('{DATA_DIR / 'contacts.csv'}')")
    con.execute(f"INSERT INTO Instruments BY NAME SELECT * FROM read_csv_auto('{DATA_DIR / 'instruments.csv'}')")
    con.execute(f"INSERT INTO Contracts BY NAME SELECT * FROM read_csv_auto('{DATA_DIR / 'contracts.csv'}')")

    # ---- account_board: the view the app's interface queries --------------
    # Joins Contracts with Instruments and Customers (the plan's required
    # join), plus Instrument_Catalog and Price_List to label each row with
    # its real category and a current annual value estimate.
    con.execute("""
        CREATE VIEW account_board AS
        SELECT
            c.ContractID,
            i.InstrumentID,
            i.Model,
            ic.Category,
            cust.CustomerID,
            cust.CustomerName,
            cust.City,
            cust.State,
            con.FirstName AS ContactFirstName,
            con.LastName AS ContactLastName,
            con.Title AS ContactTitle,
            con.Email AS ContactEmail,
            c.Tier,
            c.ContractStart,
            c.ContractEnd,
            c.Notes,
            CASE
                WHEN c.Tier IS NULL THEN 'New Business'
                WHEN c.ContractEnd < CURRENT_DATE THEN 'Lapsed'
                ELSE 'Expiring Soon'
            END AS Stage,
            pl.SalesPrice AS AnnualValue
        FROM Contracts c
        JOIN Instruments i ON c.InstrumentID = i.InstrumentID
        JOIN Customers cust ON c.CustomerID = cust.CustomerID
        JOIN Instrument_Catalog ic ON i.Model = ic.Model
        LEFT JOIN Price_List pl
            ON pl.Model = i.Model
            AND pl.Tier = COALESCE(c.Tier, 'Silver')
            AND CURRENT_DATE BETWEEN pl.ValidFrom AND pl.ValidTo
        LEFT JOIN (
            -- one contact per customer: the lowest ContactID on file, treated
            -- as the "primary" contact for that account
            SELECT *
            FROM Contacts
            QUALIFY ROW_NUMBER() OVER (PARTITION BY CustomerID ORDER BY ContactID) = 1
        ) con ON con.CustomerID = cust.CustomerID
    """)

    row_counts = con.sql("""
        SELECT 'Instrument_Catalog' AS table_name, COUNT(*) AS n FROM Instrument_Catalog
        UNION ALL SELECT 'Price_List', COUNT(*) FROM Price_List
        UNION ALL SELECT 'Customers', COUNT(*) FROM Customers
        UNION ALL SELECT 'Contacts', COUNT(*) FROM Contacts
        UNION ALL SELECT 'Instruments', COUNT(*) FROM Instruments
        UNION ALL SELECT 'Contracts', COUNT(*) FROM Contracts
    """).fetchall()
    for name, n in row_counts:
        print(f"{name}: {n} rows")

    stage_counts = con.sql("SELECT Stage, COUNT(*) FROM account_board GROUP BY Stage").fetchall()
    print("Stage counts:", stage_counts)

print(f"Built {DATABASE}")
