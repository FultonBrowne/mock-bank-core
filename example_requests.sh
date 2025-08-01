#!/bin/bash

# Example requests for the MockBankCore Flask server using curl
# Make sure the Flask server is running on http://localhost:5000

BASE_URL="http://localhost:5000"
API_BASE="$BASE_URL/api"

echo "🚀 Starting MockBankCore API Examples with curl"
echo "Make sure the Flask server is running on http://localhost:5000"
echo ""

# Function to print formatted responses
print_response() {
    echo "=================================================="
    echo "REQUEST: $1"
    echo "Status: $2"
    echo "Response: $3"
    echo "=================================================="
    echo ""
}

# Test 1: Get all accounts
echo "📋 Test 1: Getting all accounts..."
response=$(curl -s -w "\n%{http_code}" "$API_BASE/accounts")
status_code=$(echo "$response" | tail -n1)
response_body=$(echo "$response" | head -n -1)
print_response "GET /api/accounts - Retrieve customer accounts" "$status_code" "$response_body"

# Test 2: Get transactions for a specific account
# We'll use a sample account number - in practice you'd get this from the accounts response
echo "📋 Test 2: Getting transactions for account..."
sample_account="1234567890"  # Replace with actual account number from accounts response
response=$(curl -s -w "\n%{http_code}" "$API_BASE/accounts/$sample_account/transactions")
status_code=$(echo "$response" | tail -n1)
response_body=$(echo "$response" | head -n -1)
print_response "GET /api/accounts/$sample_account/transactions - Get account transactions" "$status_code" "$response_body"

# Test 3: Transfer funds between accounts
echo "📋 Test 3: Transferring funds between accounts..."
transfer_payload='{
    "source_account_number": "1234567890",
    "target_account_number": "0987654321",
    "amount": "50.00",
    "description": "Test transfer via curl"
}'
response=$(curl -s -w "\n%{http_code}" -X POST \
    -H "Content-Type: application/json" \
    -d "$transfer_payload" \
    "$API_BASE/transfer")
status_code=$(echo "$response" | tail -n1)
response_body=$(echo "$response" | head -n -1)
print_response "POST /api/transfer - Transfer 50.00 from 1234567890 to 0987654321" "$status_code" "$response_body"

# Test 4: Transfer with invalid account numbers
echo "📋 Test 4: Testing transfer with invalid accounts..."
invalid_transfer_payload='{
    "source_account_number": "INVALID_ACCOUNT",
    "target_account_number": "ALSO_INVALID",
    "amount": "100.00"
}'
response=$(curl -s -w "\n%{http_code}" -X POST \
    -H "Content-Type: application/json" \
    -d "$invalid_transfer_payload" \
    "$API_BASE/transfer")
status_code=$(echo "$response" | tail -n1)
response_body=$(echo "$response" | head -n -1)
print_response "POST /api/transfer - Invalid transfer (should fail)" "$status_code" "$response_body"

# Test 5: Transfer with missing data
echo "📋 Test 5: Testing transfer with missing data..."
incomplete_payload='{
    "source_account_number": "1234567890"
}'
response=$(curl -s -w "\n%{http_code}" -X POST \
    -H "Content-Type: application/json" \
    -d "$incomplete_payload" \
    "$API_BASE/transfer")
status_code=$(echo "$response" | tail -n1)
response_body=$(echo "$response" | head -n -1)
print_response "POST /api/transfer - Missing required data (should fail)" "$status_code" "$response_body"

# Test 6: Transfer to same account (should fail)
echo "📋 Test 6: Testing transfer to same account..."
same_account_payload='{
    "source_account_number": "1234567890",
    "target_account_number": "1234567890",
    "amount": "100.00",
    "description": "Transfer to same account"
}'
response=$(curl -s -w "\n%{http_code}" -X POST \
    -H "Content-Type: application/json" \
    -d "$same_account_payload" \
    "$API_BASE/transfer")
status_code=$(echo "$response" | tail -n1)
response_body=$(echo "$response" | head -n -1)
print_response "POST /api/transfer - Transfer to same account (should fail)" "$status_code" "$response_body"

echo "✅ All curl examples completed!"
echo ""
echo "💡 Tips:"
echo "- Replace account numbers with actual ones from your seeded data"
echo "- Check server logs for detailed error messages"
echo "- Use 'python example_requests.py' for Python examples"
echo "- Use 'python example_requests.py --interactive' for interactive mode" 