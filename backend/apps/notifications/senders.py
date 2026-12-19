import logging

from django.conf import settings

logger = logging.getLogger(__name__)


class MessageSender:
    def send(self, to: str, body: str) -> None:
        raise NotImplementedError("Subclasses must implement send().")


class ConsoleSender(MessageSender):
    def send(self, to: str, body: str) -> None:
        logger.info("Sending message to %s: %s", to, body)


# TODO(core): OpenWASender and MetaCloudSender
def get_sender() -> MessageSender:
    provider = settings.WHATSAPP_PROVIDER
    if provider == "console":
        return ConsoleSender()
    raise NotImplementedError(f"Unsupported WHATSAPP_PROVIDER: {provider}")
