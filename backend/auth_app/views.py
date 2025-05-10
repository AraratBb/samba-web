from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .serializers import UserSerializer


@api_view(["POST"])
@permission_classes([AllowAny])
def register_user(request):
    """
    API endpoint for user registration.
    """
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        # Create a new user
        user = User.objects.create_user(
            username=request.data.get("username"),
            email=request.data.get("email"),
            password=request.data.get("password"),
            first_name=request.data.get("first_name", ""),
            last_name=request.data.get("last_name", ""),
        )
        # Return the serialized user data
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
def logout_user(request):
    """
    API endpoint for user logout.
    """
    # Delete the user's token to logout
    if hasattr(request.user, "auth_token"):
        request.user.auth_token.delete()
    return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)
