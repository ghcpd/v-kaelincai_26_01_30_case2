"""Payment service with safe logging."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from .config import Config
from .logger import get_logger


class PaymentError(Exception):
    """Raised when payment operations fail."""


@dataclass(frozen=True)
class PaymentResult:
    reference_id: str
    status: str


class PaymentService:
    def __init__(self, config: Config, logger: Optional[logging.Logger] = None) -> None:
        self._config = config
        self._logger = logger or get_logger(
            "payment_service",
            secrets=[config.api_key, config.api_secret],
        )

    def process_payment(self, amount: float, reference_id: str, simulate_error: bool = False) -> PaymentResult:
        self._validate_credentials()
        if simulate_error:
            self._log_connection_error(reference_id, "Connection timeout")
            raise PaymentError("Payment API connection failed")

        self._logger.info("Payment processed. Reference ID: %s", reference_id)
        return PaymentResult(reference_id=reference_id, status="success")

    def refund(self, reference_id: str, simulate_error: bool = False) -> PaymentResult:
        self._validate_credentials()
        if simulate_error:
            self._log_refund_error(reference_id, "Refund service unavailable")
            raise PaymentError("Refund API connection failed")

        self._logger.info("Refund processed. Reference ID: %s", reference_id)
        return PaymentResult(reference_id=reference_id, status="refunded")

    def _validate_credentials(self) -> None:
        if not self._config.api_key or not self._config.api_secret:
            self._logger.error("Missing API credentials. Endpoint: %s", self._config.api_endpoint)
            raise PaymentError("Missing credentials")

    def _log_connection_error(self, reference_id: str, reason: str) -> None:
        self._logger.error(
            "Payment API connection failed. Endpoint: %s, Reference ID: %s, Credentials: [REDACTED], Error: %s",
            self._config.api_endpoint,
            reference_id,
            reason,
        )

    def _log_refund_error(self, reference_id: str, reason: str) -> None:
        self._logger.error(
            "Refund API connection failed. Endpoint: %s, Reference ID: %s, Credentials: [REDACTED], Error: %s",
            self._config.api_endpoint,
            reference_id,
            reason,
        )
