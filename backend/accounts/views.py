import hashlib
import secrets
from datetime import datetime, timedelta,timezone as dt_timezone

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import render
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from .serializers import RegisterSerializer,LoginSerializer
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from datetime import datetime,timezone as dt_timezone
from .models import PasswordResetToken,TokenSession
from .serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    RefreshTokenSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
)

from rbac.utils import get_user_rbac_data
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

User = get_user_model()


def _get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _create_token_session(user, refresh_token, request):
    return TokenSession.objects.create(
        user=user,
        jti=str(refresh_token['jti']),
        expires_at=datetime.fromtimestamp(refresh_token['exp'], tz=dt_timezone.utc),
        ip_address=_get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
    )


class RegisterView(APIView):
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {'message': 'User registered successfully.', 'user': serializer.data},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        refresh = RefreshToken.for_user(user)
        _create_token_session(user, refresh, request)
        rbac_data = get_user_rbac_data(user)

        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_active': user.is_active,
                },
                **rbac_data,
            },
            status=status.HTTP_200_OK,
        )


class RefreshTokenView(APIView):

    permission_classes = [AllowAny]
    serializer_class = RefreshTokenSerializer

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_refresh = serializer.validated_data['refresh']

        try:
            old_refresh = RefreshToken(raw_refresh)
        except TokenError:
            return Response(
                {'detail': 'Invalid or expired refresh token.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        session = TokenSession.objects.select_related('user').filter(
            jti=str(old_refresh['jti'])
        ).first()

        if not session:
            return Response(
                {'detail': 'Session not found.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if session.is_revoked:
            # Replay-attack defense: revoke all active sessions for this user
            TokenSession.objects.filter(user=session.user, is_revoked=False).update(is_revoked=True)
            return Response(
                {'detail': 'Refresh token has been revoked.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if session.expires_at <= timezone.now():
            return Response(
                {'detail': 'Refresh token has expired.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not session.user.is_active:
            session.is_revoked = True
            session.save(update_fields=['is_revoked'])
            return Response(
                {'detail': 'User account is disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        with transaction.atomic():
            session.is_revoked = True
            session.save(update_fields=['is_revoked'])
            new_refresh = RefreshToken.for_user(session.user)
            _create_token_session(session.user, new_refresh, request)

        return Response(
            {
                'access': str(new_refresh.access_token),
                'refresh': str(new_refresh),
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):

    serializer_class = RefreshTokenSerializer

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_refresh = serializer.validated_data['refresh']

        try:
            token = RefreshToken(raw_refresh)
        except TokenError:
            return Response(
                {'detail': 'Invalid refresh token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        updated = TokenSession.objects.filter(
            jti=str(token['jti']),
            user=request.user,
            is_revoked=False,
        ).update(is_revoked=True)

        if not updated:
            return Response(
                {'detail': 'Session not found or already logged out.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)

@extend_schema(responses={200: OpenApiTypes.OBJECT})
class MeView(APIView):
    def get(self, request):
        user = request.user
        rbac_data = get_user_rbac_data(user)
        return Response(
            {
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_active': user.is_active,
                },
                **rbac_data,
            },
            status=status.HTTP_200_OK,
        )


class ChangePasswordView(APIView):

    serializer_class = ChangePasswordSerializer

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])

        # Force re-login on other devices by revoking active refresh sessions
        TokenSession.objects.filter(user=user, is_revoked=False).update(is_revoked=True)

        return Response({'message': 'Password changed successfully.'}, status=status.HTTP_200_OK)


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ForgotPasswordSerializer

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']

        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            raw_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

            PasswordResetToken.objects.filter(user=user, is_used=False).update(is_used=True)
            PasswordResetToken.objects.create(
                user=user,
                token_hash=token_hash,
                expires_at=timezone.now() + timedelta(minutes=30),
            )

            reset_url = f"http://localhost:5173/reset-password?token={raw_token}"
            send_mail(
                subject='Password Reset Request',
                message=f'Use this token/link to reset your password (expires in 30 mins):\n{reset_url}\nToken: {raw_token}',
                from_email='noreply@triwinz.local',
                recipient_list=[user.email],
            )

        return Response(
            {'message': 'If an active account exists for this email, password reset instructions have been sent.'},
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ResetPasswordSerializer

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raw_token = serializer.validated_data['token']
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        reset_obj = PasswordResetToken.objects.select_related('user').filter(
            token_hash=token_hash,
            is_used=False,
        ).first()

        if not reset_obj or reset_obj.expires_at <= timezone.now():
            return Response(
                {'detail': 'Invalid or expired reset token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = reset_obj.user
        if not user.is_active:
            return Response(
                {'detail': 'User account is disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        with transaction.atomic():
            user.set_password(serializer.validated_data['new_password'])
            user.save(update_fields=['password'])
            reset_obj.is_used = True
            reset_obj.save(update_fields=['is_used'])
            TokenSession.objects.filter(user=user, is_revoked=False).update(is_revoked=True)

        return Response({'message': 'Password reset successfully.'}, status=status.HTTP_200_OK)