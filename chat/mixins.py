from urllib.parse import parse_qs

from django.contrib.auth import get_user_model
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()


class ApiAuthMixin:
    """
    Apply to any APIView / GenericAPIView subclass to enforce JWT authentication.
    Override `authentication_classes` or `permission_classes` per-view when needed.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]


class WebSocketAuthMixin:
    """
    Apply to any AsyncWebsocketConsumer subclass.
    Validates a JWT access token passed as a query-string parameter:

        ws://host/ws/chat/<id>/?token=<access_token>

    Call `await self.check_auth()` at the top of `connect()`.
    Sets `self.scope["user"]` on success; closes with 4001 on failure.
    """

    async def resolve_user(self):
        """
        Try to authenticate via JWT token in query string.
        If a token is present and valid → sets scope["user"] to the real user.
        If no token is present → leave scope["user"] as-is (AnonymousUser from session).
        If a token is present but invalid → close with 4001.
        """
        token = self._get_token_from_scope()
        if not token:
            return  # anonymous — nothing to do

        user = await self._get_user_from_token(token)
        if user is None:
            await self.close(code=4001)
            return

        self.scope["user"] = user

    def _get_token_from_scope(self) -> str | None:
        query_string = self.scope.get("query_string", b"").decode()
        params = parse_qs(query_string)
        values = params.get("token")
        return values[0] if values else None

    @staticmethod
    async def _get_user_from_token(raw_token: str):
        from channels.db import database_sync_to_async

        @database_sync_to_async
        def fetch_user():
            try:
                token = AccessToken(raw_token)
                return User.objects.get(id=token["user_id"])
            except (InvalidToken, TokenError, User.DoesNotExist):
                return None

        return await fetch_user()
