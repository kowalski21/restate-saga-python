"""StepResponse class for saga steps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

Output = TypeVar("Output")
CompensationData = TypeVar("CompensationData")


@dataclass
class StepResponse(Generic[Output, CompensationData]):
    """Response object for saga steps.

    Usage:
    - Success: ``StepResponse(output, compensation_data)``
    - Failure with compensation: ``StepResponse.permanent_failure(message, compensation_data)``
    """

    output: Output
    compensation_data: CompensationData
    failed: bool = False
    error_message: str | None = None

    @classmethod
    def permanent_failure(
        cls, message: str, compensation_data: CompensationData
    ) -> StepResponse:
        """Create a permanent failure response with compensation data.

        Use when a step partially completes and needs to pass information
        about what succeeded to the compensation function.
        """
        return cls(
            output=None,  # type: ignore[arg-type]
            compensation_data=compensation_data,
            failed=True,
            error_message=message,
        )
