"""
Payment service module (hardened).
Handles payment processing with third-party payment gateway while preventing
credential leakage in logs or exceptions.
"""
from __future__ import annotations

import time
import uuid
from typing import Any, Dict, Optional

from .config import Config
from .logger import setup_logger
from .redaction import mask_secret, sanitize_dict


class PaymentError(Exception):
    """Custom exception for payment errors (message is sanitized)."""
    pass


class PaymentService:
    """
    Service for processing payments through external payment gateway.
    Implemented with secure logging and redaction.
    """

    def __init__(self, config: Config):
        self.config = config
        self.api_key = config.api_key or ""
        self.api_secret = config.api_secret or ""
        self.api_endpoint = config.api_endpoint
        # Configure logger with known secrets for redaction
        self.logger = setup_logger(__name__, known_secrets=self._known_secrets)

    @property
    def _known_secrets(self):
        return list(self.config.sensitive_values.values()) if self.config else []

    def _make_api_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulate making an API request to payment gateway.
        Raises simulated errors for testing.
        """
        # Simulate validation
        if data.get("amount", 0) < 0:
            raise ValueError("Invalid amount")

        if data.get("trigger_error"):
            raise ConnectionError("API connection failed")

        # Simulate success
        return {
            "status": "success",
            "transaction_id": f"txn_{int(time.time())}",
            "amount": data.get("amount"),
            "currency": data.get("currency", "USD"),
        }

    def _incident_id(self) -> str:
        return f"inc_{uuid.uuid4().hex[:12]}"

    def _masked_credentials_context(self) -> Dict[str, str]:
        return {
            "api_key": mask_secret(self.api_key) if self.api_key else "",
            "api_secret": mask_secret(self.api_secret) if self.api_secret else "",
        }

    def process_payment(self, amount: float, currency: str = "USD", customer_id: str = None, **kwargs) -> Dict[str, Any]:
        """
        Process a payment transaction.
        Raises PaymentError on failure with sanitized messages.
        """
        self.logger.info("Processing payment", extra={"amount": amount, "currency": currency, "customer_id": customer_id})
        incident = self._incident_id()

        try:
            payment_data = {
                "amount": amount,
                "currency": currency,
                "customer_id": customer_id,
                **kwargs,
            }
            result = self._make_api_request("/charges", payment_data)
            self.logger.info("Payment successful", extra={"transaction_id": result.get("transaction_id"), "incident": incident})
            return result

        except ValueError as e:
            safe_config = self.config.get_all(redact=True)
            masked_key = mask_secret(self.api_key) if self.api_key else ""
            msg = f"Invalid payment data: {e}. Incident: {incident}. API Key: {masked_key}"
            self.logger.error(msg, extra={"incident": incident, "config": safe_config, **self._masked_credentials_context()})
            raise PaymentError(msg) from e

        except ConnectionError as e:
            ctx = {
                "endpoint": self.api_endpoint,
                "incident": incident,
                **self._masked_credentials_context(),
            }
            masked_key = ctx.get("api_key", "")
            msg = (
                f"Failed to connect to payment API. Endpoint: {self.api_endpoint}. "
                f"API Key: {masked_key}. Incident: {incident}"
            )
            self.logger.error(msg, extra=ctx)
            raise PaymentError(msg) from e

        except Exception as e:
            ctx = {"incident": incident, **self._masked_credentials_context()}
            masked_key = ctx.get("api_key", "")
            msg = f"Unexpected error during payment processing. API Key: {masked_key}. Incident: {incident}"
            self.logger.error(msg, extra=ctx)
            raise PaymentError(msg) from e

    def refund_payment(self, transaction_id: str, amount: Optional[float] = None) -> Dict[str, Any]:
        """Refund a payment transaction.
        Logs are sanitized; no raw credentials are emitted.
        """
        incident = self._incident_id()
        self.logger.info("Processing refund", extra={"transaction_id": transaction_id, "amount": amount, "incident": incident})
        try:
            refund_data = {"transaction_id": transaction_id, "amount": amount}
            result = self._make_api_request("/refunds", refund_data)
            self.logger.info("Refund successful", extra={"transaction_id": result.get("transaction_id"), "incident": incident})
            return result
        except Exception as e:
            ctx = {"incident": incident, **self._masked_credentials_context()}
            masked_key = ctx.get("api_key", "")
            msg = f"Refund failed for transaction {transaction_id}. API Key: {masked_key}. Incident: {incident}"
            self.logger.error(msg, extra=ctx)
            raise PaymentError(msg) from e

    def validate_credentials(self) -> bool:
        """
        Validate API credentials by making a test request.
        Returns False on failure without exposing secrets in logs.
        """
        incident = self._incident_id()
        try:
            self._make_api_request("/validate", {"test": True})
            return True
        except Exception as e:
            ctx = {"incident": incident, **self._masked_credentials_context(), "error": str(e)}
            masked_key = ctx.get("api_key", "")
            msg = f"Credential validation failed. API Key: {masked_key}. Incident: {incident}"
            self.logger.error(msg, extra=ctx)
            return False


__all__ = ["PaymentService", "PaymentError"]
