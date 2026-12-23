from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import LoginEvent, Profile, Questionnaire


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    """Journal en lecture seule ; la vue de synthèse est dans « Suivi » (/avent2026/suivi/)."""

    list_display = ("user", "at", "ip")
    list_filter = ("user",)
    date_hierarchy = "at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Questionnaire)
class QuestionnaireAdmin(admin.ModelAdmin):
    """Avis de fin d'édition et préinscriptions, en lecture seule (la suppression reste possible, sur demande du joueur)."""

    list_display = ("user", "year", "liked", "to_change", "preinscription", "updated_at")
    list_filter = ("year", ("email", admin.EmptyFieldListFilter))
    search_fields = ("user__username", "email", "liked", "to_change")
    list_select_related = ("user",)

    @admin.display(description="Préinscription (e-mail)", ordering="email")
    def preinscription(self, obj):
        return obj.email or "—"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class ProfileInline(admin.StackedInline):
    """La case « Membre de la famille », directement dans la fiche de l'utilisateur."""

    model = Profile
    can_delete = False
    verbose_name_plural = "Profil"


class ProfileUserAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = UserAdmin.list_display + ("est_famille",)
    list_filter = UserAdmin.list_filter + ("profile__is_family",)
    list_select_related = ("profile",)

    @admin.display(boolean=True, description="Famille", ordering="profile__is_family")
    def est_famille(self, user):
        profile = getattr(user, "profile", None)
        return bool(profile and profile.is_family)


User = get_user_model()
admin.site.unregister(User)
admin.site.register(User, ProfileUserAdmin)
