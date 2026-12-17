from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from avent2026 import scoring
from avent2026.models import Attempt, Hint, Puzzle, Submission


class Command(BaseCommand):
    help = (
        "Après une erreur dans les réponses acceptées d'un puzzle (corrigées depuis dans l'admin) : retire des "
        "erreurs des joueurs les réponses qui étaient en fait justes, et recalcule les points de ceux qui ont "
        "résolu. Sans --appliquer, n'écrit rien (simulation). Peut être relancée sans risque."
    )

    def add_arguments(self, parser):
        parser.add_argument("puzzle_id", type=int, help="Identifiant du puzzle (visible dans l'URL de l'admin).")
        parser.add_argument("--appliquer", action="store_true", help="Écrit les changements (sinon simulation).")

    def handle(self, *args, puzzle_id, appliquer, **options):
        try:
            puzzle = Puzzle.objects.get(pk=puzzle_id)
        except Puzzle.DoesNotExist:
            raise CommandError(f"Puzzle {puzzle_id} introuvable.")
        self.stdout.write(f"{puzzle} — réponses acceptées actuellement : {puzzle.answers.splitlines()}")

        # Mauvaises réponses du journal que les réponses acceptées d'aujourd'hui auraient validées, par joueur.
        fausses = {}
        faux_total = {}
        for sub in Submission.objects.filter(puzzle=puzzle, correct=False).select_related("user"):
            faux_total[sub.user_id] = faux_total.get(sub.user_id, 0) + 1
            if scoring.is_correct(puzzle, sub.answer):
                fausses.setdefault(sub.user_id, []).append(sub.answer)
        if not fausses:
            self.stdout.write("Aucune réponse refusée à tort dans le journal : rien à faire.")
            return

        changes = 0
        with transaction.atomic():
            for attempt in Attempt.objects.filter(puzzle=puzzle, user_id__in=fausses).select_related("user"):
                # Erreurs réelles = réponses du journal toujours fausses. Jamais plus que le compteur actuel,
                # pour ne rien faire monter si la progression a été remise à zéro depuis.
                new_errors = min(attempt.errors, faux_total[attempt.user_id] - len(fausses[attempt.user_id]))
                if attempt.solved:
                    hints = list(Hint.objects.filter(puzzle=puzzle, reveals__user=attempt.user))
                    new_points = scoring.compute_points(puzzle, hints, attempt.rank, new_errors)
                else:
                    new_points = attempt.points
                if new_errors == attempt.errors and new_points == attempt.points:
                    continue
                changes += 1
                etat = "résolu" if attempt.solved else "pas encore résolu (peut réessayer)"
                self.stdout.write(
                    f"  {attempt.user.username} : {etat}, erreurs {attempt.errors} → {new_errors}, "
                    f"points {attempt.points} → {new_points} ({new_points - attempt.points:+d}) "
                    f"[réponses justes refusées : {', '.join(map(repr, fausses[attempt.user_id]))}]"
                )
                if appliquer:
                    attempt.errors = new_errors
                    attempt.points = new_points
                    attempt.save(update_fields=["errors", "points"])
        verbe = "corrigés" if appliquer else "à corriger (simulation, relancer avec --appliquer)"
        self.stdout.write(self.style.SUCCESS(f"{changes} joueur(s) {verbe}."))
