from django.contrib import admin
from .models import Chat, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ["id", "role", "content", "created_at"]
    can_delete = False


@admin.register(Chat)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "title", "is_active", "created_at", "updated_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["user__username", "title"]
    inlines = [MessageInline]
    readonly_fields = ["id", "created_at", "updated_at"]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ["id", "conversation", "role", "created_at"]
    list_filter = ["role"]
    search_fields = ["content", "conversation__id"]
    readonly_fields = ["id", "created_at"]
