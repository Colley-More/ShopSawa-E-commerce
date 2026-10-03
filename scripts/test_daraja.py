"""Quick diagnostic script to test Daraja sandbox credentials and STK push."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce.settings')

import django
django.setup()

from payments.daraja import Daraja, format_phone_number

d = Daraja()
print("=== Daraja Configuration ===")
print(f"  Base URL:     {d.base_url}")
print(f"  Shortcode:    {d.shortcode}")
print(f"  Passkey:      {d.passkey[:10]}...")
print(f"  Consumer Key: {d.key[:10]}...")
print(f"  Callback URL: {d.callback_url}")
print(f"  Environment:  {d.env}")
print()

# Step 1: Test OAuth token
print("=== Step 1: Testing OAuth Token ===")
try:
    token = d._get_token()
    print(f"  [SUCCESS] Token obtained: {token[:20]}...")
except Exception as e:
    print(f"  [ERROR] Token failed: {e}")
    sys.exit(1)

# Step 2: Test STK push with sandbox test number
print()
print("=== Step 2: Testing STK Push ===")
test_phone = "254708374149"  # Safaricom sandbox test number
print(f"  Phone: {test_phone}")
print(f"  Amount: 1")
try:
    result = d.stk_push(
        phone_number=test_phone,
        amount=1,
        account_reference="Test123",
        transaction_desc="Test"
    )
    print(f"  [SUCCESS] STK Push Response: {result}")
except Exception as e:
    print(f"  [ERROR] STK Push Failed: {e}")
