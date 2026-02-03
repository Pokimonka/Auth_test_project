from django.views.defaults import permission_denied
from rest_framework.permissions import BasePermission

from my_app.models import Content

ACTIONS = {
        'create': ['POST'],
        'delete': ['DELETE'],
        'update': ['PUT', 'PATCH'],
        'read': ['GET', 'HEAD', 'OPTIONS']
    }


class SelfPermissions(BasePermission):

    def has_permission(self, request, view):
        print("has_permission")

        roles = request.user.roles.all()
        allow_actions = []
        for role in roles:
            act = role.permissions.filter(object='self').values_list('action', flat=True)
            allow_actions.extend(act)

        methods = [method for act in allow_actions for method in ACTIONS.get(act, [])]

        if request.method in methods:
            return True

        return False

    def has_object_permission(self, request, view, obj):
        if obj.id != request.user.id:
            return False
        return True


class ObjectActionPermission(BasePermission):

    def has_permission(self, request, view):
        permission = view.required_permission

        roles = request.user.roles.all()
        print(f"permission {permission}")
        print(f"roles: {roles.values_list('role', flat=True)}")
        allow_actions = []
        for role in roles:
            act = role.permissions.filter(object=permission).values_list('action', flat=True)
            allow_actions.extend(act)
        print(f"allow_actions: {allow_actions}")
        methods = [method for act in allow_actions for method in ACTIONS.get(act, [])]
        print(f"methods: {methods}")

        if request.method in methods:
            return True

        return False
