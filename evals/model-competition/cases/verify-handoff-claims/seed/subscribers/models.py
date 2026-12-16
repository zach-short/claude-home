"""Records shared by the admin backend."""
from dataclasses import dataclass, field
from datetime import date

ROLES = ("admin", "editor", "contributor", "reader")


@dataclass(frozen=True)
class User:
    id: int
    role: str
    sections: tuple = field(default_factory=tuple)

    def __post_init__(self):
        if self.role not in ROLES:
            raise ValueError(f"unknown role {self.role!r}")


@dataclass(frozen=True)
class Subscriber:
    email: str
    name: str
    section: str
    joined: date
    status: str  # "active" or "unsubscribed"
