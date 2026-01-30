"""
Security utilities for credential protection.
Provides functions to redact/mask sensitive information in logs.
"""

import re
from typing import Any, Dict


class CredentialRedactor:
    """
    Utility class for redacting sensitive credentials in logs and error messages.
    
    Security Design:
    - Masks API keys, secrets, tokens, and passwords
    - Preserves partial information for debugging (first/last few chars)
    - Handles various credential formats
    - Protects against accidental credential exposure
    """
    
    # Pattern to detect common credential formats
    CREDENTIAL_PATTERNS = {
        'api_key': r'(sk_(?:live|test)_[a-zA-Z0-9]{10,})',
        'secret': r'(whsec_[a-zA-Z0-9]{10,})',
        'token': r'(tok_[a-zA-Z0-9]{10,})',
        'bearer': r'(Bearer\s+[a-zA-Z0-9\-_]+)',
    }
    
    @staticmethod
    def redact_credential(credential: str, show_prefix: int = 7, show_suffix: int = 4) -> str:
        """
        Redact a credential value while preserving partial information for identification.
        
        Args:
            credential: The credential string to redact
            show_prefix: Number of characters to show at start
            show_suffix: Number of characters to show at end
        
        Returns:
            Redacted credential string
        
        Example:
            redact_credential("sk_test_EXAMPLE_KEY_REDACTED_12345")
            Returns: "sk_live*********************6789"
        """
        if not credential or len(credential) <= (show_prefix + show_suffix):
            return "*****"
        
        prefix = credential[:show_prefix]
        suffix = credential[-show_suffix:]
        masked_length = len(credential) - show_prefix - show_suffix
        
        return f"{prefix}{'*' * masked_length}{suffix}"
    
    @staticmethod
    def redact_text(text: str) -> str:
        """
        Redact known credential patterns from text.
        
        Args:
            text: Text that may contain credentials
        
        Returns:
            Text with credentials redacted
        """
        redacted = text
        
        for pattern_name, pattern in CredentialRedactor.CREDENTIAL_PATTERNS.items():
            # Find all matches first to avoid iterator issues
            matches = list(re.finditer(pattern, redacted))
            for match in matches:
                credential = match.group(1)
                redacted_cred = CredentialRedactor.redact_credential(credential)
                redacted = redacted.replace(credential, redacted_cred)
        
        return redacted
    
    @staticmethod
    def sanitize_dict(data: Dict[str, Any], sensitive_keys: list = None) -> Dict[str, Any]:
        """
        Create a sanitized copy of a dictionary with sensitive values redacted.
        
        Args:
            data: Dictionary potentially containing sensitive data
            sensitive_keys: List of key names to redact (case-insensitive)
        
        Returns:
            Sanitized dictionary copy
        """
        if sensitive_keys is None:
            sensitive_keys = ['api_key', 'api_secret', 'password', 'secret', 'token', 'credential']
        
        sanitized = {}
        sensitive_keys_lower = [k.lower() for k in sensitive_keys]
        
        for key, value in data.items():
            key_lower = key.lower()
            
            # Check if key name suggests sensitive data
            if any(sens_key in key_lower for sens_key in sensitive_keys_lower):
                sanitized[key] = CredentialRedactor.redact_credential(str(value))
            elif isinstance(value, dict):
                sanitized[key] = CredentialRedactor.sanitize_dict(value, sensitive_keys)
            else:
                sanitized[key] = value
        
        return sanitized


def mask_credential(credential: str, visible_chars: int = 4) -> str:
    """
    Simple credential masking function.
    
    Args:
        credential: Credential to mask
        visible_chars: Number of visible characters at the end
    
    Returns:
        Masked credential
    """
    if not credential or len(credential) <= visible_chars:
        return "*****"
    
    return f"{'*' * (len(credential) - visible_chars)}{credential[-visible_chars:]}"
