# Known Security Issues

## Issue Classification

**Category**: Security / Hardening  
**Severity**: üî¥ **CRITICAL**  
**Type**: Sensitive Data Exposure in Logs  
**CWE**: CWE-532 (Insertion of Sensitive Information into Log File)

## Problem Summary

The application **logs sensitive API credentials in error messages**, exposing API keys and secrets to anyone with access to log files, console output, or log aggregation systems.

---

## Detailed Problem Description

### Issue #1: Credential Logging in Error Handlers (CRITICAL)

**Nature**: Error handling code includes sensitive credentials in log messages

**Behavior**: When exceptions occur during API operations, the error handlers construct detailed error messages that include complete API credentials (keys and secrets) before writing them to logs.

**Scope**: Multiple error handling paths throughout the payment processing flow are affected, including:
- API connection failures
- Generic exception handling
- Payment refund operations
- Credential validation attempts

### Issue #2: Configuration Data Dumping

**Nature**: Entire configuration objects logged during error conditions

**Behavior**: When certain validation errors occur, the complete configuration dictionary is serialized and included in error messages, potentially exposing multiple sensitive values at once.

### Issue #3: Hardcoded Credential Fallbacks

**Nature**: Default credentials embedded in source code

**Behavior**: The configuration module contains hardcoded API credentials used as fallback values when configuration files are missing or incomplete.

### Issue #4: Plaintext Configuration Storage

**Nature**: Sensitive data stored without encryption

**Behavior**: API keys and secrets are stored in plaintext JSON configuration files without any encryption or secure storage mechanism

---

## Trigger Conditions

The credential logging issue is triggered when:

1. **Network/Connection Errors**:
   - Payment API endpoint unreachable
   - Network timeouts or failures
   - DNS resolution failures

2. **API Errors**:
   - Invalid API responses
   - Service unavailable (503)
   - Rate limiting (429)

3. **Authentication Failures**:
   - Invalid credentials during validation
   - Expired API keys
   - Incorrect API secrets

4. **Unexpected Exceptions**:
   - Any unhandled exception during payment processing
   - Python runtime errors (AttributeError, TypeError, etc.)

**Reproduction Rate**: 100% when error conditions occur

---

## Security Impact

### Severity: CRITICAL

**Why This Is Critical**:

1. **Complete Credential Exposure**:
   - Full API keys and secrets visible in logs
   - No masking or redaction applied
   - Both authentication credentials exposed together

2. **Persistent Exposure**:
   - Credentials stored in log files (may persist for months/years)
   - Logs may be backed up to multiple systems
   - Hard to completely remove after exposure

3. **Wide Attack Surface**:
   - **Console/Terminal**: Developers see credentials during testing
   - **Log Files**: Stored on disk, accessible to admins
   - **Log Aggregation**: Sent to Splunk, ELK, CloudWatch, etc.
   - **Error Monitoring**: Sent to Sentry, Rollbar, etc.
   - **CI/CD Logs**: Exposed in build/deployment logs
   - **Support Teams**: Customer service viewing error logs

4. **Potential Consequences**:
   - Unauthorized API access
   - Financial fraud (payment gateway access)
   - Data theft
   - Service disruption
   - Compliance violations (PCI DSS, GDPR)
   - Reputational damage

### CVSS Score (Estimated): 9.1 (Critical)
- **Attack Vector**: Local/Network
- **Attack Complexity**: Low
- **Privileges Required**: Low (log access)
- **User Interaction**: None
- **Scope**: Changed (affects payment system)
- **Confidentiality Impact**: High
- **Integrity Impact**: High
- **Availability Impact**: High

---

## Current vs. Expected Behavior

### Current Behavior (VULNERABLE):
```
ERROR - Failed to connect to payment API. 
Endpoint: https://api.payment-gateway.example.com, 
API Key: sk_test_EXAMPLE_KEY_REDACTED_12345,    ‚Ü?FULL KEY EXPOSED
API Secret: whsec_EXAMPLE_SECRET_REDACTED, ‚Ü?FULL SECRET EXPOSED
Error: API connection failed
```

### Expected Behavior (SECURE):
```
ERROR - Failed to connect to payment API. 
Endpoint: https://api.payment-gateway.example.com, 
API Key: sk_live_*****************************89,   ‚Ü?REDACTED
API Secret: ********,                              ‚Ü?REDACTED
Error: API connection failed
Incident ID: inc_1234567890 (for support reference)
```

