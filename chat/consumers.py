import json
from openai import AsyncOpenAI
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.conf import settings

from .mixins import WebSocketAuthMixin
from .models import Chat, Message


class ChatConsumer(WebSocketAuthMixin, AsyncWebsocketConsumer):
    """
    WebSocket consumer that streams AI responses token-by-token.

    Both authenticated and anonymous users use: ws/chat/<uuid:conversation_id>/
    - Authenticated: conversation looked up by user FK
    - Anonymous:     conversation looked up by session_key (scoped to browser session)
    """

    async def connect(self):
        conversation_id = self.scope["url_route"]["kwargs"].get("conversation_id")
        if not conversation_id:
            await self.close(code=4004)
            return

        await self.resolve_user()  # validate JWT token if present in query string
        user = self.scope["user"]
        self.is_anonymous = not user.is_authenticated

        if self.is_anonymous:
            session = self.scope.get("session")
            # Access _session_key directly to avoid triggering session.create(),
            # which would generate a brand-new key that won't match any stored conversation.
            session_key = getattr(session, "_session_key", None)
            self.conversation = await self._get_anon_conversation(conversation_id, session_key)
        else:
            self.conversation = await self._get_user_conversation(conversation_id, user)

        if self.conversation is None:
            await self.close(code=4004)
            return

        await self.accept()

    async def disconnect(self, close_code):
        pass

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send(json.dumps({"type": "error", "message": "Invalid JSON."}))
            return

        user_content = data.get("message", "").strip()
        if not user_content:
            return

        try:
            await self._save_message(Message.Role.USER, user_content)
            history = await self._get_history()
            system = self.conversation.system_prompt or "You are a helpful assistant."
            attachment_context = await self._get_attachment_context()
            if attachment_context:
                system = f"{system}\n\n--- Context from uploaded files ---\n\n{attachment_context}"
            await self._stream_ai_response(history, system)
        except Exception as exc:
            await self.send(json.dumps({"type": "error", "message": str(exc)}))

    async def _stream_ai_response(self, history: list[dict], system: str):
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        model_name = "gpt-4o"
        messages = [{"role": "system", "content": system}, *history]

        full_reply = []

        stream = await client.chat.completions.create(
            model=model_name,
            messages=messages,
            stream=True,
            stream_options={"include_usage": True},
        )

        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                full_reply.append(delta)
                await self.send(json.dumps({"type": "stream", "delta": delta}))

        reply_text = "".join(full_reply)
        await self._save_message(Message.Role.ASSISTANT, reply_text)
        await self.send(json.dumps({"type": "done", "message": reply_text}))

    @database_sync_to_async
    def _get_user_conversation(self, conversation_id, user):
        try:
            return Chat.objects.get(id=conversation_id, user=user, is_active=True)
        except Chat.DoesNotExist:
            return None

    @database_sync_to_async
    def _get_anon_conversation(self, conversation_id, session_key):
        if not session_key:
            return None
        try:
            return Chat.objects.get(id=conversation_id, session_key=session_key, user=None, is_active=True)
        except Chat.DoesNotExist:
            return None

    @database_sync_to_async
    def _get_history(self):
        return self.conversation.get_history()

    @database_sync_to_async
    def _save_message(self, role, content):
        Message.objects.create(conversation=self.conversation, role=role, content=content)
        self.conversation.save(update_fields=["updated_at"])

    @database_sync_to_async
    def _get_attachment_context(self) -> str:
        from .models import FileAttachment
        attachments = FileAttachment.objects.filter(
            conversation=self.conversation,
            is_relevant=True,
        ).exclude(extracted_text="")
        parts = []
        for att in attachments:
            parts.append(f"[File: {att.filename}]\n{att.extracted_text}")
        return "\n\n".join(parts)

