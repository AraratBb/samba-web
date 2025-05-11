from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r"users", views.UserViewSet)
router.register(r"server-connections", views.ServerConnectionViewSet, basename="serverconnection")
router.register(r"samba-users", views.SambaUserViewSet, basename="sambauser")
router.register(r"samba-groups", views.SambaGroupViewSet, basename="sambagroup")
router.register(r"samba-directories", views.SambaDirectoryViewSet, basename="sambadirectory")
router.register(r"samba-service", views.SambaServiceViewSet, basename="sambaservice")

# The API URLs are now determined automatically by the router
urlpatterns = [
    path("", include(router.urls)),
]
