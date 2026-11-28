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


def index_of(label):
    """Inverso de `letters`: "A" -> 0, "AA" -> 26."""
    value = 0
    for char in label:
        value = value * 26 + ord(char) - 64
    return value - 1


PEOPLE = ("student", "peer", "person")
FIXED = {
    "teacher": "[DOCENTE]",
    "guardian": "[RESPONSAVEL]",
    "professional": "[PROFISSIONAL]",
}


class SessionAliasRegistry:
    """Escopo de uma importação local (observação, prova e campos do mesmo perfil)."""

    def __init__(self, start=0, scope="student"):
        self.start = start
        # "lesson" trata nomes como personagens do material, sem letra de aluno.
        self.scope = scope
        self._salt = secrets.token_bytes(32)
        self._tokens = {}
        self._next_other = start + 1

    def assign(self, raw, kind, *, student_field=False):
        normalized = " ".join(raw.casefold().split()).rstrip(".!?")
        if kind == "mention":
            matches = {
                self._tokens[(role, normalized)]
                for role in ("student", "peer", "teacher")
                if (role, normalized) in self._tokens
            }
            if matches:
                return self.mention_token(matches)
            kind = "student"
        key = (kind, normalized)
        first = normalized.partition(" ")[0]
        if student_field and key not in self._tokens:
            # Só cabeçalhos do titular podem completar um prenome provisório.
            short_key = (kind, first)
            if normalized != first and short_key in self._tokens:
                self._tokens[key] = self._tokens.pop(short_key)
            elif normalized == first:
                matches = self.first_names(kind).get(first, set())
                if matches:
                    return self.mention_token(matches)
        if key not in self._tokens:
            index = sum(k[0] == kind for k in self._tokens)
            if kind in ("student", "peer"):
                # Reserva o pseudônimo do perfil mesmo se o colega vier primeiro.
                if kind == "student" and index == 0:
                    student_index = self.start
                else:
                    student_index = self._next_other
                    self._next_other += 1
                token = f"[ALUNO_{letters(student_index)}]"
            elif kind in FIXED:
                token = FIXED[kind]
            else:
                prefix = "PESSOA" if kind == "person" else "INSTITUICAO"
                token = f"[{prefix}_{index + 1}]"
            self._tokens[key] = token
        return self._tokens[key]

    def first_names(self, kind=None):
        names = {}
        for (role, name), token in self._tokens.items():
            if role in PEOPLE and (kind is None or role == kind):
                names.setdefault(name.partition(" ")[0], set()).add(token)
        return names

    @staticmethod
    def mention_token(tokens):
        return next(iter(tokens)) if len(tokens) == 1 else "[PESSOA]"

    def resolve(self, raw):
        """Token de quem já foi registrado quando raw repete o nome ou só o início dele."""
        words = " ".join(raw.casefold().split())
        hits = {
            token
            for (role, name), token in self._tokens.items()
            if role in PEOPLE
            and (name == words or name.startswith(words + " ") or words.startswith(name + " "))
        }
        return self.mention_token(hits) if hits else None

    def mentions(self):
        return ((name, self.mention_token(tokens)) for name, tokens in self.first_names().items())

    def hash_map(self):
        return (
            "sha256:"
            + hmac.new(
                self._salt, repr(sorted(self._tokens.items())).encode(), hashlib.sha256
            ).hexdigest()
        )
