"""Expérience 4 de la partie 11 (M1.39) : du code qu'aucun test n'exécute ; la Quality Gate doit le refuser."""


def niveau_douleur(score: int) -> str:
    if score < 0 or score > 10:
        raise ValueError("score entre 0 et 10")
    if score <= 3:
        return "faible"
    if score <= 6:
        return "modérée"
    return "forte"


def repetitions_conseillees(niveau: str, semaine: int) -> int:
    base = {"faible": 12, "modérée": 8, "forte": 4}[niveau]
    if semaine <= 1:
        return base
    if semaine <= 4:
        return base + 2
    return base + 4


def resume(scores: list[int]) -> dict[str, int]:
    compte = {"faible": 0, "modérée": 0, "forte": 0}
    for score in scores:
        compte[niveau_douleur(score)] += 1
    return compte


def progression(series: list[int]) -> str:
    if len(series) < 2:
        return "pas assez de séances"
    debut, fin = series[0], series[-1]
    if fin > debut:
        return "en progrès"
    if fin < debut:
        return "en recul"
    return "stable"


def charge_hebdomadaire(seances: int, repetitions: int, series: int) -> int:
    if seances < 0 or repetitions < 0 or series < 0:
        raise ValueError("valeurs positives attendues")
    return seances * repetitions * series
