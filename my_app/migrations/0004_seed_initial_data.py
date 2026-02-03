from django.db import migrations

def seed_data(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:


        # ---- ROLES ----
        cursor.execute("""
        INSERT INTO my_app_role (id, role) VALUES
            (1, 'user'),
            (2, 'admin'),
            (3, 'moderator'),
            (4, 'superuser');
        """)

        # ---- PERMISSIONS ----
        cursor.execute("""
        INSERT INTO my_app_permission (id, object, action) VALUES
        

            (1, 'self',	'create'),
            (2, 'self', 'read'),
            (3, 'self', 'update'),
            (4, 'self', 'delete'),
            
            (5, 'permissions', 'create'),
            (6, 'permissions', 'read'),
            (7, 'permissions', 'update'),
            (8, 'permissions', 'delete'),
            
            (9, 'role_permissions', 'create'),
            (10, 'role_permissions', 'read'),
            (11, 'role_permissions', 'update'),
            (12, 'role_permissions', 'delete'),
            
            (13, 'users', 'create'),
            (14, 'users', 'read'),
            (15, 'users', 'update'),
            (16, 'users', 'delete'),
            
            (17, 'user_roles', 'create'),
            (18, 'user_roles', 'read'),
            (19, 'user_roles', 'update'),
            (20, 'user_roles', 'delete'),
            
            (21, 'user_content', 'create'),
            (22, 'user_content', 'read'),
            (23, 'user_content', 'update'),
            (24, 'user_content', 'delete'),
            
            (25, 'self_content', 'create'),
            (26, 'self_content', 'read'),
            (27, 'self_content', 'update'),
            (28, 'self_content', 'delete');
        """)

        # ---- ROLE ↔ PERMISSION (M2M) ----
        cursor.execute("""
        INSERT INTO my_app_permission_roles (permission_id, role_id) VALUES
            (2, 1),
            (3, 1),
            (4, 1),
            (25, 1),
            (26, 1),
            (27, 1),
            (28, 1),
            (22, 1),
            (2, 2),
            (3, 2),
            (4, 2),
            (25, 2),
            (26, 2),
            (27, 2),
            (28, 2),
            (24, 2),
            (22, 2),
            (14, 2),
            (15, 2),
            (16, 2),
            (17, 2),
            (18, 2),
            (19, 2),
            (20, 2),
            (2, 3),
            (3, 3),
            (4, 3),
            (14, 3),
            (24, 3),
            (23, 3),
            (2, 4),
            (3, 4),
            (4, 4),
            (13, 4),
            (14, 4),
            (15, 4),
            (16, 4),
            (9, 4),
            (10, 4),
            (11, 4),
            (12, 4),
            (17, 4),
            (18, 4),
            (19, 4),
            (20, 4),
            (5, 4),
            (6, 4),
            (7, 4),
            (8, 4),
            (22, 4),
            (24, 4);
        """)

class Migration(migrations.Migration):

    dependencies = [
        ("my_app", "0005_initial"),
    ]

    operations = [
        migrations.RunPython(seed_data),
    ]
