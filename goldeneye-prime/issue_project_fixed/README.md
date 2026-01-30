# Issue Project Fixed

Secure payment processing demo with credential redaction and safe logging.

## Overview
- Prevents credential exposure in logs (CWE-532)
- Adds redaction utilities and secure logger
- Safe configuration handling with redacted outputs

## Security Improvements
- No credentials in logs or exceptions
- Redaction filter (`SensitiveDataFilter`) and formatter (`SafeFormatter`)
- `Config.get_all(redact=True)` by default
- Masked context only; reference IDs for tracing

## Installation
```bash
cd issue_project_fixed
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Quick Start
```bash
set API_KEY=sk_live_example
set API_SECRET=whsec_example
python - <<"PY"
from src.config import Config
from src.payment_service import PaymentService
svc = PaymentService(Config())
print(svc.process_payment(10.0))
PY
```

## Configuration
- Use environment variables: `API_KEY`, `API_SECRET`, `API_ENDPOINT`
- Or edit `data/config.json` (placeholders only)
- See `.env.example`; do **not** commit real secrets

## Testing
```bash
cd issue_project_fixed
pytest tests -v --cov=src
```

## Logging & Redaction
- All logs pass through `SensitiveDataFilter` and `SafeFormatter`
- `src/security.py` provides `sanitize_message`, `redact_value`, `redact_dict`

## Notes
- Payment API calls are mocked for testing
- Focus is on credential redaction and safe error handling
