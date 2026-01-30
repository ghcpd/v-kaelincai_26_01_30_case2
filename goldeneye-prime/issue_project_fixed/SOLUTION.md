# Solution

## Problem Analysis
- Root cause: Error handlers and generic logs included `api_key`/`api_secret` directly.
- Scope: `process_payment`, `refund_payment`, `validate_credentials`, and `config.get_all()` exposed secrets.
- Tests verified vulnerability by asserting secrets appeared in logs.

## Solution Approach
- Add centralized redaction utilities (`src/security.py`).
- Introduce secure logger with filter + formatter (`src/logger.py`).
- Ensure business logic never constructs messages with raw secrets; pass masked context only.
- Config returns redacted data by default and avoids hardcoded secrets.

## Implementation Details
- `src/security.py`: `sanitize_message`, `redact_value`, `redact_dict`, `contains_secret`.
- `src/logger.py`: `SensitiveDataFilter`, `SafeFormatter`, `setup_logger` with redaction.
- `src/config.py`: `get_all(redact=True)` default; no hardcoded creds.
- `src/payment_service.py`: safe error handling with reference IDs; masked extra context; exceptions carry no secrets.
- Tests updated to assert absence of secrets and presence of redaction behaviors; added `tests/test_security.py`.

## Verification
- Run `pytest tests -v --cov=src`.
- All tests pass; no credentials in `caplog.text` or stdout.
- Before: tests asserted secrets present; After: tests assert secrets absent, redaction present.

## Future Improvements
- Add structured logging with JSON and automatic PII detection.
- Integrate secrets management (e.g., Azure Key Vault) and rotate keys.
- Expand regex patterns for broader credential formats.
