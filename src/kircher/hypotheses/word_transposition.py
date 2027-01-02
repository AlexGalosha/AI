"""Контекстная перестановка ПОЗИЦИЙ глифов внутри слова.

Отдельно от контекстной подстановки в context_permutation.py.
Каждое слово сохраняет точный мультимножество глифов: меняется только порядок.
Контекст задаётся предыдущим plaintext-словом и полной предыдущей строкой.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from dataclasses import dataclass

Word = tuple[str, ...]
Line = tuple[Word, ...]


@dataclass(frozen=True)
class WordPermutationConfig:
    include_previous_line: bool = True


def _context(previous_word: Word, previous_line: Line, include_previous_line: bool) -> str:
    payload = {"previous_word": list(previous_word)}
    if include_previous_line:
        payload["previous_line"] = [list(word) for word in previous_line]
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


class ContextWordPermutationCipher:
    def __init__(self, key: str, config: WordPermutationConfig | None = None):
        if not key:
            raise ValueError("Ключ не может быть пустым")
        self.key = key
        self.config = config or WordPermutationConfig()

    def _permutation(self, context: str, length: int) -> tuple[int, ...]:
        seed = int.from_bytes(
            hashlib.sha256(f"{self.key}\0{context}\0{length}".encode("utf-8")).digest()[:8],
            "big",
        )
        positions = list(range(length))
        random.Random(seed).shuffle(positions)
        return tuple(positions)

    def encrypt(self, lines: list[list[Word]]) -> list[list[Word]]:
        result = []
        previous_line: Line = ()
        for line in lines:
            encrypted_line = []
            previous_word: Word = ()
            for raw_word in line:
                word = tuple(raw_word)
                context = _context(previous_word, previous_line, self.config.include_previous_line)
                permutation = self._permutation(context, len(word))
                encrypted_line.append(tuple(word[i] for i in permutation))
                previous_word = word
            result.append(encrypted_line)
            if line:
                previous_line = tuple(tuple(word) for word in line)
        return result

    def decrypt(self, lines: list[list[Word]]) -> list[list[Word]]:
        result = []
        previous_line: Line = ()
        for line in lines:
            decrypted_line = []
            previous_word: Word = ()
            for raw_cipher_word in line:
                cipher_word = tuple(raw_cipher_word)
                context = _context(previous_word, previous_line, self.config.include_previous_line)
                permutation = self._permutation(context, len(cipher_word))
                plain = [""] * len(cipher_word)
                for cipher_position, plain_position in enumerate(permutation):
                    plain[plain_position] = cipher_word[cipher_position]
                word = tuple(plain)
                decrypted_line.append(word)
                previous_word = word
            result.append(decrypted_line)
            if decrypted_line:
                previous_line = tuple(decrypted_line)
        return result

    def manifest(self) -> dict:
        return {
            "family": "context_dependent_word_transposition",
            "operation": "permute_positions_within_each_word",
            "context": "previous_plaintext_word+full_previous_line"
                if self.config.include_previous_line else "previous_plaintext_word",
            "preserves_glyph_multiset_per_word": True,
            "allows_repeated_glyphs": True,
            "key_known_to_decoder": True,
            "voynich_key_recovered": False,
        }


class LearnedContextWordPermutation:
    """Извлекает перестановку позиций из выровненных known-plaintext пар."""

    def __init__(self, config: WordPermutationConfig | None = None):
        self.config = config or WordPermutationConfig()
        self._permutations: dict[tuple[str, int], tuple[int, ...]] = {}

    def fit(self, plaintext_lines: list[list[Word]], ciphertext_lines: list[list[Word]]):
        if len(plaintext_lines) != len(ciphertext_lines):
            raise ValueError("Число строк plaintext/ciphertext не совпадает")
        observations = defaultdict(list)
        previous_line: Line = ()
        for plain_line, cipher_line in zip(plaintext_lines, ciphertext_lines):
            if len(plain_line) != len(cipher_line):
                raise ValueError("Число слов в строках не совпадает")
            previous_word: Word = ()
            for plain_raw, cipher_raw in zip(plain_line, cipher_line):
                plain, cipher = tuple(plain_raw), tuple(cipher_raw)
                if len(plain) != len(cipher):
                    raise ValueError("Длины выровненных слов не совпадают")
                context = _context(previous_word, previous_line, self.config.include_previous_line)
                observations[(context, len(plain))].append((plain, cipher))
                previous_word = plain
            if plain_line:
                previous_line = tuple(tuple(word) for word in plain_line)

        learned = {}
        for (context, length), pairs in observations.items():
            candidates = []
            for cipher_pos in range(length):
                possible = {
                    plain_pos for plain_pos in range(length)
                    if all(cipher[cipher_pos] == plain[plain_pos] for plain, cipher in pairs)
                }
                candidates.append(possible)
            solutions = []

            def search(position: int, used: set[int], assignment: list[int]):
                if len(solutions) > 1:
                    return
                if position == length:
                    solutions.append(tuple(assignment))
                    return
                for plain_pos in sorted(candidates[position] - used):
                    search(position + 1, used | {plain_pos}, assignment + [plain_pos])

            search(0, set(), [])
            if len(solutions) != 1:
                raise ValueError(
                    f"Контекст/длина {context!r}/{length}: найдено решений "
                    f"{len(solutions)}; нужна ровно одна"
                )
            learned[(context, length)] = solutions[0]
        self._permutations = learned
        return self

    def decrypt(self, ciphertext_lines: list[list[Word]]) -> list[list[Word]]:
        result = []
        previous_line: Line = ()
        for line in ciphertext_lines:
            plain_line = []
            previous_word: Word = ()
            for raw_cipher_word in line:
                cipher_word = tuple(raw_cipher_word)
                context = _context(previous_word, previous_line, self.config.include_previous_line)
                key = (context, len(cipher_word))
                if len(cipher_word) <= 1:
                    permutation = tuple(range(len(cipher_word)))
                elif key not in self._permutations:
                    raise ValueError(f"Нет обученной перестановки для контекста/длины {key!r}")
                else:
                    permutation = self._permutations[key]
                plain = [""] * len(cipher_word)
                for cipher_position, plain_position in enumerate(permutation):
                    plain[plain_position] = cipher_word[cipher_position]
                word = tuple(plain)
                plain_line.append(word)
                previous_word = word
            result.append(plain_line)
            if plain_line:
                previous_line = tuple(plain_line)
        return result

    def manifest(self) -> dict:
        return {
            "method": "aligned_known_plaintext_position_permutation",
            "learned_context_length_pairs": len(self._permutations),
            "ciphertext_only_key_recovery": False,
            "voynich_key_recovered": False,
        }
