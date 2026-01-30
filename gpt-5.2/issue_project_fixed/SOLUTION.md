# Solution

## Root cause
The original implementation constructed error strings that interpolated `api_key`, `api_secret`, and sometimes the entire configuration dictionary, then logged and raised those strings. This caused sensitive values to persist in logs and exception messages (CWE-532).

## Approach
1. Centralize redaction: add a logging `Filter` that scrubs known secret patterns (and configured secrets) from any log record.
2. Make messages safe by design: refactor `PaymentService` to never include credentials in log/exception strings. Use an incident id for correlation.
3. Avoid config dumps: expose a safe/redacted config view for diagnostics.

## Key changes
- `src/logger.py`: adds `RedactionFilter` and configures loggers with it.
- `src/payment_service.py`: error paths log safe context + incident id and raise `PaymentError` without secrets.
- `src/config.py`: removes hardcoded credential fallbacks and adds redacted views.
- `tests/`: updated to assert credentials never appear in logs.

## Verification
Run:
```cmd
pytest tests/ -v --cov=src
```
All tests should pass and `caplog.text` should contain no API keys/secrets.
