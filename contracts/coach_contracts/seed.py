"""C7 — Comptes et données de démonstration (examples/seed.json).

Chargés par le backend au démarrage en mode démo, et utilisés par le mode « mock » du frontend.
Les mots de passe sont des mots de passe de démonstration, jamais de vrais comptes.
"""

from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from .api import EMAIL_PATTERN, ProgramItem
from .conventions import Role


class SeedUser(BaseModel):
    id: UUID
    email: str = Field(pattern=EMAIL_PATTERN)
    password: str = Field(min_length=8)
    full_name: str
    role: Role


class SeedLink(BaseModel):
    patient_id: UUID
    kine_id: UUID


class SeedProgram(BaseModel):
    patient_id: UUID
    items: list[ProgramItem]


class SeedData(BaseModel):
    users: list[SeedUser]
    links: list[SeedLink] = Field(default_factory=list)
    programs: list[SeedProgram] = Field(default_factory=list)

    @model_validator(mode="after")
    def check(self):
        roles = {u.id: u.role for u in self.users}
        if len(roles) != len(self.users) or len({u.email for u in self.users}) != len(self.users):
            raise ValueError("identifiants ou e-mails en double")
        for link in self.links:
            if roles.get(link.patient_id) != Role.PATIENT or roles.get(link.kine_id) != Role.KINE:
                raise ValueError(f"lien invalide : {link}")
        for program in self.programs:
            if roles.get(program.patient_id) != Role.PATIENT:
                raise ValueError(f"programme pour un non-patient : {program.patient_id}")
        return self
