"""
Payment service module.
Handles payment processing with third-party payment gateway.

SECURITY ISSUE: This module logs sensitive information (API keys) in error messages.
"""

import time
from typing import Dict, Any, Optional
from src.config import Config
from src.logger import setup_logger


class PaymentError(Exception):
    """Custom exception for payment errors."""
    pass


class PaymentService:
    """
    Service for processing payments through external payment gateway.
    
    SECURITY ISSUE: Logs sensitive credentials in error messages.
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
            # SECURITY ISSUE: Log includes sensitive configuration details
            error_msg = f"Invalid payment data: {e}. Config: {self.config.get_all()}"
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
            
        except ConnectionError as e:
            # CRITICAL SECURITY ISSUE: Logs expose API credentials in error messages
            # This is the main bug we want to demonstrate
            error_msg = (
                f"Failed to connect to payment API. "
                f"Endpoint: {self.api_endpoint}, "
                f"API Key: {self.api_key}, "
                f"API Secret: {self.api_secret}, "
                f"Error: {str(e)}"
            )
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
            
        except Exception as e:
            # SECURITY ISSUE: Generic exception handler also logs sensitive info
            error_msg = (
                f"Unexpected error during payment processing. "
                f"Credentials used - API Key: {self.api_key[:10]}..., "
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
        """
        self.logger.info(f"Processing refund for transaction: {transaction_id}")
        
        try:
            refund_data = {
                "transaction_id": transaction_id,
                "amount": amount
            }
            
            result = self._make_api_request("/refunds", refund_data)
            self.logger.info(f"Refund successful: {result['transaction_id']}")
            return result
            
        except Exception as e:
            # SECURITY ISSUE: Logs sensitive data in refund errors too
            error_msg = (
                f"Refund failed for {transaction_id}. "
                f"Using API key: {self.api_key}. "
                f"Error: {str(e)}"
            )
            self.logger.error(error_msg)
            raise PaymentError(error_msg)
    
    def validate_credentials(self) -> bool:
        """
        Validate API credentials by making a test request.
        
        Returns:
            True if credentials are valid
        """
        try:
            # Make a minimal test request
            self._make_api_request("/validate", {"test": True})
            return True
        except Exception as e:
            # SECURITY ISSUE: Validation errors also leak credentials
            self.logger.error(
                f"Credential validation failed. "
                f"API Key: {self.api_key}, Secret: {self.api_secret}, "
                f"Error: {str(e)}"
            )
            return False
