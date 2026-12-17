from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from avent2026 import competition, scoring
from avent2026.models import Attempt, Hint, Puzzle, Submission


class Command(BaseCommand):
    help = (
        "Après une erreur dans les réponses acceptées d'un puzzle (corrigées depuis dans l'admin) : rejoue la "
        "chronologie du journal des réponses. Tout ce qui suit la première réponse qui aurait été juste (mauvaises "
        "réponses, indices) n'aurait pas eu lieu : ces erreurs et ces indices ne comptent plus. Recalcule les points "
        "de ceux qui ont résolu et valide le puzzle de ceux qui n'avaient pas réessayé. Sans --appliquer, n'écrit rien (simulation). Peut être relancée sans risque."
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

        # Pour chaque joueur : moment de sa première réponse juste (selon les réponses d'aujourd'hui) et nombre de
        # réponses réellement fausses envoyées avant ce moment.
        premiere_juste = {}  # user_id -> (created_at, id)
        subs = list(Submission.objects.filter(puzzle=puzzle).order_by("created_at", "id"))
        for sub in subs:
            if sub.user_id not in premiere_juste and scoring.is_correct(puzzle, sub.answer):
                premiere_juste[sub.user_id] = (sub.created_at, sub.id)
        erreurs_avant = {}
        refusees = {}  # réponses justes refusées à tort, pour l'affichage
        for sub in subs:
            limite = premiere_juste.get(sub.user_id)
            if limite is None or (sub.created_at, sub.id) >= limite:
                if limite is not None and not sub.correct and scoring.is_correct(puzzle, sub.answer):
                    refusees.setdefault(sub.user_id, []).append(sub.answer)
                continue
            if not sub.correct:
                erreurs_avant[sub.user_id] = erreurs_avant.get(sub.user_id, 0) + 1
        # Les joueurs concernés : au moins une réponse juste refusée à tort.
        concernes = {sub.user_id for sub in subs if not sub.correct and scoring.is_correct(puzzle, sub.answer)}
        if not concernes:
            self.stdout.write("Aucune réponse refusée à tort dans le journal : rien à faire.")
            return

        changes = 0
        with transaction.atomic():
            for attempt in Attempt.objects.filter(puzzle=puzzle, user_id__in=concernes).select_related("user"):
                limite = premiere_juste[attempt.user_id][0]
                # Jamais plus que le compteur actuel : on ne fait rien monter si la progression a été remise à zéro.
                new_errors = min(attempt.errors, erreurs_avant.get(attempt.user_id, 0))
                # Un joueur qui n'a pas réessayé après le refus est validé à l'heure de sa première réponse juste.
                valide = not attempt.solved
                solved_at = limite if valide else attempt.solved_at
                hints = list(Hint.objects.filter(
                    puzzle=puzzle, reveals__user=attempt.user, reveals__revealed_at__lt=limite))
                rank = attempt.rank
                if valide and puzzle.kind in scoring.BONUS_KINDS:
                    attempt.solved_at = solved_at
                    rank = competition.rank_of(attempt)
                new_points = scoring.compute_points(puzzle, hints, rank, new_errors)
                if new_errors == attempt.errors and new_points == attempt.points and not valide:
                    continue
                changes += 1
                etat = "VALIDÉ (n'avait pas réessayé)" if valide else "résolu"
                self.stdout.write(
                    f"  {attempt.user.username} : {etat}, erreurs {attempt.errors} → {new_errors}, "
                    f"points {attempt.points} → {new_points} ({new_points - attempt.points:+d})"
                )
                if appliquer:
                    attempt.errors = new_errors
                    attempt.points = new_points
                    attempt.solved_at = solved_at
                    attempt.rank = rank
                    attempt.save(update_fields=["errors", "points", "solved_at", "rank"])
        verbe = "corrigés" if appliquer else "à corriger (simulation, relancer avec --appliquer)"
        self.stdout.write(self.style.SUCCESS(f"{changes} joueur(s) {verbe}."))