---

## Test Evidence

The following automated tests document and reproduce the issue:

### Failing Security Tests (Expected to FAIL in secure code):

1. **test_credentials_should_be_redacted_in_logs** ‚ù?
   - **File**: [tests/test_payment_service.py](tests/test_payment_service.py#L170)
   - **Result**: FAILS - Credentials found in logs (not redacted)
   - **Purpose**: Documents desired secure behavior

### Passing Vulnerability Tests (Currently PASS, demonstrating issues):

2. **test_api_connection_error_logs_credentials** ‚ú?
   - **File**: [tests/test_payment_service.py](tests/test_payment_service.py#L44)
   - **Result**: PASSES - Confirms credentials in connection error logs
   - **Demonstrated**: Full API key and secret in error logs

3. **test_generic_error_logs_partial_credentials** ‚ú?
   - **File**: [tests/test_payment_service.py](tests/test_payment_service.py#L73)
   - **Result**: PASSES - Confirms partial key exposure
   - **Demonstrated**: First 10 characters of API key logged

4. **test_refund_error_logs_full_credentials** ‚ú?
   - **File**: [tests/test_payment_service.py](tests/test_payment_service.py#L101)
   - **Result**: PASSES - Confirms credentials in refund errors
   - **Demonstrated**: Issue affects multiple methods

5. **test_credential_validation_logs_secrets** ‚ú?
   - **File**: [tests/test_payment_service.py](tests/test_payment_service.py#L128)
   - **Result**: PASSES - Confirms both key and secret logged together
   - **Demonstrated**: Worst-case: complete credential pair exposure

6. **test_config_data_in_error_logs** ‚ú?
   - **File**: [tests/test_payment_service.py](tests/test_payment_service.py#L157)
   - **Result**: PASSES - Confirms entire configuration dumped
   - **Demonstrtests/test_payment_service.py
   - **Result**: FAILS - Credentials found in logs (not redacted)
   - **Purpose**: Documents desired secure behavior

### PasConsiderations

**Note**: This document intentionally does not provide specific solutions. The goal is to identify and reproduce the security issues through automated tests. Developers should analyze the codebase and implement appropriate fixes based on security best practices.

### General Remediation Principles

1. **Credential Redaction**: Sensitive data should never appear in logs
2. **Structured Logging**: Consider logging frameworks with built-in filtering
3. **Secrets Management**: Use secure storage mechanisms for credentials
4. **Error Correlation**: Use reference IDs instead of detailed context in logs
5. **Configuration Security**: Avoid plaintext storage of sensitive values
6. **Code Review**: Establish review processes to catch similar issues

---

## Additional Recommendations

### Code Review Checklist
- [ ] No credentials in log messages
- [ ] No credentials in exception messages
- [ ] No `print()` statements with sensitive data
- [ ] No credentials in `__repr__` or `__str__` methods
- [ ] No credentials in error responses to clients
- [ ] No credentials in URLs or query parameters

### Security Testing
- [ ] Add regression tests for credential redaction
- [ ] Static analysis for credential patterns (e.g., `truffleHog`, `git-secrets`)
- [ ] Regular security audits of log files
- [ ] Penetration testing of log access paths

### Operational Security
- [ ] Restrict log file access (filesystem permissions)
- [ ] Encrypt log files at rest
- [ ] Secure log aggregation pipelines (TLS)
- [ ] Implement log retention policies
- [ ] Regular credential rotation schedule
- [ ] Incident response plan for credential exposure

---

## References

- **CWE-532**: Insertion of Sensitive Information into Log File  
  https://cwe.mitre.org/data/definitions/532.html

- **OWASP Logging Cheat Sheet**  
  https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html

- **PCI DSS Requirement 3.4**: Render PAN unreadable anywhere it is stored  
  (Applies to all sensitive authentication data)

- **NIST SP 800-63B**: Digital Identity Guidelines (Authentication)  
  https://pages.nist.gov/800-63-3/sp800-63b.html

---

## Conclusion

The credential logging vulnerability is a **CRITICAL security issue** that must be addressed immediately. The exposed credentials can lead to:
- Unauthorized payment processing
- Financial fraud
- Service compromise
- Compliance violations

**Priority**: Fix before production deployment.

**Estimated Effort**: 4-8 hours for comprehensive fix (all approaches).

**Status**: üî¥ **OPEN** - Awaiting fix implementation.
