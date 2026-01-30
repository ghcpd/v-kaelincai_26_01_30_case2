"""
Payment service module.
Secure handling to avoid logging sensitive credentials.
"""

import time
from typing import Dict, Any, Optional
from .config import Config
from .logger import setup_logger
from .security import redact_value


class PaymentError(Exception):
    """Custom exception for payment errors (no sensitive data)."""
    pass


class PaymentService:
    def __init__(self, config: Config):
        self.config = config
        self.logger = setup_logger(__name__)
        self.api_key = config.api_key
        self.api_secret = config.api_secret
        self.api_endpoint = config.api_endpoint

    def _make_api_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        if data.get("amount", 0) < 0:
            raise ValueError("Invalid amount")
        if data.get("trigger_error"):
            raise ConnectionError("API connection failed")
        return {
            "status": "success",
            "transaction_id": f"txn_{int(time.time())}",
            "amount": data.get("amount"),
            "currency": data.get("currency", "USD"),
        }

    def _reference_id(self) -> str:
        return f"ref_{int(time.time() * 1000)}"

    def _masked_credentials_context(self) -> Dict[str, Any]:
        return {
            "api_key": redact_value(self.api_key) if self.api_key else None,
            "api_secret": redact_value(self.api_secret) if self.api_secret else None,
        }

    def process_payment(self, amount: float, currency: str = "USD", customer_id: str = None, **kwargs) -> Dict[str, Any]:
        self.logger.info(f"Processing payment: amount={amount}, currency={currency}")
        ref_id = self._reference_id()
        try:
            payment_data = {
                "amount": amount,
                "currency": currency,
                "customer_id": customer_id,
                **kwargs,
            }
            result = self._make_api_request("/charges", payment_data)
            self.logger.info(f"Payment successful: {result['transaction_id']}")
            return result
        except ValueError as e:
            safe_config = self.config.get_all(redact=True)
            msg = f"Invalid payment data. ref={ref_id}. Error={e}. Config={safe_config}"
            self.logger.error(msg)
            raise PaymentError(f"Invalid payment data. ref={ref_id}") from e
        except ConnectionError as e:
            msg = (
                f"Payment API connection failed. ref={ref_id}. "
                f"Endpoint={self.api_endpoint}. Error={str(e)}"
            )
            self.logger.error(msg, extra=self._masked_credentials_context())
            raise PaymentError(f"Payment API connection failed. ref={ref_id}") from e
        except Exception as e:
            msg = f"Unexpected error during payment processing. ref={ref_id}. Error={str(e)}"
            self.logger.error(msg, extra=self._masked_credentials_context())
            raise PaymentError(f"Payment processing failed. ref={ref_id}") from e

    def refund_payment(self, transaction_id: str, amount: Optional[float] = None) -> Dict[str, Any]:
        ref_id = self._reference_id()
        self.logger.info(f"Processing refund for transaction: {transaction_id}")
        try:
            refund_data = {"transaction_id": transaction_id, "amount": amount}
            result = self._make_api_request("/refunds", refund_data)
            self.logger.info(f"Refund successful: {result['transaction_id']}")
            return result
        except Exception as e:
            msg = f"Refund failed. ref={ref_id}. Transaction={transaction_id}. Error={str(e)}"
            self.logger.error(msg, extra=self._masked_credentials_context())
            raise PaymentError(f"Refund failed. ref={ref_id}") from e

    def validate_credentials(self) -> bool:
        ref_id = self._reference_id()
        try:
            self._make_api_request("/validate", {"test": True})
            return True
        except Exception as e:
            msg = f"Credential validation failed. ref={ref_id}. Error={str(e)}"
            self.logger.error(msg, extra=self._masked_credentials_context())
            return False
