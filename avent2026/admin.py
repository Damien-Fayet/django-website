from django.contrib import admin

from .models import Attempt, Hint, HintReveal, Puzzle, Submission


class HintInline(admin.TabularInline):
    model = Hint
    extra = 1


@admin.register(Puzzle)
class PuzzleAdmin(admin.ModelAdmin):
    list_display = ("day", "kind", "title", "category")
    list_filter = ("kind", "category", "day")
    inlines = [HintInline]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "puzzle", "errors", "points", "rank", "first_seen_at", "solved_at")
    list_filter = ("puzzle__kind", "puzzle__day")
    raw_id_fields = ("user", "puzzle")


@admin.register(HintReveal)
class HintRevealAdmin(admin.ModelAdmin):
    """Qui a pris quel indice, et quand (lecture seule)."""

    list_display = ("revealed_at", "user", "puzzle", "indice")
    list_filter = ("hint__puzzle__kind", "hint__puzzle__day")
    search_fields = ("user__username",)
    date_hierarchy = "revealed_at"
    list_select_related = ("user", "hint__puzzle")

    @admin.display(description="Puzzle", ordering="hint__puzzle__day")
    def puzzle(self, obj):
        return obj.hint.puzzle

    @admin.display(description="Indice", ordering="hint__number")
    def indice(self, obj):
        return f"n° {obj.hint.number}"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    """Journal des réponses en lecture seule ; la vue de synthèse est dans « Suivi » (/avent2026/suivi/)."""

    list_display = ("created_at", "user", "puzzle", "answer", "correct", "ip")
    list_filter = ("correct", "puzzle__kind", "puzzle__day")
    search_fields = ("user__username", "answer")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
