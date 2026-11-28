from ..config import settings
from .base import Connector
from .telegram import TelegramConnector

FACTORIES = {
    "telegram": lambda: TelegramConnector(settings.telegram_bot_token),
}

_instances: dict[str, Connector] = {}


def get_connector(platform: str) -> Connector:
    if platform not in _instances:
        if platform not in FACTORIES:
            raise KeyError(f"unsupported platform: {platform}")
        _instances[platform] = FACTORIES[platform]()
    return _instances[platform]


def supported() -> list[str]:
    return list(FACTORIES)
