from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views, viewsets

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r"users", views.UserViewSet)
router.register(r"server-connections", views.ServerConnectionViewSet, basename="serverconnection")
router.register(r"samba-users", views.SambaUserViewSet, basename="sambauser")
router.register(r"samba-groups", views.SambaGroupViewSet, basename="sambagroup")
router.register(r"samba-shares", views.SambaShareViewSet, basename="sambashare")

# Register the new viewsets
router.register(r"samba-service/users", viewsets.SambaUserViewSet, basename="samba-user-service")
router.register(r"samba-service/groups", viewsets.SambaGroupViewSet, basename="samba-group-service")
router.register(r"samba-service/shares", viewsets.SambaShareViewSet, basename="samba-share-service")
router.register(r"samba-service/system", viewsets.SambaSystemViewSet, basename="samba-system-service")

# The API URLs are now determined automatically by the router
urlpatterns = [
    path("", include(router.urls)),
]
