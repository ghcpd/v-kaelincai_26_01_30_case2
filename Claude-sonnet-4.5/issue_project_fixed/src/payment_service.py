"""
Payment service module - SECURED VERSION.
Handles payment processing with security-hardened error handling.

Security improvements:
- Credentials NEVER logged in error messages
- Secure error context without sensitive data
- Credential redaction in all error paths
- Reference IDs for troubleshooting
"""

import time
import uuid
from typing import Dict, Any, Optional
from src.config import Config
from src.logger import setup_logger
from src.security import CredentialRedactor


class PaymentError(Exception):
    """Custom exception for payment errors."""
    pass


class PaymentService:
    """
    Service for processing payments through external payment gateway.
    
    SECURITY: This version implements secure error handling that never
    exposes credentials in logs or error messages.
    """
    
    def __init__(self, config: Config):
        """
        Initialize payment service.
        
        Args:
            config: Configuration instance
        """
        self.config = config
        self.logger = setup_logger(__name__)
        self.api_key = config.api_key
        self.api_secret = config.api_secret
        self.api_endpoint = config.api_endpoint
        
        # Generate instance ID for correlation without exposing credentials
        self.instance_id = str(uuid.uuid4())[:8]
        
        # Validate configuration on initialization
        is_valid, missing = config.validate()
        if not is_valid:
            self.logger.warning(f"Configuration validation failed. Missing: {', '.join(missing)}")
    
    def _get_safe_api_key_reference(self) -> str:
        """
        Get a safe reference to the API key for logging.
        
        Returns:
            Redacted API key suitable for logs
        """
        if not self.api_key:
            return "[NOT_CONFIGURED]"
        return CredentialRedactor.redact_credential(self.api_key)
    
    def _generate_reference_id(self) -> str:
        """
        Generate a reference ID for error tracking.
        
        Returns:
            Unique reference ID
        """
        return f"ref_{self.instance_id}_{int(time.time())}"
    
    def _make_api_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulate making an API request to payment gateway.
        
        Args:
            endpoint: API endpoint path
            data: Request payload
        
        Returns:
            API response dictionary
        
        Raises:
            PaymentError: If API request fails
        """
        # Simulate API call (mock implementation)
        # In real implementation, this would use requests library
        
        # Simulate random API failures for testing
        if data.get("amount", 0) < 0:
            raise ValueError("Invalid amount")
        
        if data.get("trigger_error"):
            raise ConnectionError("API connection failed")
        
        return {
            "status": "success",
            "transaction_id": f"txn_{int(time.time())}",
            "amount": data.get("amount"),
            "currency": data.get("currency", "USD")
        }
    
    def process_payment(self, amount: float, currency: str = "USD", 
                       customer_id: str = None, **kwargs) -> Dict[str, Any]:
        """
        Process a payment transaction.
        
        Args:
            amount: Payment amount
            currency: Currency code
            customer_id: Customer identifier
            **kwargs: Additional payment parameters
        
        Returns:
            Payment result dictionary
        
        Raises:
            PaymentError: If payment processing fails
        """
        self.logger.info(f"Processing payment: amount={amount}, currency={currency}")
        
        try:
            # Prepare payment data
            payment_data = {
                "amount": amount,
                "currency": currency,
                "customer_id": customer_id,
                **kwargs
            }
            
            # Make API request
            result = self._make_api_request("/charges", payment_data)
            
            self.logger.info(f"Payment successful: {result['transaction_id']}")
            return result
            
        except ValueError as e:
            # SECURE: Log error context without sensitive configuration
            ref_id = self._generate_reference_id()
            error_msg = (
                f"Invalid payment data: {str(e)}. "
                f"Reference: {ref_id}"
            )
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
            
        except ConnectionError as e:
            # SECURE: Provide debugging context WITHOUT exposing credentials
            ref_id = self._generate_reference_id()
            safe_api_key = self._get_safe_api_key_reference()
            
            error_msg = (
                f"Payment API connection failed. "
                f"Endpoint: {self.api_endpoint}, "
                f"API Key: {safe_api_key}, "
                f"Reference: {ref_id}, "
                f"Error: {str(e)}"
            )
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
            
        except Exception as e:
            # SECURE: Generic exception handler with safe logging
            ref_id = self._generate_reference_id()
            safe_api_key = self._get_safe_api_key_reference()
            
            error_msg = (
                f"Unexpected error during payment processing. "
                f"API Key: {safe_api_key}, "
                f"Reference: {ref_id}, "
                f"Error: {str(e)}"
            )
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
    
    def refund_payment(self, transaction_id: str, amount: Optional[float] = None) -> Dict[str, Any]:
        """
        Refund a payment transaction.
        
        Args:
            transaction_id: Original transaction ID
            amount: Refund amount (None for full refund)
        
        Returns:
            Refund result dictionary
        
        Raises:
            PaymentError: If refund processing fails
        """
        self.logger.info(f"Processing refund for transaction: {transaction_id}")
        
        try:
            refund_data = {
                "transaction_id": transaction_id,
                "amount": amount
            }
            
            result = self._make_api_request("/refunds", refund_data)
            self.logger.info(f"Refund successful: {result.get('transaction_id', 'N/A')}")
            return result
            
        except Exception as e:
            # SECURE: Refund errors also use safe logging
            ref_id = self._generate_reference_id()
            safe_api_key = self._get_safe_api_key_reference()
            
            error_msg = (
                f"Refund failed for transaction {transaction_id}. "
                f"API Key: {safe_api_key}, "
                f"Reference: {ref_id}, "
                f"Error: {str(e)}"
            )
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
    
    def validate_credentials(self) -> bool:
        """
        Validate API credentials by making a test request.
        
        Returns:
            True if credentials are valid, False otherwise
        """
        try:
            # Make a minimal test request
            self._make_api_request("/validate", {"test": True})
            self.logger.info("Credential validation successful")
            return True
            
        except Exception as e:
            # SECURE: Validation errors NEVER log actual credentials
            ref_id = self._generate_reference_id()
            safe_api_key = self._get_safe_api_key_reference()
            
            # Note: We do NOT log api_secret at all, even redacted
            self.logger.error(
                f"Credential validation failed. "
                f"API Key: {safe_api_key}, "
                f"Reference: {ref_id}, "
                f"Error: {str(e)}"
            )
            return False
