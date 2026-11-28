from datetime import UTC, datetime

import httpx

from .base import CONNECTED, ERROR, PENDING, Connector, InboundMessage, SendResult, StatusResult


def parse_update(u: dict) -> InboundMessage | None:
    m = u.get("message")
    if not m or "chat" not in m:
        return None
    frm = m.get("from", {})
    atts = [k for k in ("photo", "document", "video", "voice", "audio") if k in m]
    return InboundMessage(
        platform="telegram",
        chat_id=str(m["chat"]["id"]),
        sender_id=str(frm.get("id", "")),
        sender_handle=(frm.get("username") or "").lower(),
        text=m.get("text") or m.get("caption") or "",
        platform_message_id=str(m.get("message_id")),
        sent_at=datetime.fromtimestamp(m["date"], UTC) if "date" in m else None,
        attachments=[{"type": a} for a in atts],
    )


class TelegramConnector(Connector):
    platform = "telegram"

    def __init__(self, token: str):
        self._token = token
        self._offset = 0
        self._last_error: str | None = None
        self._http = httpx.AsyncClient(timeout=40)

    def _url(self, method: str) -> str:
        return f"https://api.telegram.org/bot{self._token}/{method}"

    async def _call(self, method: str, **params) -> dict:
        try:
            r = await self._http.post(self._url(method), json=params)
            data = r.json()
        except Exception as e:  # never include URL (contains token)
            self._last_error = f"network error: {type(e).__name__}"
            raise RuntimeError(self._last_error)
        if not data.get("ok"):
            self._last_error = f"telegram api: {data.get('description', 'unknown error')}"
            raise RuntimeError(self._last_error)
        self._last_error = None
        return data["result"]

    async def connect(self) -> StatusResult:
        return await self.status()

    async def status(self) -> StatusResult:
        if not self._token:
            return StatusResult(PENDING, "TELEGRAM_BOT_TOKEN not configured")
        try:
            me = await self._call("getMe")
        except RuntimeError as e:
            return StatusResult(ERROR, str(e))
        return StatusResult(CONNECTED, "", f"@{me.get('username', '')}")

    async def receive(self) -> list[InboundMessage]:
        updates = await self._call("getUpdates", offset=self._offset, timeout=25,
                                   allowed_updates=["message"])
        out = []
        for u in updates:
            self._offset = max(self._offset, u["update_id"] + 1)
            msg = parse_update(u)
            if msg:
                out.append(msg)
        return out

    async def send(self, chat_id: str, text: str) -> SendResult:
        try:
            r = await self._call("sendMessage", chat_id=chat_id, text=text)
        except RuntimeError as e:
            return SendResult(False, error=str(e))
        return SendResult(True, platform_message_id=str(r["message_id"]))

    async def history(self, chat_id: str, limit: int = 50) -> list[InboundMessage]:
        return []  # Bot API provides no history retrieval; DB is the record.

    def report_error(self) -> str | None:
        return self._last_error
