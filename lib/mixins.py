from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication


class OptionalAuthMixin:
    """
    Allows both authenticated and anonymous users.
    JWT token is validated if present so request.user is set correctly,
    but no authentication is required to access the view.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = []
