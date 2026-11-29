"""Contrat d'échange des paramètres, indépendant des moteurs."""
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class Config:
    V: int = 64
    T: int = 16
    d: int = 16
    h: int = 2
    L: int = 1

    def __post_init__(self):
        if any(type(x) is not int or x < 1 for x in vars(self).values()) or self.d % self.h:
            raise ValueError("Configuration invalide")

    def shapes(self):
        shapes = {"token": (self.V, self.d), "position": (self.T, self.d),
                  "final.scale": (self.d,)}
        for layer in range(self.L):
            prefix = f"block.{layer}."
            for name in ("q", "k", "v", "o"):
                shapes[prefix + name] = (self.d, self.d)
            shapes[prefix + "up"] = (self.d, 4 * self.d)
            shapes[prefix + "down"] = (4 * self.d, self.d)
            for name in ("n1", "n2"):
                shapes[prefix + name] = (self.d,)
        return shapes


def initialize(config, seed):
    rng = random.Random(seed)
    return {
        name: ([1.0] * shape[0] if len(shape) == 1 else
               [[rng.gauss(0, 0.12) for _ in range(shape[1])] for _ in range(shape[0])])
        for name, shape in config.shapes().items()
    }


def validate_batch(config, ids, targets, mask):
    if not ids or not 1 <= len(ids[0]) <= config.T:
        raise ValueError("Batch ou contexte invalide")
    width = len(ids[0])
    if not len(ids) == len(targets) == len(mask):
        raise ValueError("Formes incompatibles")
    for row, expected, valid in zip(ids, targets, mask):
        if not len(row) == len(expected) == len(valid) == width:
            raise ValueError("Formes incompatibles")
        if any(type(token) is not int or not 0 <= token < config.V for token in row):
            raise ValueError("Identifiant hors vocabulaire")
        if any(type(flag) is not bool for flag in valid):
            raise ValueError("Masque non booléen")
        if any(type(token) is not int or (flag and not 0 <= token < config.V)
               for token, flag in zip(expected, valid)):
            raise ValueError("Cible invalide")
    count = sum(sum(row) for row in mask)
    if not count:
        raise ValueError("Aucune cible valide")
    return count
