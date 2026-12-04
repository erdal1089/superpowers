"""Default tag -> station tag, with checks for unused overrides and duplicate results."""

from config import ConfigError


class TagMap:
    def __init__(self, overrides: dict[str, str]):
        self.over = dict(overrides)
        self.used: dict[str, str] = {}   # default -> final

    def get(self, default: str, scope: str | None = None) -> str:
        """scope (e.g. "bolum:2") lets one section's tag be renamed: [tag] "bolum:2/504A" = "505A"."""
        scoped = f"{scope}/{default}" if scope else None
        key = scoped if scoped in self.over else default
        final = self.over.get(key, default)
        self.used[scoped or default] = final
        return final

    def check(self, name: str) -> None:
        plain = {k.split("/", 1)[-1] for k in self.used}
        unused = [k for k in self.over if k not in self.used and k not in plain]
        if unused:
            raise ConfigError(f"{name}: tag: bu varsayılan tag'ler istasyonda yok: {', '.join(unused)}")
        seen: dict[str, str] = {}
        for d, f in self.used.items():
            if f in seen and seen[f] != d:
                raise ConfigError(f"{name}: tag: '{seen[f]}' ve '{d}' aynı tag'e ({f}) eşlenmiş")
            seen[f] = d
