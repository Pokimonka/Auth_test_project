"""
URL configuration for app project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

from my_app.views import RegisterAPIView, LoginAPIView, MeAPIView, SelfAPIView, PermissionsAPIView, ContentAPIView, \
    ContentListAPIView, UserRoleAPIView, LogoutAPIView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/register/', RegisterAPIView.as_view()),
    path('api/v1/login/', LoginAPIView.as_view()),
    path('api/v1/logout/', LogoutAPIView.as_view()),
    path('api/v1/me/', MeAPIView.as_view()),
    path('api/v1/upd/', SelfAPIView.as_view()),
    path('api/v1/permissions/', PermissionsAPIView.as_view()),
    path('api/v1/content/<int:id>', ContentAPIView.as_view()),
    path('api/v1/content/', ContentAPIView.as_view()),
    path('api/v1/contents/<int:user_id>', ContentListAPIView.as_view()),
    path('api/v1/contents/', ContentListAPIView.as_view()),
    path('api/v1/user_roles/', UserRoleAPIView.as_view()),
    path('api/v1/user_roles/<int:user_id>', UserRoleAPIView.as_view()),

]