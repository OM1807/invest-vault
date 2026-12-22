from rest_framework.permissions import BasePermission

from .models import UserRole


class IsFounder(BasePermission):
    message = "Only founders can do this."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == UserRole.FOUNDER


class IsInvestor(BasePermission):
    message = "Only investors can do this."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == UserRole.INVESTOR
