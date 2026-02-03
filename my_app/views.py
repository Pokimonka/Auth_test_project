from importlib.resources import contents

from django.core.serializers import serialize
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status, generics
from rest_framework.response import Response
from rest_framework.status import HTTP_204_NO_CONTENT, HTTP_400_BAD_REQUEST, HTTP_403_FORBIDDEN, HTTP_200_OK, \
    HTTP_405_METHOD_NOT_ALLOWED
from rest_framework.views import APIView

from .authentication import TokenAuthentication
from .models import UserSession, Content, User, Role, Permission
from .permissions import SelfPermissions, ObjectActionPermission
from .serializers import (LoginUserSerializer, MeSerializer,
                          CreateUserSerializer, UserUPDSerializer,
                          ContentSerializer, UserRoleSerializer, UserRoleUPDSerializer, UserRoleDELETESerializer,
                          PermissionsSerializer, PermissionDeleteSerializer, PermissionUPDSerializer)


class RegisterAPIView(APIView):

    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(MeSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginAPIView(APIView):
    def post(self, request):
        serializer = LoginUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_session = serializer.save()
        response = Response({"detail": "Успешный вход в систему"}, status=status.HTTP_200_OK)
        response.set_cookie(
            key="session_token",
            value=user_session.session_token,
            httponly=True,
            max_age=7 * 24 * 60 * 60,
            secure=False,
            samesite="lax"
        )
        return response

class LogoutAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    def post(self, request):
        print(request.user)
        session = UserSession.objects.filter(user=request.user).first()
        if session:
            session.delete()
        response = Response({"detail": "Успешный выход из системы"}, status=status.HTTP_200_OK)
        response.delete_cookie(
            key="session_token",
        )
        return response


class MeAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    def get(self, request):
        serializer = MeSerializer(request.user)
        return Response(serializer.data)


class SelfAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [SelfPermissions]

    def get(self, request):
        self.check_object_permissions(request, request.user)
        return Response(MeSerializer(request.user).data)

    def delete(self, request):
        self.check_object_permissions(request, request.user)
        request.user.is_active = False
        request.user.save()
        session = UserSession.objects.filter(user=request.user).first()
        if session:
            session.delete()
        response = Response({"detail": "Успешное удаление пользователя"}, status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie(
            key="session_token",
        )
        return response

    def put(self, request):
        self.check_object_permissions(request, request.user)
        serializer = UserUPDSerializer(data=request.data, instance=request.user, partial=False)
        serializer.is_valid(raise_exception=True)
        updated_user = serializer.save()
        return Response(MeSerializer(updated_user).data)

    def patch(self, request):
        self.check_object_permissions(request, request.user)
        serializer = UserUPDSerializer(data=request.data, instance=request.user, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_user = serializer.save()
        return Response(MeSerializer(updated_user).data)

    def post(self, request):
        self.check_object_permissions(request, request.user)
        return None



class PermissionsAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [ObjectActionPermission]
    required_permission = "permissions"

    def get(self, request):
        perms = Permission.objects.all().order_by("object", "action")
        return Response(PermissionsSerializer(perms, many=True).data, status=status.HTTP_200_OK)

    def delete(self, request):
        serializer = PermissionDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        perm = get_object_or_404(
            Permission,
            object=serializer.validated_data["object"],
            action=serializer.validated_data["action"]
        )
        perm.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def put(self, request):
        serializer = PermissionUPDSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        perm = get_object_or_404(
            Permission,
            object=serializer.validated_data["object"],
            action=serializer.validated_data["action"]
        )

        new_object = serializer.validated_data.get("new_object")
        new_action = serializer.validated_data.get("new_action")

        if new_object is not None:
            perm.object = new_object
        if new_action is not None:
            perm.action = new_action

        try:
            perm.save()
        except IntegrityError:
            return Response(
                {"detail": "Нельзя обновить: новая связка object+action уже существует"},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(PermissionsSerializer(perm).data, status=status.HTTP_200_OK)

    def patch(self, request):
        return self.put(request)

    def post(self, request):
        serializer = PermissionsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            perm = Permission.objects.create(**serializer.validated_data)
        except IntegrityError:
            return Response(
                {"detail": "Такая связка object+action уже существует"},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(PermissionsSerializer(perm).data, status=status.HTTP_201_CREATED)


class UserRoleAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [ObjectActionPermission]
    required_permission = "user_roles"

    def get(self, request, user_id=None):
        if user_id:
            user_roles =  User.objects.filter(id=user_id)
        else:
            user_roles = User.objects.all()
        serializer = UserRoleSerializer(user_roles, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, user_id):
        serializer = UserRoleDELETESerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = User.objects.get(id=user_id)
        role = Role.objects.get(role=serializer.validated_data["role_for_delete"])
        print(role)
        if 'admin' in request.user.roles.values_list('role', flat=True):
            if ('superuser' == serializer.validated_data["role_for_delete"]
                    or 'superuser' in user.roles.values_list('role', flat=True)):
                return Response(
                    {"detail": "Админ не может удалить/изменить роли у Superuser"},
                    status=HTTP_403_FORBIDDEN
                )
        if role not in user.roles.all():
            return Response(
                {"detail": "У юзера и так нет этой роли"},
                status=HTTP_403_FORBIDDEN
            )
        user.roles.remove(role)
        return Response(
            {"detail": f"У пользователя {user} роли {', '.join(list(user.roles.values_list('role', flat=True)))}"},
            status=HTTP_204_NO_CONTENT)

    def put(self, request, user_id):
        return self.upd_roles(request, user_id)

    def patch(self, request, user_id):
        return self.upd_roles(request, user_id)

    def upd_roles(self, request, user_id):
        print(request.method)
        serializer = UserRoleUPDSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = User.objects.get(id=user_id)
        roles = Role.objects.filter(role__in=serializer.validated_data["roles"])
        print(roles)
        if 'admin' in request.user.roles.values_list('role', flat=True):
            if ('superuser' in serializer.validated_data["roles"]
                    or 'superuser' in user.roles.values_list('role', flat=True)):
                return Response(
                    {"detail": "Админ не может удалить/изменить роли у Superuser"},
                    status=HTTP_403_FORBIDDEN
                )
        if len(roles) > 0:
            user.roles.set(roles)
        else:
            return Response(
                {"detail": "нельзя оставить пользователя без ролей"},
                status=HTTP_400_BAD_REQUEST
            )
        return Response(
                {"detail": f"У пользователя {user} роли {', '.join(list(user.roles.values_list('role', flat=True)))}"},
                status=HTTP_200_OK)


class ContentAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [ObjectActionPermission]
    required_permission = "self_content"


    def get_permission_object(self, request, obj):
        if obj.user.id == request.user.id:
            print(f"obj.user_id {obj.user.id}")
            print(f"request.user.id {request.user.id}")
            return "self_content"
        return "user_content"


    def get(self, request, id):
        content = Content.objects.filter(id=id).first()
        if not content:
            return Response({'detail': "Такого поста нет"}, status=status.HTTP_404_NOT_FOUND)
        self.required_permission = self.get_permission_object(request, content)
        self.check_permissions(request)

        serializer = ContentSerializer(content)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, id):
        content = Content.objects.filter(id=id).first()
        if not content:
            return Response({'detail': "Такого поста нет"}, status=status.HTTP_404_NOT_FOUND)
        self.required_permission = self.get_permission_object(request, content)
        self.check_permissions(request)

        serializer = ContentSerializer(
            instance=content,
            data=request.data,
            partial=False
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(ContentSerializer(updated).data, status=status.HTTP_200_OK)

    def patch(self, request, id):
        content = Content.objects.filter(id=id).first()
        if not content:
            return Response({'detail': "Такого поста нет"}, status=status.HTTP_404_NOT_FOUND)
        self.required_permission = self.get_permission_object(request, content)
        self.check_permissions(request)

        serializer = ContentSerializer(
            instance=content,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(ContentSerializer(updated).data, status=status.HTTP_200_OK)

    def delete(self, request, id):
        content = Content.objects.filter(id=id).first()
        if not content:
            return Response({'detail': "Такого поста нет"}, status=status.HTTP_404_NOT_FOUND)
        self.required_permission = self.get_permission_object(request, content)
        self.check_permissions(request)

        content.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def post(self, request, id=None):
        self.required_permission = "self_content"
        self.check_permissions(request)

        serializer = ContentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        content = serializer.save()
        return Response(ContentSerializer(content).data, status=status.HTTP_201_CREATED)


class ContentListAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [ObjectActionPermission]
    required_permission = "user_content"

    def get(self, request, user_id = None):
        if user_id:
            contents = Content.objects.filter(user=user_id)
        else:
            contents = Content.objects.all()
        serializer = ContentSerializer(contents, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request):
        return Response({"detail": "okdelete"}, status=status.HTTP_200_OK)

    def put(self, request):
        return Response({"detail": "okput"}, status=status.HTTP_200_OK)

    def patch(self, request):
        return Response({"detail": "okpatch"}, status=status.HTTP_200_OK)

    def post(self, request):
        return Response({"detail": "okpost"}, status=status.HTTP_200_OK)