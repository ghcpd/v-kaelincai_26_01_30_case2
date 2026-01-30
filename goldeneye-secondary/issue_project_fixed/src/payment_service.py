"""
Secure payment service module (fixed version).

Remediations:
- Never log API keys/secrets (full or partial)
- Redact sensitive values via logging filter
- Provide opaque reference IDs for troubleshooting
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Dict, Optional

from src.config import Config
from src.logger import setup_logger
from src.security import collect_secrets_from_config, redact_dict


class PaymentError(Exception):
    """Custom exception for payment errors (non-sensitive)."""

    def __init__(self, message: str, reference_id: Optional[str] = None):
        # Ensure no secrets inside message
        super().__init__(message)
        self.reference_id = reference_id

    def __str__(self) -> str:  # pragma: no cover (simple)
        base = super().__str__()
        return f"{base} (ref={self.reference_id})" if self.reference_id else base


class PaymentService:
    """Service for processing payments through external payment gateway."""

    def __init__(self, config: Config):
        self.config = config
        self._api_key = config.api_key
        self._api_secret = config.api_secret
        self.api_endpoint = config.api_endpoint
        self.logger = setup_logger(__name__, secrets=collect_secrets_from_config(config))

    @property
    def api_key(self) -> Optional[str]:
        # Exposed for tests and internal use; do not log directly
        return self._api_key

    @property
    def api_secret(self) -> Optional[str]:
        return self._api_secret

    def _make_api_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        # Simulate API call (mock implementation)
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

    @staticmethod
    def _new_reference_id() -> str:
        return f"ref_{uuid.uuid4().hex[:12]}"

    def process_payment(
        self,
        amount: float,
        currency: str = "USD",
        customer_id: Optional[str] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        self.logger.info("Processing payment", extra={"context": {"currency": currency}})
        ref = self._new_reference_id()
        try:
            payment_data = {"amount": amount, "currency": currency, "customer_id": customer_id, **kwargs}
            result = self._make_api_request("/charges", payment_data)
            self.logger.info(f"Payment successful: {result['transaction_id']} (ref={ref})")
            return result
        except ValueError as e:
            # Log only non-sensitive config fields
            safe_config = redact_dict(self.config.get_all())
            msg = "Invalid payment data"
            self.logger.error(f"{msg}. ref={ref}", extra={"context": safe_config})
            raise PaymentError(msg, reference_id=ref) from e
        except ConnectionError as e:
            msg = "Payment API connection failed"
            self.logger.error(
                f"{msg}. Endpoint={self.api_endpoint} ref={ref}. Error={e}",
            )
            raise PaymentError(msg, reference_id=ref) from e
        except Exception as e:
            msg = "Unexpected error during payment processing"
            self.logger.error(f"{msg}. ref={ref}. Error={e}")
            raise PaymentError(msg, reference_id=ref) from e

    def refund_payment(self, transaction_id: str, amount: Optional[float] = None) -> Dict[str, Any]:
        ref = self._new_reference_id()
        self.logger.info(f"Processing refund for transaction: {transaction_id} (ref={ref})")
        try:
            refund_data = {"transaction_id": transaction_id, "amount": amount}
            result = self._make_api_request("/refunds", refund_data)
            self.logger.info(f"Refund successful: {result['transaction_id']} (ref={ref})")
            return result
        except Exception as e:
            msg = f"Refund failed for {transaction_id}"
            self.logger.error(f"{msg}. ref={ref}. Error={e}")
            raise PaymentError(msg, reference_id=ref) from e

    def validate_credentials(self) -> bool:
        """Validate API credentials by making a test request."""
        ref = self._new_reference_id()
        try:
            self._make_api_request("/validate", {"test": True})
            return True
        except Exception as e:
            # Do not log credentials; just context
            self.logger.error(f"Credential validation failed. ref={ref}. Error={e}")
            return False
