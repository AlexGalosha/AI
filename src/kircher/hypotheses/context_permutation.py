"""Обратимая контекстная перестановка для контролируемых крипто-тестов.

Это реализация формального класса модели, а не найденный ключ Войнича.
Контекст предыдущего слова (последний plaintext-символ) выбирает
перестановку общего алфавита. Одна перестановка действует на всё слово.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

DEFAULT_PLAINTEXT_ALPHABET = tuple("abcdefghijklmnopqrstuvwxyz")
# 26 distinct EVA-like tokens; this is a toy alphabet, not a claim about EVA.
DEFAULT_CIPHER_ALPHABET = (
    "a", "e", "i", "o", "y", "d", "k", "l", "m", "n", "p", "q", "r",
    "s", "t", "u", "v", "x", "c", "h", "sh", "ch", "cth", "ckh", "cph", "f",
)


@dataclass(frozen=True)
class CipherConfig:
    plaintext_alphabet: tuple[str, ...] = DEFAULT_PLAINTEXT_ALPHABET
    cipher_alphabet: tuple[str, ...] = DEFAULT_CIPHER_ALPHABET
    include_previous_line: bool = False

    def validate(self) -> None:
        if len(self.plaintext_alphabet) != len(self.cipher_alphabet):
            raise ValueError("Алфавиты должны иметь одинаковый размер")
        if len(set(self.plaintext_alphabet)) != len(self.plaintext_alphabet):
            raise ValueError("Исходный алфавит содержит дубликаты")
        if len(set(self.cipher_alphabet)) != len(self.cipher_alphabet):
            raise ValueError("Шифроалфавит содержит дубликаты")
        if not self.plaintext_alphabet:
            raise ValueError("Алфавиты не могут быть пустыми")


class ContextPermutationCipher:
    """Симметричный контекстный шифр с общим инвентарём и обратимым ключом.

    Предыдущий plaintext-глиф выбирает контекстную перестановку. При
    include_previous_line=True в контекст добавляется последний символ
    предыдущей непустой строки. Ключ должен быть известен декодеру.
    """

    def __init__(self, key: str, config: CipherConfig | None = None):
        if not key:
            raise ValueError("Ключ не может быть пустым")
        self.key = key
        self.config = config or CipherConfig()
        self.config.validate()
        self._p_index = {g: i for i, g in enumerate(self.config.plaintext_alphabet)}
        self._c_index = {g: i for i, g in enumerate(self.config.cipher_alphabet)}

    def _context(self, previous_word: str, previous_line: str) -> str:
        word_state = previous_word[-1] if previous_word else "^"
        line_state = previous_line[-1] if previous_line else "^"
        return word_state + ("|" + line_state if self.config.include_previous_line else "")

    def _permutation(self, context: str) -> tuple[int, ...]:
        seed_bytes = hashlib.sha256((self.key + "\0" + context).encode("utf-8")).digest()
        seed = int.from_bytes(seed_bytes[:8], "big")
        indices = list(range(len(self.config.plaintext_alphabet)))
        random.Random(seed).shuffle(indices)
        return tuple(indices)

    def _encode_word(self, word: str, context: str) -> tuple[str, ...]:
        perm = self._permutation(context)
        return tuple(self.config.cipher_alphabet[perm[self._p_index[ch]]] for ch in word)

    def _decode_word(self, word: tuple[str, ...], context: str) -> str:
        perm = self._permutation(context)
        inverse = {cipher_index: plain_index for plain_index, cipher_index in enumerate(perm)}
        out = []
        for glyph in word:
            if glyph not in self._c_index:
                raise ValueError(f"Неизвестный шифроглиф: {glyph}")
            plain_index = inverse[self._c_index[glyph]]
            out.append(self.config.plaintext_alphabet[plain_index])
        return "".join(out)

    def encrypt(self, lines: list[list[str]]) -> list[list[tuple[str, ...]]]:
        result = []
        previous_line = ""
        for line in lines:
            encrypted_line = []
            previous_word = ""
            for word in line:
                if any(ch not in self._p_index for ch in word):
                    raise ValueError(f"Символ вне исходного алфавита в слове: {word}")
                context = self._context(previous_word, previous_line)
                encrypted_line.append(self._encode_word(word, context))
                previous_word = word
            result.append(encrypted_line)
            if line:
                previous_line = line[-1]
        return result

    def decrypt(self, lines: list[list[tuple[str, ...]]]) -> list[list[str]]:
        result = []
        previous_line = ""
        for line in lines:
            decrypted_line = []
            previous_word = ""
            for word in line:
                context = self._context(previous_word, previous_line)
                plain = self._decode_word(tuple(word), context)
                decrypted_line.append(plain)
                previous_word = plain
            result.append(decrypted_line)
            if decrypted_line:
                previous_line = decrypted_line[-1]
        return result

    def manifest(self) -> dict:
        return {
            "family": "context_permutation",
            "key_known_to_decoder": True,
            "shared_plaintext_inventory": list(self.config.plaintext_alphabet),
            "shared_cipher_inventory": list(self.config.cipher_alphabet),
            "context": "previous_word_final_character"
                + ("+previous_line_final_character" if self.config.include_previous_line else ""),
            "word_internal_rule": "one context-selected bijection applied to every character in a word",
            "supports_repeated_symbols": True,
            "round_trip_capable": True,
            "voynich_key_recovered": False,
            "semantic_decipherment": False,
        }
