# Issue Project Fixed

## Overview
This project is a fixed version of the payment processing sample. It prevents credential exposure in logs while preserving payment and refund behavior.

## Security Improvements
- Centralized log redaction for API keys and secrets
- Safe configuration representation with masked credentials
- Error handling that never includes secrets

## Installation
```bash
cd issue_project_fixed
pip install -r requirements.txt
```

## Quick Start
```bash
set PAYMENT_API_KEY=sk_live_example_key
set PAYMENT_API_SECRET=whsec_example_secret
pytest tests -v
```

## Configuration
Use environment variables or data/config.json for non-secret defaults:
- PAYMENT_API_ENDPOINT
- PAYMENT_API_KEY
- PAYMENT_API_SECRET
- PAYMENT_TIMEOUT

Copy .env.example to .env for local development, but never commit secrets.

## Testing
```bash
pytest tests -v
```

Or use:
```bash
run_tests.bat
```
