# Payment Service - Security Hardened Version

## Overview

This is a **secured version** of the payment processing application that addresses critical credential logging vulnerabilities. The application processes payments through an external payment gateway API with security-hardened error handling that **never** exposes API credentials in logs.

## 🔒 Security Improvements

This fixed version implements the following security enhancements:

### 1. **Credential Redaction**
- All API keys and secrets are automatically redacted in logs
- Preserves partial information for debugging (e.g., `sk_live***********6789`)
- Custom `CredentialRedactor` utility for consistent masking

### 2. **Secure Logging**
- Custom logging filter (`SensitiveDataFilter`) that strips credentials before logging
- Pattern-based detection of various credential formats
- Multi-layer protection: redaction at source + filter at logger level

### 3. **Secure Error Handling**
- All error messages use redacted credentials
- Reference IDs for error correlation without exposing secrets
- No configuration dumps containing sensitive data

### 4. **Configuration Security**
- Environment variables prioritized over config files
- `.env` file support for local development
- No hardcoded credential defaults
- Configuration sanitization before logging

## 🚀 Quick Start

### Installation

1. **Clone or navigate to the project:**
   ```bash
   cd issue_project_fixed
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure credentials:**
   
   Copy the example environment file:
   ```bash
   copy .env.example .env
   ```
   
   Edit `.env` and add your credentials:
   ```bash
   API_KEY=your_actual_api_key_here
   API_SECRET=your_actual_api_secret_here
   API_ENDPOINT=https://api.payment-gateway.example.com
   ```

### Running Tests

**Windows:**
```bash
run_tests.bat
```

**Manual (any platform):**
```bash
pytest tests/ -v
```

**With coverage:**
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

### Expected Test Results

All tests should **PASS**, including the security tests that previously failed:

```
tests/test_payment_service.py::TestPaymentService::test_api_connection_error_logs_credentials PASSED
tests/test_payment_service.py::TestPaymentServiceSecurityBestPractices::test_credentials_should_be_redacted_in_logs PASSED
tests/test_security.py::TestCredentialRedactor::test_redact_api_key PASSED
...
==================== XX passed in X.XXs ====================
```

## 📁 Project Structure

```
issue_project_fixed/
├── src/
�?  ├── __init__.py           # Package initialization
�?  ├── config.py             # Secure configuration management
�?  ├── logger.py             # Logger with sensitive data filtering
�?  ├── payment_service.py    # Payment service with secure error handling
�?  └── security.py           # Credential redaction utilities
├── tests/
�?  ├── __init__.py
�?  ├── test_config.py        # Configuration tests
�?  ├── test_payment_service.py  # Payment service security tests
�?  └── test_security.py      # Security utility tests
├── data/
�?  └── config.json           # Non-sensitive configuration (optional)
├── .env.example              # Environment variable template
├── .gitignore               # Prevents committing sensitive files
├── requirements.txt         # Python dependencies
├── README.md               # This file
├── SOLUTION.md             # Detailed solution explanation
└── run_tests.bat           # Test runner script
```

## 🔧 Usage

### Basic Payment Processing

```python
from src.config import Config
from src.payment_service import PaymentService

# Initialize with configuration
config = Config()  # Loads from environment variables
service = PaymentService(config)

# Process a payment
try:
    result = service.process_payment(
        amount=100.00,
        currency="USD",
        customer_id="cust_123"
    )
    print(f"Payment successful: {result['transaction_id']}")
except PaymentError as e:
    print(f"Payment failed: {e}")
    # Error message contains redacted credentials, safe to log
```

### Secure Error Example

When an error occurs, logs will show:

```
ERROR - Payment API connection failed. 
Endpoint: https://api.payment-gateway.example.com, 
API Key: sk_live*********************6789,  # �?REDACTED
Reference: ref_abc123_1234567890, 
Error: Connection timeout
```

**NOT** the vulnerable version:
```
ERROR - Failed to connect to payment API.
API Key: sk_test_EXAMPLE_KEY_REDACTED_12345,  # �?EXPOSED
API Secret: whsec_EXAMPLE_SECRET_REDACTED,  # �?EXPOSED
Error: Connection failed
```

## ⚙️ Configuration

### Environment Variables (Recommended)

Set these environment variables:

- `API_KEY` - Your payment gateway API key
- `API_SECRET` - Your payment gateway API secret  
- `API_ENDPOINT` - Payment gateway API endpoint URL

### Configuration File (Optional)

Non-sensitive settings can be stored in `data/config.json`:

```json
{
  "app_name": "PaymentAPI",
  "api_endpoint": "https://api.payment-gateway.example.com",
  "timeout": 30,
  "retry_attempts": 3
}
```

**⚠️ NEVER put credentials in config.json - use environment variables!**

## 🧪 Testing

### Test Categories

1. **Functionality Tests** - Verify payment processing works correctly
2. **Security Tests** - Verify credentials are never exposed in logs
3. **Utility Tests** - Test credential redaction utilities

### Running Specific Tests

```bash
# Test security specifically
pytest tests/test_security.py -v

