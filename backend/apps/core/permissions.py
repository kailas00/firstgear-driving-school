from rest_framework.permissions import SAFE_METHODS, BasePermission


def HasRole(*roles):
    """Return a DRF permission class allowing only authenticated users with one of roles."""

    class _HasRole(BasePermission):
        def has_permission(self, request, view):
            return bool(
                request.user
                and request.user.is_authenticated
                and request.user.role in roles
            )

    _HasRole.__name__ = f"HasRole_{'_'.join(roles)}"
    return _HasRole


def ReadRolesWriteRoles(read_roles, write_roles):
    """Allow safe methods for read_roles and write methods for write_roles."""

    class _ReadRolesWriteRoles(BasePermission):
        def has_permission(self, request, view):
            if not (request.user and request.user.is_authenticated):
                return False
            if request.method in SAFE_METHODS:
                return request.user.role in read_roles
            return request.user.role in write_roles

    return _ReadRolesWriteRoles


IsOwner = HasRole("OWNER")
IsStaffOrOwner = HasRole("STAFF", "OWNER")
IsInstructor = HasRole("INSTRUCTOR")
IsMechanic = HasRole("MECHANIC")
IsLearner = HasRole("LEARNER")
IsParent = HasRole("PARENT")
