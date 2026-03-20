from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """Allow access only to admin users."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsOwnerOrAdmin(BasePermission):
    """Allow access to the object owner or an admin."""
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin:
            return True
        # obj can be a User or any model with a user/creator FK
        owner = getattr(obj, 'user', None) or getattr(obj, 'creator', None) or obj
        return owner == request.user


class IsOwnerOrAdminOrReadOnly(BasePermission):
    """Read-only for all authenticated, write-only for owner/admin."""
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.is_admin:
            return True
        owner = getattr(obj, 'user', None) or getattr(obj, 'creator', None) or obj
        return owner == request.user
