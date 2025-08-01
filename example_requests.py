#!/usr/bin/env python3
"""
Example requests for the MockBankCore Flask server.

This file contains examples of how to interact with the banking API endpoints.
You can run these examples to test the server functionality.
"""

import requests
import json
from decimal import Decimal

# Server configuration
BASE_URL = "http://localhost:5000"
API_BASE = f"{BASE_URL}/api"

def print_response(response, description):
    """Helper to print formatted API responses."""
    print(f"\n{'='*50}")
    print(f"REQUEST: {description}")
    print(f"Status: {response.status_code}")
    
    # Handle different response types
    try:
        if response.text.strip():
            # Try to parse as JSON
            try:
                response_json = response.json()
                print(f"Response: {json.dumps(response_json, indent=2)}")
            except json.JSONDecodeError:
                # If not JSON, print as text
                print(f"Response (text): {response.text}")
        else:
            print("Response: (empty)")
    except Exception as e:
        print(f"Response: Error parsing response - {e}")
        print(f"Raw response: {response.text}")
    
    print(f"{'='*50}")

def test_get_accounts():
    """Example: Get all accounts for the current customer."""
    response = requests.get(f"{API_BASE}/accounts")
    print_response(response, "GET /api/accounts - Retrieve customer accounts")

def test_get_transactions(account_number):
    """Example: Get transactions for a specific account."""
    response = requests.get(f"{API_BASE}/accounts/{account_number}/transactions")
    print_response(response, f"GET /api/accounts/{account_number}/transactions - Get account transactions")

def test_transfer_funds(source_account, target_account, amount, description=""):
    """Example: Transfer funds between accounts."""
    payload = {
        "source_account_number": source_account,
        "target_account_number": target_account,
        "amount": str(amount),
        "description": description
    }
    response = requests.post(f"{API_BASE}/transfer", json=payload)
    print_response(response, f"POST /api/transfer - Transfer {amount} from {source_account} to {target_account}")

def test_invalid_transfer():
    """Example: Test transfer with invalid data."""
    payload = {
        "source_account_number": "INVALID_ACCOUNT",
        "target_account_number": "ALSO_INVALID",
        "amount": "100.00"
    }
    response = requests.post(f"{API_BASE}/transfer", json=payload)
    print_response(response, "POST /api/transfer - Invalid transfer (should fail)")

def test_missing_data_transfer():
    """Example: Test transfer with missing required fields."""
    payload = {
        "source_account_number": "1234567890",
        # Missing target_account_number and amount
    }
    response = requests.post(f"{API_BASE}/transfer", json=payload)
    print_response(response, "POST /api/transfer - Missing required data (should fail)")

def check_server_health():
    """Check if the server is running and accessible."""
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        return True
    except requests.exceptions.ConnectionError:
        return False
    except Exception:
        return False

def run_all_examples():
    """Run all example requests to demonstrate the API."""
    print("🚀 Starting MockBankCore API Examples")
    print("Make sure the Flask server is running on http://localhost:5000")
    
    # Check if server is running
    if not check_server_health():
        print("❌ Error: Server is not running or not accessible.")
        print("Please start the server with: python server.py")
        print("Then try again.")
        return
    
    print("✅ Server is running!")
    
    try:
        # Test 1: Get all accounts
        test_get_accounts()
        
        # Test 2: Get transactions for first account (we'll need to get account numbers first)
        # For this example, we'll use a sample account number from the seeded data
        # In practice, you'd get this from the accounts response
        sample_account = "1234567890"  # This will be replaced with actual account number
        
        # Get accounts first to get real account numbers
        accounts_response = requests.get(f"{API_BASE}/accounts")
        if accounts_response.status_code == 200:
            accounts = accounts_response.json()
            if accounts:
                # Use the first account for transaction examples
                first_account = accounts[0]['account_number']
                test_get_transactions(first_account)
                
                # Test 3: Transfer between accounts (if we have multiple accounts)
                if len(accounts) > 1:
                    second_account = accounts[1]['account_number']
                    test_transfer_funds(
                        first_account, 
                        second_account, 
                        "50.00", 
                        "Test transfer between accounts"
                    )
                    
                    # Test 4: Another transfer with different amount
                    test_transfer_funds(
                        second_account,
                        first_account,
                        "25.00",
                        "Return transfer"
                    )
        
        # Test 5: Invalid transfer
        test_invalid_transfer()
        
        # Test 6: Transfer with missing data
        test_missing_data_transfer()
        
        print("\n✅ All examples completed!")
        
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to server.")
        print("Make sure the Flask server is running with: python server.py")
    except Exception as e:
        print(f"❌ Error running examples: {e}")

def interactive_mode():
    """Interactive mode for testing specific endpoints."""
    print("\n🔧 Interactive Mode")
    
    # Check if server is running
    if not check_server_health():
        print("❌ Error: Server is not running or not accessible.")
        print("Please start the server with: python server.py")
        print("Then try again.")
        return
    
    print("✅ Server is running!")
    print("Enter 'quit' to exit")
    
    while True:
        print("\nAvailable commands:")
        print("1. accounts - Get all accounts")
        print("2. transactions <account_number> - Get transactions for account")
        print("3. transfer <from> <to> <amount> <description> - Transfer funds")
        print("4. quit - Exit")
        
        command = input("\nEnter command: ").strip().split()
        
        if not command:
            continue
            
        if command[0] == "quit":
            break
        elif command[0] == "accounts":
            test_get_accounts()
        elif command[0] == "transactions" and len(command) > 1:
            test_get_transactions(command[1])
        elif command[0] == "transfer" and len(command) > 3:
            amount = command[3]
            description = " ".join(command[4:]) if len(command) > 4 else ""
            test_transfer_funds(command[1], command[2], amount, description)
        else:
            print("Invalid command. Please try again.")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_mode()
    else:
        run_all_examples()