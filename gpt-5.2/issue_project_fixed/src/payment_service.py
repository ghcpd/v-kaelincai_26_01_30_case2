"""Payment service module (fixed).

Primary fix: prevent any API credentials from appearing in logs or exceptions.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Dict, Optional

from src.config import Config
from src.logger import setup_logger


class PaymentError(Exception):
    """Custom exception for payment errors.

    Must never include secrets.
    """


class PaymentService:
    """Service for processing payments through an external payment gateway."""

    def __init__(self, config: Config):
        self.config = config
        self.logger = setup_logger(__name__)
        self.api_key = config.api_key
        self.api_secret = config.api_secret
        self.api_endpoint = config.api_endpoint

    def _make_api_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        # Mock implementation for tests.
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

    def _incident_id(self) -> str:
        return f"inc_{uuid.uuid4().hex[:12]}"

    def process_payment(
        self,
        amount: float,
        currency: str = "USD",
        customer_id: str | None = None,
        **kwargs,
    ) -> Dict[str, Any]:
        self.logger.info("Processing payment: amount=%s, currency=%s", amount, currency)

        try:
            payment_data = {
                "amount": amount,
                "currency": currency,
                "customer_id": customer_id,
                **kwargs,
            }
            result = self._make_api_request("/charges", payment_data)
            self.logger.info("Payment successful: %s", result["transaction_id"])
            return result

        except ValueError as e:
            incident_id = self._incident_id()
            # Do not dump config; only safe context.
            self.logger.error(
                "Invalid payment data. incident_id=%s endpoint=%s error=%s",
                incident_id,
                self.api_endpoint,
                str(e),
            )
            raise PaymentError(f"Invalid payment data. incident_id={incident_id}")

        except ConnectionError as e:
            incident_id = self._incident_id()
            self.logger.error(
                "Payment API connection failed. incident_id=%s endpoint=%s error=%s",
                incident_id,
                self.api_endpoint,
                str(e),
            )
            raise PaymentError(f"Payment API connection failed. incident_id={incident_id}")

        except Exception as e:
            incident_id = self._incident_id()
            self.logger.error(
                "Unexpected error during payment processing. incident_id=%s endpoint=%s error=%s",
                incident_id,
                self.api_endpoint,
                str(e),
            )
            raise PaymentError(f"Unexpected payment error. incident_id={incident_id}")

    def refund_payment(self, transaction_id: str, amount: Optional[float] = None) -> Dict[str, Any]:
        self.logger.info("Processing refund for transaction: %s", transaction_id)

        try:
            refund_data = {"transaction_id": transaction_id, "amount": amount}
            result = self._make_api_request("/refunds", refund_data)
            self.logger.info("Refund successful: %s", result["transaction_id"])
            return result

        except Exception as e:
            incident_id = self._incident_id()
            self.logger.error(
                "Refund failed. incident_id=%s transaction_id=%s endpoint=%s error=%s",
                incident_id,
                transaction_id,
                self.api_endpoint,
                str(e),
            )
            raise PaymentError(f"Refund failed. incident_id={incident_id}")

    def validate_credentials(self) -> bool:
        try:
            self._make_api_request("/validate", {"test": True})
            return True
        except Exception as e:
            incident_id = self._incident_id()
            self.logger.error(
                "Credential validation failed. incident_id=%s endpoint=%s error=%s",
                incident_id,
                self.api_endpoint,
                str(e),
            )
            return False
