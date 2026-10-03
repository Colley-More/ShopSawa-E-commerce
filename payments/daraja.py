"""Daraja (M-PESA) helper for STK push and query requests."""
import os
import time
import base64
import logging
import requests
import warnings

logger = logging.getLogger(__name__)

# Try to use certifi certificates; if not available, fall back
try:
    import certifi
    SSL_VERIFY = certifi.where()
except ImportError:
    SSL_VERIFY = True


def format_phone_number(phone: str) -> str:
    """Format phone number to Safaricom Daraja required format (2547XXXXXXXX or 2541XXXXXXXX)."""
    p = str(phone).strip().replace('+', '').replace(' ', '').replace('-', '')
    if p.startswith('0') and len(p) == 10:
        return '254' + p[1:]
    if (p.startswith('7') or p.startswith('1')) and len(p) == 9:
        return '254' + p
    if p.startswith('254') and len(p) == 12:
        return p
    return p


class Daraja:
    def __init__(self, key=None, secret=None, shortcode=None, passkey=None, callback_url=None, env=None):
        self.key = key or os.environ.get('MPESA_CONSUMER_KEY', '')
        self.secret = secret or os.environ.get('MPESA_CONSUMER_SECRET', '')
        self.shortcode = str(shortcode or os.environ.get('MPESA_SHORTCODE', '174379'))
        self.passkey = passkey or os.environ.get('MPESA_PASSKEY', 'bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919')
        self.callback_url = callback_url or os.environ.get('MPESA_CALLBACK_URL', 'https://example.com/payments/callback/')
        self.env = (env or os.environ.get('MPESA_ENV', 'sandbox')).lower()
        self.base_url = 'https://sandbox.safaricom.co.ke' if self.env == 'sandbox' else 'https://api.safaricom.co.ke'

    def _get_verify(self):
        """Return SSL verify parameter. For sandbox, disable verification if certifi fails."""
        if self.env == 'sandbox':
            return False
        return SSL_VERIFY

    def _validate_credentials(self):
        missing = []
        if not self.key:
            missing.append('MPESA_CONSUMER_KEY')
        if not self.secret:
            missing.append('MPESA_CONSUMER_SECRET')
        if not self.shortcode:
            missing.append('MPESA_SHORTCODE')
        if not self.passkey:
            missing.append('MPESA_PASSKEY')
        if not self.callback_url:
            missing.append('MPESA_CALLBACK_URL')
        elif '<your-ngrok-subdomain>' in self.callback_url or 'example.com' in self.callback_url:
            raise ValueError(
                'MPESA_CALLBACK_URL is still using the placeholder/example value. Set it to your real public HTTPS callback, for example: https://YOUR-NGROK-SUBDOMAIN.ngrok-free.app/payments/callback/'
            )
        if missing:
            raise ValueError(
                'Missing Daraja credentials. Set the following in your .env file: ' + ', '.join(missing)
            )

    def _get_token(self):
        self._validate_credentials()
        url = f'{self.base_url}/oauth/v1/generate?grant_type=client_credentials'
        verify = self._get_verify()
        if verify is False:
            warnings.filterwarnings('ignore', message='Unverified HTTPS request')
        resp = requests.get(url, auth=(self.key, self.secret), timeout=30, verify=verify)
        resp.raise_for_status()
        token = resp.json().get('access_token')
        if not token:
            raise ValueError('Unable to get M-PESA access token from Daraja.')
        return token

    def stk_push(self, phone_number: str, amount: int, account_reference: str, transaction_desc: str = 'Payment'):
        """Trigger an STK push (Lipa Na M-PESA) request."""
        self._validate_credentials()
        formatted_phone = format_phone_number(phone_number)
        token = self._get_token()
        timestamp = time.strftime('%Y%m%d%H%M%S')
        password = base64.b64encode((self.shortcode + self.passkey + timestamp).encode()).decode()
        
        # Ensure AccountReference is max 12 chars and TransactionDesc is max 13 chars per Daraja specs
        ref = str(account_reference)[:12]
        desc = str(transaction_desc)[:13]
        
        # Safaricom requires Amount >= 1
        safe_amount = max(1, int(amount))
        
        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': safe_amount,
            'PartyA': formatted_phone,
            'PartyB': self.shortcode,
            'PhoneNumber': formatted_phone,
            'CallBackURL': self.callback_url,
            'AccountReference': ref,
            'TransactionDesc': desc,
        }
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        url = f'{self.base_url}/mpesa/stkpush/v1/processrequest'
        verify = self._get_verify()
        if verify is False:
            warnings.filterwarnings('ignore', message='Unverified HTTPS request')
        resp = requests.post(url, json=payload, headers=headers, timeout=30, verify=verify)
        
        # Capture detailed error from Safaricom before raising
        if resp.status_code != 200:
            try:
                error_detail = resp.json()
            except Exception:
                error_detail = resp.text
            raise ValueError(
                f'Daraja STK push failed (HTTP {resp.status_code}): {error_detail}'
            )
        
        return resp.json()

    def query_stk(self, checkout_request_id: str):
        """Query STK push status using CheckoutRequestID."""
        self._validate_credentials()
        token = self._get_token()
        timestamp = time.strftime('%Y%m%d%H%M%S')
        password = base64.b64encode((self.shortcode + self.passkey + timestamp).encode()).decode()
        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'CheckoutRequestID': checkout_request_id,
        }
        headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
        url = f'{self.base_url}/mpesa/stkpushquery/v1/query'
        verify = self._get_verify()
        if verify is False:
            warnings.filterwarnings('ignore', message='Unverified HTTPS request')
        resp = requests.post(url, json=payload, headers=headers, timeout=30, verify=verify)
        resp.raise_for_status()
        return resp.json()


