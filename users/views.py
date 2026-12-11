"""Provide API views for user registration, authentication, token management, and profile retrieval."""
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from users.serializers import LoginSerializer, RegisterSerializer
from core.exceptions import APIError
from core.responses import success_response

User = get_user_model()

def set_auth_cookies(response, tokens):
    """Set access and refresh tokens as HttpOnly browser cookies.

    Args:
        response: HTTP response to which authentication cookies are added.
        tokens: Dictionary containing the access and refresh JWT tokens.

    Returns:
        Response: Updated HTTP response with authentication cookies.
    """
    
    response.set_cookie(
        key="access_token",
        value=tokens["access"],
        httponly=True,
        secure=not settings.DEBUG,
        samesite="None" if not settings.DEBUG else "Lax",
        max_age=60 * 15,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh"],
        httponly=True,
        secure=not settings.DEBUG,
        samesite="None" if not settings.DEBUG else "Lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )

    return response

def issue_tokens(user):
    """Generate access and refresh tokens for a user.

    Args:
        user: User instance for which tokens are generated.

    Returns:
        dict: Generated access and refresh tokens.
    """
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


class RegisterView(APIView):
    """Handle user registration and initial token generation.

    Allows unauthenticated users to create an account and receive
    access and refresh tokens.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Register a new user and return authentication tokens.

        Args:
            request: HTTP request containing registration data.

        Returns:
            Response: Registration details and generated authentication tokens.

        Raises:
            ValidationError: If the registration data is invalid.
        """
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        tokens = issue_tokens(user)
        response = success_response(    
            {"id": user.pk, "username": user.get_username()},
            "Registration successful",
            status.HTTP_201_CREATED,
        )

        return set_auth_cookies(response, tokens)

class LoginView(APIView):
    """Handle user authentication and token generation.

    Allows unauthenticated users to log in using their credentials
    and receive access and refresh tokens.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Authenticate a user and return authentication tokens.

        Args:
            request: HTTP request containing login credentials.

        Returns:
            Response: User details and generated authentication tokens.

        Raises:
            ValidationError: If the login data is invalid.
            APIError: If the credentials are invalid or the account is disabled.
        """
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(request, **serializer.validated_data)
        if user is None:
            raise APIError("Invalid username or password.", 401)
        if not user.is_active:
            raise APIError("This account is disabled.", 403)

        tokens = issue_tokens(user)
        response = success_response(
            {"id": user.pk, "username": user.get_username()},
            "Login successful",
        )

        return set_auth_cookies(response, tokens)


class RefreshView(APIView):
    """Handle access token renewal using the refresh token cookie.

    Validates the refresh token stored in the browser's HttpOnly cookie
    and issues a new access token. Updates the refresh cookie if token
    rotation is enabled.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate the refresh token and renew authentication cookies.

        Args:
            request: HTTP request containing the refresh token cookie.

        Returns:
            Response: Success response with updated authentication cookies.

        Raises:
            APIError: If the refresh token is missing, invalid, or expired.
        """
        raw = request.COOKIES.get("refresh_token")

        if not raw:
            raise APIError("Refresh token missing.", 400)

        serializer = TokenRefreshSerializer(data={"refresh": raw})

        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            raise APIError("Invalid or expired refresh token.", 401)

        tokens = {
            "access": serializer.validated_data["access"],
            "refresh": serializer.validated_data.get("refresh", raw),
        }

        response = success_response(message="Token refreshed")

        return set_auth_cookies(response, tokens)


class LogoutView(APIView):
    """Handle user logout by revoking the refresh token.

    Reads the refresh token from the browser's HttpOnly cookie,
    blacklists it, and clears both authentication cookies.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Revoke the refresh token and clear authentication cookies.

        Args:
            request: HTTP request containing the refresh token cookie.

        Returns:
            Response: Logout confirmation with cleared authentication cookies.
        """
        raw = request.COOKIES.get("refresh_token")

        if raw:
            try:
                RefreshToken(raw).blacklist()
            except TokenError:
                pass

        response = success_response(message="Logged out")

        response.delete_cookie("access_token", path="/", samesite="Lax")
        response.delete_cookie("refresh_token", path="/", samesite="Lax")

        return response


class MeView(APIView):
    """Provide the authenticated user's profile information."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Retrieve the authenticated user's basic profile information.

        Args:
            request: Authenticated HTTP request.

        Returns:
            Response: User ID and username.
        """
        user = request.user
        return success_response({"id": user.pk, "username": user.get_username()})