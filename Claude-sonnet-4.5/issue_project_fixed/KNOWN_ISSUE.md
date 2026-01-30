# KNOWN ISSUE - Credential Logging Vulnerability

## Issue Summary

**Status:** âœ?FIXED (see `issue_project_fixed/` for solution)  
**Severity:** ðŸ”´ CRITICAL  
**Type:** CWE-532 - Insertion of Sensitive Information into Log File

## Problem Description

The original `issue_project/` payment processing application logs complete API credentials (API keys and secrets) in error messages. This creates a critical security vulnerability where sensitive authentication data is exposed to anyone with access to:
- Console output
- Log files
- Log aggregation systems
- Error tracking services

## Vulnerable Code Locations

1. **ConnectionError handling** - Logs full API key and secret
2. **Generic exception handling** - Logs partial API key
3. **Refund error handling** - Logs full API key
4. **Credential validation** - Logs both key and secret
5. **Configuration errors** - Dumps entire config including secrets

## Impact

- Complete credential exposure in logs
- Potential unauthorized API access
- Financial fraud risk
- Compliance violations (PCI DSS, GDPR)

## Example of Vulnerability

**Vulnerable Log Output:**
```
ERROR - Failed to connect to payment API.
API Key: sk_test_EXAMPLE_KEY_REDACTED_12345
API Secret: whsec_EXAMPLE_SECRET_REDACTED
Error: Connection failed
```

Anyone with access to this log can steal the credentials and make unauthorized API calls.

## Solution

The vulnerability has been fixed in `issue_project_fixed/` with the following security enhancements:

1. **Credential Redaction** - All credentials automatically masked in logs
2. **Logging Filters** - Defense-in-depth credential stripping at logger level
3. **Secure Error Messages** - Reference IDs instead of credentials
4. **Configuration Security** - Environment variables prioritized over files

**Secured Log Output:**
```
ERROR - Payment API connection failed.
API Key: sk_live*********************6789
Reference: ref_a1b2c3d4_1706654400
Error: Connection failed
```

## How to Verify the Fix

Run tests in the fixed version:

```bash
cd issue_project_fixed
pytest tests/ -v
```

Expected result: All 22 tests PASS, including security tests that verify credentials are never exposed.

## References

- See `issue_project_fixed/README.md` for usage instructions
- See `issue_project_fixed/SOLUTION.md` for detailed fix explanation
- Run `issue_project_fixed/run_tests.bat` to verify the fix

---

**Last Updated:** January 30, 2026  
**Fixed By:** Security hardening implementation in `issue_project_fixed/`
