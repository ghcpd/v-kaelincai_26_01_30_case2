# Security Hardening Demo Project

## Overview

This project demonstrates common security vulnerabilities related to **API key and sensitive configuration management** in a payment processing application. It intentionally contains security issues for educational and testing purposes.

## Project Structure

```
issue_project/
├── src/
�?  ├── __init__.py
�?  ├── config.py              # Configuration loader (hardcoded secrets)
�?  ├── payment_service.py     # Payment service (logs credentials)
�?  └── logger.py              # Logging configuration
├── tests/
�?  ├── __init__.py
�?  ├── test_config.py         # Tests for configuration issues
�?  └── test_payment_service.py # Tests for logging security issues
├── data/
�?  └── config.json            # Plaintext configuration file
├── .gitignore
├── requirements.txt
├── README.md
├── KNOWN_ISSUE.md
└── run_tests.bat              # Windows batch script to run tests
```

## Security Issues Demonstrated

### 1. **Hardcoded Credentials** (config.py)
- Default API keys and secrets hardcoded in source code
- Used as fallback when configuration files are missing

### 2. **Plaintext Configuration Storage** (data/config.json)
- Sensitive credentials stored in plaintext JSON file
- No encryption or secure storage mechanism

### 3. **🔴 CRITICAL: Credential Logging** (payment_service.py)
- **PRIMARY ISSUE**: API keys and secrets logged in error messages
- Affects multiple methods: payment processing, refunds, validation
- Complete credentials exposed in logs when errors occur

## Prerequisites

- Python 3.8 or higher
- Windows 11 (or any Windows with PowerShell)

## Installation

### Option 1: Using the provided script (Recommended)

Simply run:
```cmd
run_tests.bat
```

This will:
1. Create a virtual environment
2. Install all dependencies
3. Run the test suite

### Option 2: Manual installation

```cmd
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v
```

## Running Tests

### Run all tests:
```cmd
pytest tests/ -v
```

### Run specific test file:
```cmd
pytest tests/test_payment_service.py -v
```

### Run with coverage:
```cmd
pytest tests/ --cov=src --cov-report=html
```

### Run specific test category:
```cmd
pytest tests/test_payment_service.py::TestPaymentService -v
```

## Expected Test Results

**Current State**: Several tests will PASS, but they document security vulnerabilities:

### Tests that PASS (demonstrating security issues exist):
- �?`test_api_connection_error_logs_credentials` - **PASSES** (bad: credentials in logs)
- �?`test_generic_error_logs_partial_credentials` - **PASSES** (bad: partial key exposed)
- �?`test_refund_error_logs_full_credentials` - **PASSES** (bad: credentials in refund logs)
- �?`test_credential_validation_logs_secrets` - **PASSES** (bad: key+secret logged together)
- �?`test_config_data_in_error_logs` - **PASSES** (bad: entire config dumped)
- �?`test_hardcoded_credentials_fallback` - **PASSES** (bad: hardcoded credentials exist)

### Tests that FAIL (showing what SHOULD be true):
- �?`test_credentials_should_be_redacted_in_logs` - **FAILS** (credentials not redacted)

## Understanding the Main Issue

The **critical security vulnerability** involves credential exposure in error handling:

**Problem Description**:
When the application encounters errors during payment processing, error handlers construct detailed diagnostic messages. These messages inadvertently include sensitive authentication credentials before logging them or including them in exception messages.

**Impact:**
- API credentials written to log files
- Credentials visible in console output
- Credentials may be collected by log aggregation systems
- Credentials could be exposed in error reporting tools
- Anyone with log access can steal credentials

## Triggering the Issue

The security issue can be triggered by:

1. **Connection failures** to the payment API
2. **Invalid credentials** during validation
3. **Unexpected errors** during payment processing
4. **Refund operation failures**

Example code that triggers credential logging:
```python
from src.config import Config
from src.payment_service import PaymentService

config = Config()
service = PaymentService(config)

# This will log full credentials when connection fails
try:
    service.process_payment(amount=100.00, trigger_error=True)
except Exception as e:
    # Check logs - credentials are exposed!
    pass
```

## Reproducing the Issue

### Method 1: Run the automated tests
```cmd
pytest tests/test_payment_service.py::TestPaymentService::test_api_connection_error_logs_credentials -v -s
```

Look for the error log output containing:
- `API Key: sk_test_EXAMPLE_KEY_REDACTED_12345`
- `API Secret: whsec_EXAMPLE_SECRET_REDACTED`

### Method 2: Manual reproduction
```python
import sys
sys.path.insert(0, 'c:\\BugBash\\issue_project')

from src.config import Config -v -s
```

Examine the test output and error logs for credential exposure patterns.

# Trigger error that logs credentials
try:
    service.process_payment(amount=100.00, trigger_error=True)
except:
    pass

# Check your console output - you'll see full credentials!
```

## What You Should See

When running tests, you should see error logs containing **actual credentials**:

```examine the error log output carefully. The tests will reveal where and how sensitive information appears in logs during error conditions.

## Security Best Practices (NOT currently implemented)

For a secure implementation, the code SHOULD:

1. �?**Never log credentials** - Even in error conditions
2. �?**Redact sensitive data** - Use masking techniques
3. �?**Use structured logging** - Separate sensitive fields
4. �?**Environment variables** - Store secrets in env vars, not files
5. �?**Secrets management** - Use secure credential storage systems

## Next Steps

See [KNOWN_ISSUE.md](KNOWN_ISSUE.md) for:
- Detailed problem analysis
- Security impact assessment
- Proposed fix approaches
- Implementation guidelines

## License

This is a demonstration project for educational purposes only.
Do NOT use this code in production without fixing the security issues.

## Contributing

ThTesting evidence
- General remediation principl