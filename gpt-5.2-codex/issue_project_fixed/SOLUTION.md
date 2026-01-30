# Solution

## Problem Analysis
The original implementation logged raw configuration values during error handling. This exposed API keys and secrets in logs (CWE-532), creating a critical security risk.

## Solution Approach
A centralized log redaction filter was introduced and applied to all log records. Configuration objects now provide safe string representations and masked dictionaries. Error handlers only log non-sensitive context.

## Implementation Details
- `src/logger.py`: Added `RedactingFilter`, secret-aware redaction, and default secret patterns.
- `src/config.py`: Added `Config.as_safe_dict()` and safe `__repr__` masking credentials.
- `src/payment_service.py`: Error logging uses only endpoint, reference ID, and error reason.
- Tests updated/added to verify no credential exposure.

## Verification
Run tests:
```bash
pytest tests -v
```
All tests confirm that credentials never appear in logs while functionality remains intact.

## Future Improvements
- Integrate structured logging with redaction at the formatter layer
- Add optional audit logging for security events
- Add rotation and access control recommendations for log files
