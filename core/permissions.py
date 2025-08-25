from rest_framework.permissions import BasePermission

# Custom permission to allow only the current user to see their own data
class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj == request.user