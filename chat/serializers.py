from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import Chat, Message, FileAttachment
from lib.extractors import SUPPORTED_TYPES, extract_text

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True, label="Confirm password")
    email = serializers.EmailField(required=False, allow_blank=True, default="")

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username is already taken.")
        return value

    def validate(self, data):
        if data["password"] != data["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        validate_password(data["password"])
        return data

    def create(self, validated_data):
        validated_data.pop("password2")
        email = validated_data.pop("email", "")
        return User.objects.create_user(email=email, **validated_data)


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "created_at"]
        read_only_fields = fields


class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Chat
        fields = ["id", "title", "system_prompt", "is_active", "created_at", "updated_at", "messages"]
        read_only_fields = ["id", "created_at", "updated_at"]


class FileAttachmentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)

    class Meta:
        model = FileAttachment
        fields = ["id", "file", "filename", "content_type", "created_at"]
        read_only_fields = ["id", "filename", "content_type", "created_at"]

    def validate_file(self, value):
        content_type = value.content_type
        if content_type not in SUPPORTED_TYPES:
            supported = ", ".join(sorted(SUPPORTED_TYPES))
            raise serializers.ValidationError(
                f"Unsupported file type '{content_type}'. Supported: {supported}"
            )
        return value

    def create(self, validated_data):
        file = validated_data["file"]
        extracted = extract_text(file, file.content_type)
        file.seek(0)
        return FileAttachment.objects.create(
            conversation=validated_data["conversation"],
            file=file,
            filename=file.name,
            content_type=file.content_type,
            extracted_text=extracted,
        )


class ConversationListSerializer(serializers.ModelSerializer):
    """Lightweight serializer — excludes messages for list views."""

    class Meta:
        model = Chat
        fields = ["id", "title", "is_active", "created_at", "updated_at"]
        read_only_fields = fields
