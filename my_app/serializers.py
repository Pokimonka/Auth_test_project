import secrets
from datetime import timedelta

from django.contrib.auth import password_validation
from django.core.serializers import serialize
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response

from my_app.hasher import hash_password, verify_password
from my_app.models import User, Role, UserSession, Content, Permission


class CreateUserSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(min_length=3, max_length=20)
    last_name = serializers.CharField(min_length=3, max_length=20)
    surname = serializers.CharField(min_length=3, max_length=20)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "surname", "email", "password", "password2")

    def validate_email(self, data: str):
        if User.objects.filter(email=data).exists():
            raise serializers.ValidationError({"email": "Пользователь с таким email уже зарегистрирован"})
        return data

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password2": "Пароли не совпадают"})

        password_validation.validate_password(password=data['password'])

        return data

    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password")

        user = User.objects.create(
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            surname=validated_data['surname'],
            email=validated_data['email'],
            hashed_pass=hash_password(password),
        )
        role = Role.objects.get(role='user')
        role.users.add(user)
        user.save()
        role.save()
        return user


class LoginUserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ("email", "password")

    def validate(self, data):
        user = User.objects.filter(email=data['email']).first()
        if not user:
            raise serializers.ValidationError("Неверный логин или пароль")
        if user and not user.is_active:
            raise serializers.ValidationError("Неверный логин или пароль")
        if not verify_password(data['password'], user.hashed_pass) :
            raise serializers.ValidationError("Неверный логин или пароль")

        return data

    def create(self, validate_data):
        user = User.objects.get(email=validate_data['email'])
        user_session = UserSession.objects.filter(user=user).first()
        if user_session and user_session.expires_at > timezone.now():
            return user_session

        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(days=7)
        user_session = UserSession.objects.create(
            user = user,
            session_token = token,
            expires_at = expires_at
        )
        return user_session

class MeSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("first_name", "last_name", "surname", "email", "is_active", "role")

    def get_role(self, user):
        role = user.roles.values_list('role', flat=True)
        return role


class UserUPDSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(min_length=3, max_length=20)
    last_name = serializers.CharField(min_length=3, max_length=20)
    surname = serializers.CharField(min_length=3, max_length=20)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6, required=False)
    password2 = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "surname", "email", "password", "password2")

    def validate_email(self, data: str):
        print(self.instance.id)
        if User.objects.filter(email=data).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError({"email": "Пользователь с таким email уже есть"})
        return data

    def validate(self, data):
        pass1 = data.get('password')
        pass2 = data.get('password2')

        if pass1 and not pass2:
            raise serializers.ValidationError({"password2": "Введите пароль повторно"})
        elif pass2 and not pass1:
            raise serializers.ValidationError({"password": "Введите пароль"})
        if pass1 and pass2:
            if pass1 != pass2:
                raise serializers.ValidationError({"password2": "Пароли не совпадают"})
            if len(pass1) == 0:
                print(f'len = {len(pass1)}')
                data['password'] = None
                data['password2'] = None
                return data
            password_validation.validate_password(pass1)

        return data

    def update(self, instance, validated_data):
        validated_data.pop("password2", None)
        password = validated_data.pop("password", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        if password:
            instance.hashed_pass = hash_password(password)
        instance.save()

        return instance


class ContentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Content
        fields = ['id', 'content']
        read_only_fields = ["id"]

    def create(self, validated_data):
        request = self.context["request"]
        user = request.user
        return Content.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        instance.content = validated_data.get("content", instance.content)
        instance.save(update_fields=["content"])
        return instance



class PermissionsSerializer(serializers.ModelSerializer):

    class Meta:
        model = Permission
        fields = ['object', 'action']


class PermissionDeleteSerializer(serializers.Serializer):
    object = serializers.CharField()
    action = serializers.CharField()

    def validate_action(self, value):
        if value not in ['create', 'update', 'read', 'delete']:
            raise serializers.ValidationError("Недопустимый action")
        return value


class PermissionUPDSerializer(serializers.Serializer):
    object = serializers.CharField()
    action = serializers.CharField()
    new_object = serializers.CharField(required=False)
    new_action = serializers.CharField(required=False)

    def validate(self, attrs):
        if not attrs.get("new_object") and not attrs.get("new_action"):
            raise serializers.ValidationError("Нужно передать new_object и/или new_action")
        return attrs

class UserRoleSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'roles']

    def get_roles(self, user):
        role = user.roles.values_list('role', flat=True)
        return role

class UserRoleUPDSerializer(serializers.ModelSerializer):
    roles = serializers.ListField(
        child=serializers.CharField()
    )

    class Meta:
        model = User
        fields = ['id', 'roles']

    def validate_roles(self, roles):
        existing_roles = set(Role.objects.values_list("role", flat=True))
        for r in roles:
            if r not in existing_roles:
                raise serializers.ValidationError(f"Роль {r} не существует")
        return roles


class UserRoleDELETESerializer(serializers.ModelSerializer):
    role_for_delete = serializers.CharField()

    class Meta:
        model = User
        fields = ['id', 'role_for_delete']

    def validate_role_for_delete(self, role_for_delete):
        existing_roles = set(Role.objects.values_list("role", flat=True))
        if role_for_delete not in existing_roles:
                raise serializers.ValidationError(f"Роль {role_for_delete} не существует")

        return role_for_delete
