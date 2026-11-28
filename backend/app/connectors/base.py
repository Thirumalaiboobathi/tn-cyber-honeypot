from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

# Integration statuses (spec C / D10). "Connected" only after a live check passes.
CONNECTED, RESTRICTED, PENDING, ERROR = "Connected", "Restricted", "Pending Approval", "Error"


@dataclass
class InboundMessage:
    platform: str
    chat_id: str
    sender_id: str
    sender_handle: str
    text: str
    platform_message_id: str | None = None
    sent_at: datetime | None = None
    attachments: list = field(default_factory=list)


@dataclass
class SendResult:
    ok: bool
    platform_message_id: str | None = None
    error: str | None = None


@dataclass
class StatusResult:
    status: str
    reason: str = ""
    account_label: str = ""


class Connector(ABC):
    """Common platform interface (spec n). Agents/services never touch platform SDKs."""

    platform: str

    @abstractmethod
    async def connect(self) -> StatusResult:
        """Authenticate and run a live check."""

    @abstractmethod
    async def receive(self) -> list[InboundMessage]:
        """Fetch new inbound messages since the last call."""

    @abstractmethod
    async def send(self, chat_id: str, text: str) -> SendResult: ...

    @abstractmethod
    async def history(self, chat_id: str, limit: int = 50) -> list[InboundMessage]:
        """Authorized history retrieval; may return [] if the platform does not allow it."""

    @abstractmethod
    async def status(self) -> StatusResult:
        """Live status check (never cached as Connected)."""

    @abstractmethod
    def report_error(self) -> str | None:
        """Last platform-specific restriction/error, if any."""
