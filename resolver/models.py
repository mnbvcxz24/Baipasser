from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Hop:
    url: str
    status: int | None = None
    location: str | None = None


@dataclass
class Resolution:
    input_url: str
    provider: str | None
    final_url: str | None
    status: str
    hops: list[Hop] = field(default_factory=list)
    message: str | None = None
    candidates: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "input_url": self.input_url,
            "provider": self.provider,
            "final_url": self.final_url,
            "status": self.status,
            "hops": [asdict(hop) for hop in self.hops],
            "message": self.message,
            "candidates": self.candidates,
        }
