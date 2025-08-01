import sqlite3
import uuid
import datetime
from decimal import Decimal, InvalidOperation # Use Decimal for financial calculations

class MockBankCore:
    def __init__(self, db_path='mock_bank_core.db'):
        self.db_path = db_path
        self._initialize_db()

    def _initialize_db(self):
        """Initializes the SQLite database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create customers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, -- In real life: proper hashing
                phone TEXT
            )
        ''')

        # Create accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_number TEXT UNIQUE NOT NULL,
                customer_id INTEGER NOT NULL,
                account_type TEXT NOT NULL, -- e.g., 'checking', 'savings', 'loan'
                balance REAL NOT NULL DEFAULT 0.0,
                currency TEXT NOT NULL DEFAULT 'USD',
                status TEXT NOT NULL DEFAULT 'open', -- e.g., 'open', 'closed', 'dormant'
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            )
        ''')

        # Create transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                type TEXT NOT NULL, -- 'deposit', 'withdrawal', 'transfer_out', 'transfer_in', 'fee', 'interest'
                amount REAL NOT NULL,
                description TEXT,
                timestamp TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'posted', -- 'pending', 'posted', 'failed'
                target_account_id INTEGER, -- For transfers
                FOREIGN KEY (account_id) REFERENCES accounts(id),
                FOREIGN KEY (target_account_id) REFERENCES accounts(id)
            )
        ''')
        conn.commit()
        conn.close()
        print(f"Database initialized at {self.db_path}")

    def _execute_query(self, query, params=(), fetchone=False, fetchall=False, commit=False):
        """Helper to execute database queries."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute(query, params)
            if commit:
                conn.commit()
            if fetchone:
                return cursor.fetchone()
            if fetchall:
                return cursor.fetchall()
            return cursor  # Return cursor for operations that need lastrowid
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            conn.rollback() # Rollback on error
            raise
        finally:
            conn.close()
        return None

    def _generate_account_number(self):
        """Generates a unique, realistic-looking account number."""
        return str(uuid.uuid4().int)[:10] # A 10-digit number for simplicity

    # --- Customer Management ---

    def create_customer(self, first_name, last_name, email, password_hash, phone=None):
        """Creates a new customer."""
        now = datetime.datetime.now().isoformat()
        try:
            customer_id = self._execute_query(
                '''INSERT INTO customers (first_name, last_name, email, password_hash, phone)
                   VALUES (?, ?, ?, ?, ?)''',
                (first_name, last_name, email, password_hash, phone),
                commit=True
            ).lastrowid
            return {"id": customer_id, "first_name": first_name, "email": email}
        except sqlite3.IntegrityError:
            print(f"Error: Customer with email '{email}' already exists.")
            return None

    def get_customer_by_email(self, email):
        """Retrieves a customer by email."""
        row = self._execute_query(
            "SELECT id, first_name, last_name, email, password_hash, phone FROM customers WHERE email = ?",
            (email,), fetchone=True
        )
        if row:
            return {
                "id": row[0], "first_name": row[1], "last_name": row[2],
                "email": row[3], "password_hash": row[4], "phone": row[5]
            }
        return None

    def get_customer_accounts(self, customer_id):
        """Retrieves all accounts for a given customer."""
        rows = self._execute_query(
            "SELECT id, account_number, account_type, balance, currency, status FROM accounts WHERE customer_id = ?",
            (customer_id,), fetchall=True
        )
        return [
            {"id": r[0], "account_number": r[1], "account_type": r[2],
             "balance": r[3], "currency": r[4], "status": r[5]}
            for r in rows
        ]

    # --- Account Management ---

    def create_account(self, customer_id, account_type, initial_balance=Decimal('0.00'), currency='USD'):
        """Creates a new account for a customer."""
        customer = self._execute_query("SELECT id FROM customers WHERE id = ?", (customer_id,), fetchone=True)
        if not customer:
            print(f"Error: Customer with ID {customer_id} not found.")
            return None

        account_number = self._generate_account_number()
        now = datetime.datetime.now().isoformat()
        try:
            self._execute_query(
                '''INSERT INTO accounts (account_number, customer_id, account_type, balance, currency, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)''',
                (account_number, customer_id, float(initial_balance), currency, now, now),
                commit=True
            )
            print(f"Account {account_number} created for customer {customer_id} with type {account_type} and balance {initial_balance}.")
            return self.get_account_by_number(account_number)
        except sqlite3.IntegrityError:
            # Should not happen with UUID, but good to have
            print(f"Error creating account: Account number collision for {account_number}")
            return None

    def get_account_by_number(self, account_number):
        """Retrieves an account by its account number."""
        row = self._execute_query(
            "SELECT id, account_number, customer_id, account_type, balance, currency, status, created_at, updated_at FROM accounts WHERE account_number = ?",
            (account_number,), fetchone=True
        )
        if row:
            return {
                "id": row[0], "account_number": row[1], "customer_id": row[2],
                "account_type": row[3], "balance": Decimal(str(row[4])), "currency": row[5],
                "status": row[6], "created_at": row[7], "updated_at": row[8]
            }
        return None

    def get_account_by_id(self, account_id):
        """Retrieves an account by its internal ID."""
        row = self._execute_query(
            "SELECT id, account_number, customer_id, account_type, balance, currency, status, created_at, updated_at FROM accounts WHERE id = ?",
            (account_id,), fetchone=True
        )
        if row:
            return {
                "id": row[0], "account_number": row[1], "customer_id": row[2],
                "account_type": row[3], "balance": Decimal(str(row[4])), "currency": row[5],
                "status": row[6], "created_at": row[7], "updated_at": row[8]
            }
        return None

    def update_account_balance(self, account_id, new_balance):
        """Updates an account's balance."""
        now = datetime.datetime.now().isoformat()
        self._execute_query(
            "UPDATE accounts SET balance = ?, updated_at = ? WHERE id = ?",
            (float(new_balance), now, account_id),
            commit=True
        )

    # --- Transaction Processing ---

    def _record_transaction(self, account_id, transaction_type, amount, description, status='posted', target_account_id=None):
        """Helper to record a transaction."""
        now = datetime.datetime.now().isoformat()
        self._execute_query(
            '''INSERT INTO transactions (account_id, type, amount, description, timestamp, status, target_account_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (account_id, transaction_type, float(amount), description, now, status, target_account_id),
            commit=True
        )

    def deposit(self, account_number, amount, description="Deposit"):
        """Processes a deposit."""
        amount = Decimal(str(amount))
        if amount <= 0:
            print("Deposit amount must be positive.")
            return False

        account = self.get_account_by_number(account_number)
        if not account or account['status'] != 'open':
            print(f"Account {account_number} not found or not open.")
            return False

        new_balance = account['balance'] + amount
        try:
            # Use a transaction for atomicity
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("UPDATE accounts SET balance = ?, updated_at = ? WHERE id = ?",
                           (float(new_balance), datetime.datetime.now().isoformat(), account['id']))
            cursor.execute('''INSERT INTO transactions (account_id, type, amount, description, timestamp, status)
                               VALUES (?, ?, ?, ?, ?, ?)''',
                           (account['id'], 'deposit', float(amount), description,
                            datetime.datetime.now().isoformat(), 'posted'))
            conn.commit()
            print(f"Deposited {amount} to account {account_number}. New balance: {new_balance}")
            return True
        except sqlite3.Error as e:
            conn.rollback()
            print(f"Deposit failed for account {account_number}: {e}")
            return False
        finally:
            conn.close()

    def withdraw(self, account_number, amount, description="Withdrawal"):
        """Processes a withdrawal."""
        amount = Decimal(str(amount))
        if amount <= 0:
            print("Withdrawal amount must be positive.")
            return False

        account = self.get_account_by_number(account_number)
        if not account or account['status'] != 'open':
            print(f"Account {account_number} not found or not open.")
            return False

        if account['balance'] < amount:
            print(f"Insufficient funds in account {account_number}. Balance: {account['balance']}")
            return False

        new_balance = account['balance'] - amount
        try:
            # Use a transaction for atomicity
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("UPDATE accounts SET balance = ?, updated_at = ? WHERE id = ?",
                           (float(new_balance), datetime.datetime.now().isoformat(), account['id']))
            cursor.execute('''INSERT INTO transactions (account_id, type, amount, description, timestamp, status)
                               VALUES (?, ?, ?, ?, ?, ?)''',
                           (account['id'], 'withdrawal', float(amount), description,
                            datetime.datetime.now().isoformat(), 'posted'))
            conn.commit()
            print(f"Withdrew {amount} from account {account_number}. New balance: {new_balance}")
            return True
        except sqlite3.Error as e:
            conn.rollback()
            print(f"Withdrawal failed for account {account_number}: {e}")
            return False
        finally:
            conn.close()

    def transfer(self, source_account_number, target_account_number, amount, description="Transfer"):
        """Processes a transfer between two accounts."""
        amount = Decimal(str(amount))
        if amount <= 0:
            print("Transfer amount must be positive.")
            return False
        if source_account_number == target_account_number:
            print("Cannot transfer to the same account.")
            return False

        source_account = self.get_account_by_number(source_account_number)
        target_account = self.get_account_by_number(target_account_number)

        if not source_account or source_account['status'] != 'open':
            print(f"Source account {source_account_number} not found or not open.")
            return False
        if not target_account or target_account['status'] != 'open':
            print(f"Target account {target_account_number} not found or not open.")
            return False

        if source_account['balance'] < amount:
            print(f"Insufficient funds in source account {source_account_number}. Balance: {source_account['balance']}")
            return False

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            now = datetime.datetime.now().isoformat()

            # Debit source account
            cursor.execute("UPDATE accounts SET balance = balance - ?, updated_at = ? WHERE id = ?",
                           (float(amount), now, source_account['id']))
            # Credit target account
            cursor.execute("UPDATE accounts SET balance = balance + ?, updated_at = ? WHERE id = ?",
                           (float(amount), now, target_account['id']))

            # Record transactions for both accounts
            cursor.execute('''INSERT INTO transactions (account_id, type, amount, description, timestamp, status, target_account_id)
                               VALUES (?, ?, ?, ?, ?, ?, ?)''',
                           (source_account['id'], 'transfer_out', float(amount), description, now, 'posted', target_account['id']))
            cursor.execute('''INSERT INTO transactions (account_id, type, amount, description, timestamp, status, target_account_id)
                               VALUES (?, ?, ?, ?, ?, ?, ?)''',
                           (target_account['id'], 'transfer_in', float(amount), description, now, 'posted', source_account['id']))

            conn.commit()
            print(f"Transferred {amount} from {source_account_number} to {target_account_number}.")
            return True
        except sqlite3.Error as e:
            conn.rollback()
            print(f"Transfer failed: {e}")
            return False
        finally:
            conn.close()

    def get_account_transactions(self, account_number, limit=50):
        """Retrieves transactions for a given account."""
        account = self.get_account_by_number(account_number)
        if not account:
            return []

        rows = self._execute_query(
            '''SELECT id, type, amount, description, timestamp, status, target_account_id
               FROM transactions WHERE account_id = ? ORDER BY timestamp DESC LIMIT ?''',
            (account['id'], limit), fetchall=True
        )
        transactions = []
        for r in rows:
            txn = {
                "id": r[0], "type": r[1], "amount": Decimal(str(r[2])), "description": r[3],
                "timestamp": r[4], "status": r[5]
            }
            if r[6]: # target_account_id exists
                target_acc = self.get_account_by_id(r[6])
                txn['target_account_number'] = target_acc['account_number'] if target_acc else None
            transactions.append(txn)
        return transactions

    # --- Utility/Seeding ---

    def clear_database(self):
        """Deletes all data from the tables (for testing/resetting)."""
        tables = ['transactions', 'accounts', 'customers']
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        for table in tables:
            try:
                cursor.execute(f"DELETE FROM {table}")
                print(f"Cleared table: {table}")
            except sqlite3.Error as e:
                print(f"Error clearing table {table}: {e}")
        conn.commit()
        conn.close()

    def seed_data(self):
        """Populates the database with some dummy data."""
        self.clear_database() # Start fresh

        print("\n--- Seeding Data ---")
        customer1 = self.create_customer("Alice", "Smith", "alice@example.com", "hashed_password_alice", "555-1111")
        customer2 = self.create_customer("Bob", "Johnson", "bob@example.com", "hashed_password_bob", "555-2222")

        if customer1 and customer2:
            acc1_checking = self.create_account(customer1['id'], 'checking', Decimal('1500.75'))
            acc1_savings = self.create_account(customer1['id'], 'savings', Decimal('5000.00'))
            acc2_checking = self.create_account(customer2['id'], 'checking', Decimal('300.50'))
            acc2_savings = self.create_account(customer2['id'], 'savings', Decimal('250.00'))
            acc2_loan = self.create_account(customer2['id'], 'loan', Decimal('-10000.00')) # Loan is negative balance

            if acc1_checking and acc1_savings and acc2_checking and acc2_savings and acc2_loan:
                # Basic transactions for Alice
                self.deposit(acc1_checking['account_number'], Decimal('200.00'), "Paycheck")
                self.withdraw(acc1_checking['account_number'], Decimal('50.25'), "Groceries")
                self.transfer(acc1_checking['account_number'], acc1_savings['account_number'], Decimal('100.00'), "Savings transfer")

                # Transactions for Bob
                self.deposit(acc2_checking['account_number'], Decimal('100.00'), "Cash Deposit")
                self.transfer(acc2_checking['account_number'], acc1_checking['account_number'], Decimal('75.00'), "Payment for services")
                self.withdraw(acc2_loan['account_number'], Decimal('500.00'), "Loan disbursement (simulated)") # Loan balance increases
                print("\n--- Seeding Complete ---")

# --- Example Usage ---
if __name__ == "__main__":
    db_file = 'dev_bank_core.db'
    bank_core = MockBankCore(db_path=db_file)
    bank_core.seed_data()

    print("\n--- Testing Retrieval ---")
    alice = bank_core.get_customer_by_email("alice@example.com")
    if alice:
        print(f"Alice's Info: {alice['first_name']} {alice['last_name']} ({alice['email']})")
        alice_accounts = bank_core.get_customer_accounts(alice['id'])
        print("Alice's Accounts:")
        for acc in alice_accounts:
            print(f"  Account Number: {acc['account_number']}, Type: {acc['account_type']}, Balance: {acc['balance']} {acc['currency']}")
            txns = bank_core.get_account_transactions(acc['account_number'])
            print("    Recent Transactions:")
            if txns:
                for txn in txns:
                    target_info = f"to {txn['target_account_number']}" if 'target_account_number' in txn else ''
                    print(f"      - {txn['timestamp']} | {txn['type'].upper()}: {txn['amount']:.2f} {target_info} | {txn['description']} ({txn['status']})")
            else:
                print("      No transactions found.")

    print("\n--- Testing Failed Operations ---")
    bank_core.withdraw("NON_EXISTENT_ACC", Decimal('100'))
    bank_core.withdraw(alice_accounts[0]['account_number'], Decimal('100000')) # Too much
    bank_core.deposit(alice_accounts[0]['account_number'], Decimal('-50')) # Negative deposit
    bank_core.transfer(alice_accounts[0]['account_number'], alice_accounts[0]['account_number'], Decimal('100')) # Same account

    print("\n--- Final Balances after potential failures ---")
    alice = bank_core.get_customer_by_email("alice@example.com")
    if alice:
        alice_accounts = bank_core.get_customer_accounts(alice['id'])
        for acc in alice_accounts:
            print(f"  Account Number: {acc['account_number']}, Type: {acc['account_type']}, Final Balance: {acc['balance']} {acc['currency']}")