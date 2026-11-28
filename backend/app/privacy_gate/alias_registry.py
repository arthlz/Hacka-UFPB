import hashlib
import hmac
import secrets


def letters(index):
    value = ""
    while index >= 0:
        index, remainder = divmod(index, 26)
        value = chr(65 + remainder) + value
        index -= 1
    return value


class SessionAliasRegistry:
    """Escopo de uma importação local (observação, prova e campos do mesmo perfil)."""

    def __init__(self, start=0):
        self.start = start
        self._salt = secrets.token_bytes(32)
        self._tokens = {}
        self._first = {}

    def assign(self, raw, kind):
        normalized = " ".join(raw.casefold().split())
        key = (kind, normalized)
        if key not in self._tokens:
            index = sum(k[0] == kind for k in self._tokens)
            first = normalized.partition(" ")[0]
            if kind == "student" and first in self._first:
                if normalized == first:
                    return self._first[first]
                # Completa a identidade provisória. Outro sobrenome terá token próprio.
                short_key = (kind, first)
                if short_key in self._tokens:
                    self._tokens[key] = self._tokens.pop(short_key)
                    return self._tokens[key]
            token = {
                "student": f"[ALUNO_{letters(self.start + index)}]",
                "org": f"[INSTITUICAO_{index + 1}]",
                "teacher": "[DOCENTE]",
            }[kind]
            self._tokens[key] = token
            if kind == "student":
                self._first.setdefault(first, token)
        return self._tokens[key]

    def mentions(self):
        return self._first.items()

    def hash_map(self):
        return (
            "sha256:"
            + hmac.new(
                self._salt, repr(sorted(self._tokens.items())).encode(), hashlib.sha256
            ).hexdigest()
        )
