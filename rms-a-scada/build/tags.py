"""Default tag -> station tag, with checks for unused overrides and duplicate results."""

from config import ConfigError


class TagMap:
    def __init__(self, overrides: dict[str, str]):
        self.over = dict(overrides)
        self.used: dict[str, str] = {}   # default -> final

    def get(self, default: str) -> str:
        final = self.over.get(default, default)
        self.used[default] = final
        return final

    def check(self, name: str) -> None:
        unused = [k for k in self.over if k not in self.used]
        if unused:
            raise ConfigError(f"{name}: tag: bu varsayılan tag'ler istasyonda yok: {', '.join(unused)}")
        seen: dict[str, str] = {}
        for d, f in self.used.items():
            if f in seen and seen[f] != d:
                raise ConfigError(f"{name}: tag: '{seen[f]}' ve '{d}' aynı tag'e ({f}) eşlenmiş")
            seen[f] = d
