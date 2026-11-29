"""Tokeniseurs locaux déterministes, ajustés sur les documents d'entraînement."""
from collections import Counter
from dataclasses import dataclass

BOS, EOS = 0, 1
BYTE_VOCAB = 258


def framed(ids):
    return [BOS, *ids, EOS]


def content(ids, vocab_size):
    values = list(ids)
    if any(type(value) is not int or not 0 <= value < vocab_size for value in values):
        raise ValueError("Identifiant hors vocabulaire")
    if values[:1] == [BOS] and values[-1:] == [EOS]:
        values = values[1:-1]
    if any(value < 2 for value in values):
        raise ValueError("Marqueur en position inattendue")
    return values


@dataclass(frozen=True)
class Characters:
    alphabet: tuple

    def __post_init__(self):
        if (any(type(c) is not str or len(c) != 1 for c in self.alphabet)
                or len(set(self.alphabet)) != len(self.alphabet)):
            raise ValueError("Alphabet invalide")

    @classmethod
    def fit(cls, train_documents, limit=64):
        if type(limit) is not int or limit < 2:
            raise ValueError("Limite de vocabulaire invalide")
        alphabet = tuple(sorted(set().union(*(set(doc) for doc in train_documents))))
        if len(alphabet) + 2 > limit:
            raise ValueError("Corpus trop riche pour la taille du vocabulaire")
        return cls(alphabet)

    @property
    def vocab_size(self):
        return len(self.alphabet) + 2

    def encode(self, text):
        index = {char: i for i, char in enumerate(self.alphabet, 2)}
        try:
            return framed(index[char] for char in text)
        except KeyError as error:
            raise ValueError(f"Caractère hors alphabet : {error.args[0]!r}") from error

    def decode(self, ids):
        return "".join(self.alphabet[i - 2] for i in content(ids, self.vocab_size))


def merge(sequence, pair, replacement):
    merged = []
    i = 0
    while i < len(sequence):
        if i + 1 < len(sequence) and (sequence[i], sequence[i + 1]) == pair:
            merged.append(replacement)
            i += 2
        else:
            merged.append(sequence[i])
            i += 1
    return merged


def bytes_to_ids(text):
    return [byte + 2 for byte in text.encode("utf-8")]


@dataclass(frozen=True)
class ByteBPE:
    merges: tuple

    def __post_init__(self):
        seen = set()
        for index, pair in enumerate(self.merges, BYTE_VOCAB):
            if (not isinstance(pair, tuple) or len(pair) != 2 or pair in seen
                    or any(type(value) is not int or not 2 <= value < index for value in pair)):
                raise ValueError("Fusion invalide")
            seen.add(pair)

    @classmethod
    def fit(cls, train_documents, limit=320, *, fuse=merge):
        if type(limit) is not int or limit < BYTE_VOCAB:
            raise ValueError("Vocabulaire trop petit pour tous les octets et les marqueurs")
        documents = [bytes_to_ids(text) for text in train_documents]
        pairs = []
        for index in range(BYTE_VOCAB, limit):
            frequencies = Counter(pair for sequence in documents
                                  for pair in zip(sequence, sequence[1:]))
            if not frequencies:
                break
            pair = min(frequencies, key=lambda key: (-frequencies[key], key))
            pairs.append(pair)
            documents = [fuse(sequence, pair, index) for sequence in documents]
        return cls(tuple(pairs))

    @property
    def vocab_size(self):
        return BYTE_VOCAB + len(self.merges)

    def encode(self, text, *, fuse=merge):
        tokens = bytes_to_ids(text)
        for index, pair in enumerate(self.merges, BYTE_VOCAB):
            tokens = fuse(tokens, pair, index)
        return framed(tokens)

    def decode(self, ids, *, errors="strict"):
        if errors not in ("strict", "replace"):
            raise ValueError("Choisir strict ou replace pour les octets UTF-8 invalides")
        byte_values = [b"", b"", *[bytes([byte]) for byte in range(256)]]
        for left, right in self.merges:
            byte_values.append(byte_values[left] + byte_values[right])
        return b"".join(byte_values[i] for i in content(ids, self.vocab_size)).decode("utf-8", errors)
