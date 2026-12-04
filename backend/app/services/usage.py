"""Statistiques d'usage de l'espace admin (tâche M4.12) : UsageStats (C2), calculées depuis usage_events seulement.

Aucun contenu : ni vidéo, ni résultat, ni commentaire, ni nom (règle de C2 pour les routes /admin/*).
Les jours sont des jours UTC (C1) ; une période va de son premier jour à son dernier jour, tous deux inclus.
Les semaines commencent le lundi (ISO 8601).

- active_users : comptes patient ou kiné qui se sont connectés ou ont envoyé une vidéo dans la période ;
- videos_uploaded : vidéos envoyées dans la période ;
- minutes_analyzed : durée des vidéos dont l'analyse s'est terminée dans la période, en minutes (1 décimale) ;
- by_kine : pour chaque kiné, ses patients rattachés à la fin de la période et les vidéos de ses patients
  envoyées dans la période (les kinés les plus actifs d'abord) ;
- by_week : une ligne par semaine de la période, semaines vides comprises (série continue pour un graphique).
"""

from collections import Counter
from datetime import UTC, date, datetime, time, timedelta

from app.models import UsageEventType
from app.repository import Repository
from coach_contracts.api import KineUsage, UsageStats, WeekUsage

DEFAULT_WEEKS = 4  # période par défaut : les 4 dernières semaines, semaine en cours comprise
MAX_DAYS = 366  # période la plus longue acceptée : une année


class PeriodError(ValueError):
    """Période demandée invalide (fin avant le début, plus d'un an)."""


def week_start(day: date) -> date:
    """Lundi de la semaine de ce jour."""
    return day - timedelta(days=day.weekday())


def resolve_period(start: date | None, end: date | None, today: date) -> tuple[date, date]:
    """Période demandée, complétée par défaut : jusqu'à aujourd'hui, depuis le lundi d'il y a 3 semaines."""
    end = end or today
    start = start or week_start(end) - timedelta(weeks=DEFAULT_WEEKS - 1)
    if start > end:
        raise PeriodError("Période invalide : la date de début (start) est après la date de fin (end)")
    if (end - start).days + 1 > MAX_DAYS:
        raise PeriodError(f"Période trop longue : {MAX_DAYS} jours au plus")
    return start, end


def usage_stats(repo: Repository, start: date, end: date) -> UsageStats:
    """Statistiques de la période, du jour start au jour end inclus."""
    since, until = _midnight(start), _midnight(end + timedelta(days=1))
    uploads = repo.usage_events(UsageEventType.VIDEO_UPLOADED, since, until)
    analyses = repo.usage_events(UsageEventType.ANALYSIS_DONE, since, until)

    videos_by_week = Counter(week_start(event.occurred_at.date()) for event in uploads)
    seconds_by_week: dict[date, float] = {}
    for event in analyses:
        monday = week_start(event.occurred_at.date())
        seconds_by_week[monday] = seconds_by_week.get(monday, 0.0) + event.value
    first, last = week_start(start), week_start(end)
    by_week = [
        WeekUsage(
            week_start=monday,
            videos=videos_by_week[monday],
            minutes_analyzed=_minutes(seconds_by_week.get(monday, 0.0)),
        )
        for monday in (first + timedelta(weeks=n) for n in range((last - first).days // 7 + 1))
    ]

    patients = repo.patients_by_kine(until)
    videos = Counter(event.kine_id for event in uploads if event.kine_id is not None)
    kines = sorted(patients.keys() | videos.keys(), key=lambda kine: (-videos[kine], -patients.get(kine, 0), str(kine)))
    by_kine = [KineUsage(kine_id=kine, patients=patients.get(kine, 0), videos=videos[kine]) for kine in kines]

    return UsageStats(
        period_start=start,
        period_end=end,
        active_users=repo.active_users(since, until),
        videos_uploaded=len(uploads),
        minutes_analyzed=_minutes(sum(event.value for event in analyses)),
        by_kine=by_kine,
        by_week=by_week,
    )


def _midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=UTC)


def _minutes(seconds: float) -> float:
    return round(seconds / 60, 1)
