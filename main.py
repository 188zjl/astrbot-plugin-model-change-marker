from typing import Any

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.provider import LLMResponse, ProviderRequest
from astrbot.api.star import Context, Star, register
from astrbot.core import sp
from astrbot.core.message.components import Plain

PLUGIN_ID = "astrbot_plugin_model_change_marker"
LAST_MODEL_KEY = f"{PLUGIN_ID}_last_model_name"
PENDING_MARKER_KEY = f"{PLUGIN_ID}_pending_marker"


@register(
    PLUGIN_ID,
    "Codex",
    "当本次回复模型相对上一次发生变化时，在回复开头追加模型首字母标记。",
    "1.0.0",
)
class ModelChangeMarkerPlugin(Star):
    def __init__(self, context: Context, config: dict[str, Any]):
        super().__init__(context)
        self.context = context
        self.config = config or {}

    def _mark_first_response(self) -> bool:
        return bool(self.config.get("mark_first_response", True))

    @staticmethod
    def _model_code(model_name: str) -> str:
        for char in (model_name or "").strip():
            if char.isalnum():
                return char.lower()
        return "?"

    @staticmethod
    def _provider_id_to_model_name(provider_id: str) -> str:
        return (provider_id or "").strip().split("/")[-1]

    def _resolve_model_name_from_response(self, response: LLMResponse) -> str:
        raw_completion = getattr(response, "raw_completion", None)
        if raw_completion is None:
            return ""

        for attr in ("model", "model_name", "model_version"):
            value = getattr(raw_completion, attr, None)
            if value:
                return str(value).strip()

        if isinstance(raw_completion, dict):
            for key in ("model", "model_name", "model_version"):
                value = raw_completion.get(key)
                if value:
                    return str(value).strip()

        return ""

    async def _resolve_model_name(
        self,
        event: AstrMessageEvent,
        response: LLMResponse,
    ) -> str:
        model_name = self._resolve_model_name_from_response(response)
        if model_name:
            return model_name

        provider_request = event.get_extra("provider_request")
        if isinstance(provider_request, ProviderRequest) and provider_request.model:
            return str(provider_request.model).strip()

        selected_provider = event.get_extra("selected_provider")
        if isinstance(selected_provider, str) and selected_provider.strip():
            return self._provider_id_to_model_name(selected_provider)

        try:
            provider_id = await self.context.get_current_chat_provider_id(
                event.unified_msg_origin
            )
        except Exception:
            return ""
        return self._provider_id_to_model_name(provider_id)

    async def _set_pending_marker(
        self,
        event: AstrMessageEvent,
        model_name: str,
    ) -> None:
        previous_model = await sp.session_get(
            event.unified_msg_origin,
            LAST_MODEL_KEY,
            None,
        )
        should_mark = previous_model != model_name and (
            previous_model is not None or self._mark_first_response()
        )
        payload = {
            "model_name": model_name,
            "marker": f"（{self._model_code(model_name)}）",
            "should_mark": should_mark,
        }
        await sp.session_put(event.unified_msg_origin, LAST_MODEL_KEY, model_name)
        await sp.session_put(event.unified_msg_origin, PENDING_MARKER_KEY, payload)

    async def _pop_pending_marker(self, event: AstrMessageEvent) -> dict[str, Any] | None:
        payload = await sp.session_get(event.unified_msg_origin, PENDING_MARKER_KEY, None)
        await sp.session_remove(event.unified_msg_origin, PENDING_MARKER_KEY)
        if isinstance(payload, dict):
            return payload
        return None

    @filter.on_llm_response()
    async def capture_model_change(
        self,
        event: AstrMessageEvent,
        response: LLMResponse,
    ) -> None:
        if response.is_chunk or response.role == "err":
            return

        try:
            model_name = await self._resolve_model_name(event, response)
            if not model_name:
                return
            await self._set_pending_marker(event, model_name)
        except Exception as exc:
            logger.warning(
                f"[{PLUGIN_ID}] 记录模型变化状态失败: {exc}",
                exc_info=True,
            )

    @filter.on_decorating_result()
    async def prepend_marker(self, event: AstrMessageEvent) -> None:
        result = event.get_result()
        if result is None or not result.chain or not result.is_model_result():
            return

        try:
            payload = await self._pop_pending_marker(event)
        except Exception as exc:
            logger.warning(
                f"[{PLUGIN_ID}] 读取模型变化状态失败: {exc}",
                exc_info=True,
            )
            return

        if not payload or not payload.get("should_mark"):
            return

        marker = str(payload.get("marker") or "").strip()
        if not marker:
            return

        for component in result.chain:
            if isinstance(component, Plain):
                component.text = marker + component.text
                return

        result.chain.insert(0, Plain(marker))
