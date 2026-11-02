"""Contrats d'interface du projet Coach de kinésithérapie à domicile.

Source unique des formats échangés entre les blocs (IA, backend, frontend, n8n).
Toute modification passe par une pull request validée par les consommateurs du contrat
(voir docs/contrats/README.md et .github/CODEOWNERS).
"""

from .conventions import SCHEMA_VERSION, Exercise, RepLabel, Role, Status

__all__ = ["SCHEMA_VERSION", "Exercise", "RepLabel", "Role", "Status"]
