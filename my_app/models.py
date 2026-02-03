from django.db import models

# Create your models here.
class User(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    surname = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    hashed_pass = models.BinaryField(max_length=256)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Full_name: {self.last_name} {self.first_name} {self.surname}, email: {self.email}"


class Role(models.Model):
    role = models.CharField(max_length=50, unique=True)
    users = models.ManyToManyField('User', related_name='roles')


class Permission(models.Model):
    '''
    object - объект над которым можно производить действия: users, self_user и т.д.
    action - действие create, read, delete, update
    users:create - можно создавать пользователей(скорее всего это суперюзер)
    self_user:delete - пользователь может удалить себя же, других нельзя


    admin:
    self:delete/update/read
    users:delete/update/read
    user_roles:create/delete/update/read
    permissions:read
    users_content:delete/read

    superuser:
    self:delete/update/read
    users:create/delete/update/read
    role_permissions:create/delete/update/read
    user_roles:create/delete/update/read
    permissions:create/delete/update/read
    users_content:delete/read

    user:
     self:delete/update/read
     self_content:create/update/delete/read

    moderator:
      self:delete/update/read
      users:read
      users_content:delete/read

    '''
    object = models.CharField(max_length=256)
    action = models.CharField(max_length=256)
    roles = models.ManyToManyField('Role', related_name='permissions')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['object', 'action'], name='unique_obj_act')
        ]


class UserSession(models.Model):
    user = models.ForeignKey("User", on_delete=models.CASCADE)
    session_token = models.CharField(max_length=512, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()


class Content(models.Model):
    user = models.ForeignKey("User", on_delete=models.CASCADE)
    content = models.TextField()
