from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ModuleListView, PermissionListView, RoleViewSet

router = DefaultRouter()
router.register('roles', RoleViewSet, basename='role')

urlpatterns = [
    path('modules/', ModuleListView.as_view(), name='module-list'),
    path('permissions/', PermissionListView.as_view(), name='permission-list'),
    path('', include(router.urls)),
]