# Test payment service
pytest tests/test_payment_service.py -v

# Test with verbose output showing logs
pytest tests/ -v -s
```

### Verifying the Fix

To verify credentials are protected, examine test output:

```bash
pytest tests/test_payment_service.py::TestPaymentServiceSecurityBestPractices::test_credentials_should_be_redacted_in_logs -v -s
```

You should see:
- �?Test passes
- �?Logs contain `sk_live*******` (redacted)
- �?Logs do NOT contain full credentials

## 🛡�?Security Features

### 1. Credential Redaction Utility

The `CredentialRedactor` class provides:

```python
from src.security import CredentialRedactor

# Redact a credential
api_key = "sk_live_51SecretKey789"
safe_key = CredentialRedactor.redact_credential(api_key)
# Result: "sk_live***********789"

# Redact credentials in text
text = "Error with key sk_live_51SecretKey789"
safe_text = CredentialRedactor.redact_text(text)
# Result: "Error with key sk_live***********789"

# Sanitize dictionary
config = {"api_key": "secret", "app_name": "MyApp"}
safe_config = CredentialRedactor.sanitize_dict(config)
# Result: {"api_key": "*****", "app_name": "MyApp"}
```

### 2. Logging Filter

Automatically applied to all loggers via `setup_logger()`:

```python
from src.logger import setup_logger

logger = setup_logger(__name__)

# This will be automatically redacted before output
logger.error(f"API Key: {api_key}")  
# Actual log: "API Key: sk_live*****"
```

### 3. Safe Error Messages

The `PaymentService` class generates error messages that:
- Include redacted credentials for context
- Provide reference IDs for troubleshooting
- Never expose full secrets

## 📊 Before vs. After

### Before (Vulnerable)

```python
# VULNERABLE CODE
error_msg = (
    f"Failed to connect. "
    f"API Key: {self.api_key}, "  # �?Full credential exposed
    f"API Secret: {self.api_secret}, "  # �?Secret exposed
    f"Error: {str(e)}"
)
self.logger.error(error_msg)
```

### After (Secured)

```python
# SECURE CODE
safe_api_key = self._get_safe_api_key_reference()
ref_id = self._generate_reference_id()

error_msg = (
    f"Failed to connect. "
    f"API Key: {safe_api_key}, "  # �?Redacted: sk_live*****
    f"Reference: {ref_id}, "  # �?Correlation ID
    f"Error: {str(e)}"
)
self.logger.error(error_msg)  # �?Additional filter protection
```

## 🔍 Troubleshooting

### "Configuration validation failed"

Ensure environment variables are set:

```bash
# Windows (PowerShell)
$env:API_KEY = "your_key"
$env:API_SECRET = "your_secret"
$env:API_ENDPOINT = "https://api.example.com"

# Windows (Command Prompt)
set API_KEY=your_key
set API_SECRET=your_secret
set API_ENDPOINT=https://api.example.com

# Or use .env file
```

### Tests fail with import errors

Ensure you're in the project directory and dependencies are installed:

```bash
cd issue_project_fixed
pip install -r requirements.txt
```

### Want to see redaction in action

Run a test with logging output:

```bash
pytest tests/test_payment_service.py::TestPaymentService::test_api_connection_error_logs_credentials -v -s
```

Look for `sk_live*****` in the output - that's the redaction working!

## 📚 Additional Resources

- See [SOLUTION.md](SOLUTION.md) for detailed explanation of the security fixes
- Review [tests/test_security.py](tests/test_security.py) for security test examples
- Check [src/security.py](src/security.py) for redaction implementation details

## 🤝 Contributing

When contributing:
- Never commit credentials or `.env` files
- Add tests for any new features
- Ensure all security tests pass
- Update documentation as needed

## ⚖️ License

This is a demonstration project for security best practices.

---

## Summary

This project demonstrates how to properly handle credentials in logging:

�?**DO:**
- Use environment variables for credentials
- Redact credentials before logging
- Implement logging filters as defense-in-depth
- Provide reference IDs for troubleshooting
- Test security measures thoroughly

�?**DON'T:**
- Log full credentials in error messages
- Store credentials in code or config files
- Assume partial credential exposure is safe
- Skip security testing
- Commit `.env` or credential files to version control

**The result:** Secure, production-ready error handling that protects sensitive data while maintaining debuggability.
