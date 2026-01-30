# Payment Service (Fixed Version)

## Overview
Secure demo payment processing service with credential-safe logging. This project fixes the original credential logging vulnerability (CWE-532) by redacting secrets, removing hardcoded fallbacks, and tightening configuration handling.

## 🔒 Security Improvements
- 🚫 **No credentials in logs** (full or partial); redaction filter scrubs messages
- 🧼 **Redaction utilities** mask known patterns (`sk_live_*`, `whsec_*`, JWT-like tokens)
- 🧰 **Config sanitization** via `get_all_sanitized()` for safe logging context
- ❌ **Hardcoded fallback credentials removed**
- 🔐 **.env support** for local dev (never commit real secrets)

## 🛠 Installation
```bash
cd issue_project_fixed
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## ⚙️ Configuration
Preferred via environment variables:
```
API_KEY=sk_live_example_key_do_not_use
API_SECRET=whsec_example_secret_do_not_use
API_ENDPOINT=https://api.payment-gateway.example.com
TIMEOUT=30
RETRY_ATTEMPTS=3
```

For local development, copy `.env.example` to `.env` and set values. A sample `data/config.json` is provided with dummy credentials for testing; do **not** store real secrets in files.

## ▶️ Quick Start
```python
from src.config import Config
from src.payment_service import PaymentService

config = Config()
service = PaymentService(config)
result = service.process_payment(amount=100.0, currency="USD", customer_id="cust_123")
print(result)
```

## ✅ Testing
```bash
cd issue_project_fixed
pytest tests/ -v --cov=src
```
All tests must pass with **no credentials** visible in output.

## 🧩 Key Modules
- `src/security.py` – redaction helpers (`mask_value`, `redact_message`, `redact_dict`)
- `src/logger.py` – `SensitiveDataFilter` applied to all loggers
- `src/config.py` – secure config loader (env-first, sanitized outputs)
- `src/payment_service.py` – payment/refund flows with safe error handling

## 📁 Project Structure
```
issue_project_fixed/
  src/
    config.py
    logger.py
    payment_service.py
    security.py
  tests/
    test_config.py
    test_payment_service.py
    test_security.py
  data/config.json (dummy data)
  .env.example
  requirements.txt
  run_tests.bat
  README.md
  SOLUTION.md
```
