import sys
from pathlib import Path

import pytest

# Permette di importare chunking.py dalla cartella principale del progetto
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chunking import split_text  # noqa: E402


def test_short_text_gives_one_chunk():
    assert split_text("hello world", size=100, overlap=10) == ["hello world"]


def test_empty_text_gives_no_chunks():
    assert split_text("   ") == []


def test_chunks_are_not_longer_than_size_and_overlap():
    text = "abcdefghij" * 10  # 100 caratteri
    chunks = split_text(text, size=40, overlap=10)
    assert all(len(c) <= 40 for c in chunks)
    # gli ultimi 10 caratteri di un chunk sono i primi 10 del successivo
    assert chunks[0][-10:] == chunks[1][:10]


def test_no_text_is_lost():
    text = "".join(str(i % 10) for i in range(500))
    chunks = split_text(text, size=100, overlap=20)
    # ricostruzione: primo chunk + parte "nuova" (dopo l'overlap) di tutti gli altri
    rebuilt = chunks[0] + "".join(c[20:] for c in chunks[1:])
    assert rebuilt == text


def test_invalid_overlap_raises_error():
    with pytest.raises(ValueError):
        split_text("abc", size=10, overlap=10)
