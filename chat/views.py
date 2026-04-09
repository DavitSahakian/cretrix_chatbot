from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from lib.mixins import OptionalAuthMixin
from .models import Chat, FileAttachment
from .serializers import (
    ConversationSerializer,
    ConversationListSerializer,
    FileAttachmentSerializer,
    RegisterSerializer,
)


def _get_session(request):
    """Return the underlying Django session, bypassing DRF's Request wrapper."""
    return request._request.session


class ConversationListCreateView(OptionalAuthMixin, generics.ListCreateAPIView):
    """
    GET  — list chats for the current user or session.
    POST — create a chat (authenticated → tied to user, anonymous → tied to session).
    """

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ConversationSerializer
        return ConversationListSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            return Chat.objects.filter(user=user)
        session = _get_session(self.request)
        if not session.session_key:
            return Chat.objects.none()
        return Chat.objects.filter(session_key=session.session_key, user=None, is_active=True)

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_authenticated:
            serializer.save(user=user)
        else:
            session = _get_session(self.request)
            if not session.session_key:
                session.create()
            serializer.save(session_key=session.session_key)


class ConversationDetailView(OptionalAuthMixin, generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/chat/conversations/<id>/"""

    serializer_class = ConversationSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            return Chat.objects.filter(user=user)
        session = _get_session(self.request)
        if not session.session_key:
            return Chat.objects.none()
        return Chat.objects.filter(session_key=session.session_key, user=None)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class SessionEndView(OptionalAuthMixin, APIView):
    """
    POST /api/chat/session/end/
    Called by the browser's beforeunload beacon when an anonymous user closes the tab.
    Deactivates all chats tied to the current session.
    """

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return Response(status=204)
        session = _get_session(request)
        if session.session_key:
            chats = Chat.objects.filter(session_key=session.session_key, user=None)
            chats.filter(is_active=True).update(is_active=False)
            FileAttachment.objects.filter(
                conversation__in=chats, is_relevant=True
            ).update(is_relevant=False)
            session.flush()
        return Response(status=204)


class FileAttachmentView(OptionalAuthMixin, generics.ListCreateAPIView):
    """
    GET  /api/chat/conversations/<id>/attachments/ — list attachments
    POST /api/chat/conversations/<id>/attachments/ — upload a file
    """
    serializer_class = FileAttachmentSerializer

    def _get_conversation(self):
        user = self.request.user
        qs = Chat.objects.filter(pk=self.kwargs["conversation_pk"])
        if user.is_authenticated:
            qs = qs.filter(user=user)
        else:
            session = _get_session(self.request)
            qs = qs.filter(session_key=session.session_key, user=None)
        conv = qs.first()
        if not conv:
            raise NotFound("Conversation not found.")
        return conv

    def get_queryset(self):
        return FileAttachment.objects.filter(conversation=self._get_conversation())

    def perform_create(self, serializer):
        serializer.save(conversation=self._get_conversation())


class FileAttachmentDeleteView(OptionalAuthMixin, generics.DestroyAPIView):
    """DELETE /api/chat/conversations/<id>/attachments/<attachment_id>/"""
    serializer_class = FileAttachmentSerializer

    def get_object(self):
        user = self.request.user
        qs = Chat.objects.filter(pk=self.kwargs["conversation_pk"])
        if user.is_authenticated:
            qs = qs.filter(user=user)
        else:
            session = _get_session(self.request)
            qs = qs.filter(session_key=session.session_key, user=None)
        conv = qs.first()
        if not conv:
            raise NotFound("Conversation not found.")
        try:
            return FileAttachment.objects.get(pk=self.kwargs["pk"], conversation=conv)
        except FileAttachment.DoesNotExist:
            raise NotFound("Attachment not found.")


class RegisterView(OptionalAuthMixin, APIView):
    """POST /api/auth/register/ — create a new user account."""

    def post(self, request, *args, **kwargs):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Account created successfully."}, status=status.HTTP_201_CREATED)
