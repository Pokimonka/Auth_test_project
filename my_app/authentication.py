from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from my_app.models import UserSession


class TokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        token = request.COOKIES.get('session_token')
        print("token")
        if not token:
            print("none")
            return None

        user_session = UserSession.objects.filter(session_token=token).first()

        if not user_session or not user_session.expires_at > timezone.now():
            raise AuthenticationFailed({"token": "Токен сессии неверный или истёк"})

        if not user_session.user.is_active:
            raise AuthenticationFailed({"user": "Профиль пользователя удален"})

        return user_session.user, None

    def authenticate_header(self, request):
        return "Token"
