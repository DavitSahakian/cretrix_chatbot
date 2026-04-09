import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Chat(models.Model):
    """
    A conversation session between a user (authenticated) or browser session (anonymous).
    For anonymous chats: user=None, session_key is set.
    For authenticated chats: user is set, session_key=None.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="conversations",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=255, blank=True, default="")
    system_prompt = models.TextField(
        blank=True,
        default="",
        help_text="Optional system-level instruction that shapes the AI's behavior for this conversation.",
    )
    session_key = models.CharField(max_length=40, null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"[{self.user}] {self.title or self.id}"

    def get_history(self, limit: int = 50) -> list[dict]:
        """Return the last `limit` messages formatted for the OpenAI API."""
        messages = self.messages.order_by("-created_at")[:limit]
        return [
            {"role": msg.role, "content": msg.content}
            for msg in reversed(messages)
        ]


class FileAttachment(models.Model):
    """
    A file uploaded by the user to provide context to the AI.
    The extracted text is injected into the system prompt at chat time.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Chat,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    file = models.FileField(upload_to="chat_attachments/%Y/%m/")
    filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    extracted_text = models.TextField(blank=True, default="")
    is_relevant = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.filename


class Message(models.Model):
    """A single message inside a conversation."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    conversation = models.ForeignKey(
        Chat,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=16, choices=Role.choices)
    content = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.role}] {self.content[:60]}"
