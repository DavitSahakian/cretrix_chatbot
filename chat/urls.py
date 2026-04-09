from django.urls import path
from .views import (
    ConversationListCreateView,
    ConversationDetailView,
    FileAttachmentView,
    FileAttachmentDeleteView,
    SessionEndView,
)

urlpatterns = [
    path("session/end/", SessionEndView.as_view(), name="session-end"),
    path("conversations/", ConversationListCreateView.as_view(), name="conversation-list"),
    path("conversations/<uuid:pk>/", ConversationDetailView.as_view(), name="conversation-detail"),
    path("conversations/<uuid:conversation_pk>/attachments/", FileAttachmentView.as_view(), name="attachment-list"),
    path("conversations/<uuid:conversation_pk>/attachments/<uuid:pk>/", FileAttachmentDeleteView.as_view(), name="attachment-delete"),
]
