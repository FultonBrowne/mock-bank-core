# Example for a Flask/FastAPI endpoint (simplified)
from flask import Flask, request, jsonify
from core import MockBankCore
from decimal import Decimal # Important for amount handling
import sqlite3

app = Flask(__name__)
mock_core = MockBankCore('your_app_mock_core.db') # Use a specific DB file for your app
# You might want to seed this DB on app startup in a dev/test environment
# mock_core.seed_data() # Careful: this clears data on every run if not managed

# Simulating a user login (very basic, no actual auth)
current_customer_id = 1 # Assume Alice is logged in for mock purposes

@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    accounts = mock_core.get_customer_accounts(current_customer_id)
    # Convert Decimal to string for JSON serialization
    for acc in accounts:
        acc['balance'] = str(acc['balance'])
    return jsonify(accounts)

@app.route('/api/accounts/<account_number>/transactions', methods=['GET'])
def get_transactions(account_number):
    transactions = mock_core.get_account_transactions(account_number)
    # Convert Decimal to string for JSON serialization
    for txn in transactions:
        txn['amount'] = str(txn['amount'])
    return jsonify(transactions)

@app.route('/api/transfer', methods=['POST'])
def transfer_funds():
    data = request.json
    source_acc_num = data.get('source_account_number')
    target_acc_num = data.get('target_account_number')
    amount = Decimal(data.get('amount')) # Ensure Decimal conversion

    if not all([source_acc_num, target_acc_num, amount]):
        return jsonify({"error": "Missing transfer data"}), 400

    success = mock_core.transfer(source_acc_num, target_acc_num, amount, data.get('description', ''))
    if success:
        return jsonify({"message": "Transfer successful"}), 200
    else:
        return jsonify({"error": "Transfer failed", "details": "See server logs"}), 400

if __name__ == '__main__':
    # It's a good idea to always seed for dev if the DB doesn't exist or is empty
    conn = sqlite3.connect('your_app_mock_core.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM customers")
    if cursor.fetchone()[0] == 0:
        print("Seeding data for Flask app...")
        mock_core.seed_data()
    conn.close()

    app.run(debug=True)