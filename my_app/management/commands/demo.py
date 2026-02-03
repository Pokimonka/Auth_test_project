from django.core.management.base import BaseCommand
from django.db import connection, transaction
from rest_framework.test import APIClient

from my_app.models import User, Role


class Command(BaseCommand):
    help = "Bootstrap demo: register users, make one superuser (SQL), login, assign roles, create content."

    def handle(self, *args, **options):
        client = APIClient()

        # Регистрация пользователей (через API)
        users_data = [
            {
                "first_name": "Elena",
                "last_name": "Adminova",
                "surname": "Root",
                "email": "super@example.com",
                "password": "Password123",
                "password2": "Password123",
            },
            {
                "first_name": "Ivan",
                "last_name": "Petrov",
                "surname": "User",
                "email": "admin_candidate@example.com",
                "password": "Password123",
                "password2": "Password123",
            },
            {
                "first_name": "Anna",
                "last_name": "Sidorova",
                "surname": "User",
                "email": "moder_candidate@example.com",
                "password": "Password123",
                "password2": "Password123",
            },
            {
                "first_name": "Nikita",
                "last_name": "Simple",
                "surname": "User",
                "email": "simple1@example.com",
                "password": "Password123",
                "password2": "Password123",
            },
            {
                "first_name": "Olga",
                "last_name": "Simple",
                "surname": "User",
                "email": "simple2@example.com",
                "password": "Password123",
                "password2": "Password123",
            },
        ]

        register_url = "/api/v1/register/"
        for u in users_data:
            resp = client.post(register_url, data=u, format="json")
            if resp.status_code not in (201, 400):
                self.stdout.write(self.style.ERROR(f"REGISTER unexpected {resp.status_code}: {resp.content}"))
            else:
                self.stdout.write(self.style.SUCCESS(f"REGISTER {u['email']} -> {resp.status_code}"))

        super_user = User.objects.get(email="super@example.com")
        admin_user = User.objects.get(email="admin_candidate@example.com")
        moder_user = User.objects.get(email="moder_candidate@example.com")

        # Добавляем superuser роль одному пользователю
        super_role = Role.objects.get(role="superuser")

        m2m_table = Role.users.through._meta.db_table
        fk_fields = [f for f in Role.users.through._meta.fields if hasattr(f, "remote_field") and f.remote_field is not None]
        role_id_col = next(f.column for f in fk_fields if f.remote_field.model == Role)
        user_id_col = next(f.column for f in fk_fields if f.remote_field.model == User)

        with connection.cursor() as cursor, transaction.atomic():
            cursor.execute(
                f"""
                INSERT INTO {m2m_table} ({role_id_col}, {user_id_col})
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                [super_role.id, super_user.id],
            )

        self.stdout.write(self.style.SUCCESS(f"SQL: added role 'superuser' to {super_user.email}"))

        # Логинимся суперюзером
        login_url = "/api/v1/login/"  #
        resp = client.post(
            login_url,
            data={"email": super_user.email, "password": "Password123"},
            format="json",
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Superuser login failed: {resp.status_code} {resp.content}")

        self.stdout.write(self.style.SUCCESS("LOGIN as superuser OK (cookie set)"))

        # Выдаём роли через PUT /api/v1/user_roles/<user_id>
        def set_roles(user_id: int, roles: list[str]):
            url = f"/api/v1/user_roles/{user_id}"
            resp_ = client.put(url, data={"roles": roles}, format="json")
            if resp_.status_code not in (200, 201):
                raise RuntimeError(f"SET ROLES failed for {user_id}: {resp_.status_code} {resp_.content}")
            self.stdout.write(self.style.SUCCESS(f"ROLES for user_id={user_id}: {roles}"))

        set_roles(admin_user.id, ["user", "admin"])
        set_roles(moder_user.id, ["user", "moderator"])

        # Каждый юзер логинится и создаёт контент
        content_url = "/api/v1/content/"  #

        def login_as(email: str):
            client.cookies.clear()
            r = client.post(login_url, data={"email": email, "password": "Password123"}, format="json")
            if r.status_code != 200:
                raise RuntimeError(f"Login failed for {email}: {r.status_code} {r.content}")

        def create_content(text: str):
            r = client.post(content_url, data={"content": text}, format="json")
            if r.status_code != 201:
                raise RuntimeError(f"Create content failed: {r.status_code} {r.content}")
            return r.data

        for u in [super_user, admin_user, moder_user]:
            login_as(u.email)
            create_content(f"Hello from {u.email} #1")
            create_content(f"Hello from {u.email} #2")
            self.stdout.write(self.style.SUCCESS(f"CONTENT created for {u.email}"))

        self.stdout.write(self.style.SUCCESS("✅ Bootstrap completed."))
