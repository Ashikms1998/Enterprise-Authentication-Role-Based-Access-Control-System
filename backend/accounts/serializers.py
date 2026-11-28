from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password as django_validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rbac.models import Role, UserRole

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'password']
        extra_kwargs = {'password': {'write_only': True}}

    def validate_password(self, value):
        django_validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        customer_role = Role.objects.get(code='customer')
        UserRole.objects.create(user=user, role=customer_role)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        user = User.objects.filter(email__iexact=email).first()
        if not user or not user.check_password(password):
            raise serializers.ValidationError('Invalid email or password.')

        if not user.is_active:
            raise AuthenticationFailed('Your account is disabled. Please contact an administrator.')

        attrs['user'] = user
        return attrs



class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate_new_password(self, value):
        user = self.context['request'].user
        django_validate_password(value, user=user)
        return value


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        django_validate_password(value)
        return value


class UserManagementSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    role_ids = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'is_active',
            'is_superuser',
            'created_at',
            'updated_at',
            'roles',
            'role_ids',
        ]
        read_only_fields = ['id', 'is_superuser', 'created_at', 'updated_at']

    def get_roles(self, obj) -> list[dict]:
        return [
            {'id': ur.role.id, 'code': ur.role.code, 'name': ur.role.name}
            for ur in obj.user_roles.all()
        ]

    def get_role_ids(self, obj) -> list[int]:
        return [ur.role_id for ur in obj.user_roles.all()]


class AdminCreateUserSerializer(serializers.ModelSerializer):
    role_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        default=list,
        write_only=True,
    )

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'password', 'is_active', 'role_ids']
        extra_kwargs = {'password': {'write_only': True}}

    def validate_password(self, value):
        django_validate_password(value)
        return value

    def validate_role_ids(self, role_ids):
        unique_ids = list(set(role_ids))
        roles = list(Role.objects.filter(id__in=unique_ids, is_active=True))
        if len(roles) != len(unique_ids):
            raise serializers.ValidationError('One or more role_ids are invalid or inactive.')
        return roles

    @transaction.atomic
    def create(self, validated_data):
        roles = validated_data.pop('role_ids', [])
        request = self.context.get('request')
        user = User.objects.create_user(**validated_data)

        if not roles:
            default_role = Role.objects.filter(code='customer', is_active=True).first()
            if default_role:
                roles = [default_role]

        assigned_by = request.user if request and request.user.is_authenticated else None
        UserRole.objects.bulk_create(
            [UserRole(user=user, role=role, assigned_by=assigned_by) for role in roles]
        )
        return user


class AssignUserRolesSerializer(serializers.Serializer):
    role_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=True,
    )
