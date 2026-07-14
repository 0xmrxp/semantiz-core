"""Unit tests for EmbeddingService."""

import numpy as np
import pytest

from core.config import settings
from core.embedding.service import EmbeddingService


def test_encode_returns_correct_dim():
    svc = EmbeddingService(settings.embedding_model)
    vec = svc.encode("decentralized semantic search")
    assert len(vec) > 0
    assert isinstance(vec[0], float)


def test_encode_batch():
    svc = EmbeddingService(settings.embedding_model)
    vecs = svc.encode_batch(["hello world", "decentralized search", "ipfs storage"])
    assert len(vecs) == 3
    # All vectors must have the same dimensionality
    assert all(len(v) == len(vecs[0]) for v in vecs)


def test_similarity_semantic():
    """Semantically close sentences should score higher than unrelated ones."""
    svc = EmbeddingService(settings.embedding_model)

    v1 = np.array(svc.encode("coffee brewing techniques"))
    v2 = np.array(svc.encode("how to make espresso"))
    v3 = np.array(svc.encode("quantum physics"))

    # Vectors are already unit-length (normalize_embeddings=True)
    sim_12 = float(np.dot(v1, v2))
    sim_13 = float(np.dot(v1, v3))

    assert sim_12 > sim_13, (
        f"Expected coffee/espresso similarity ({sim_12:.3f}) > "
        f"coffee/quantum similarity ({sim_13:.3f})"
    )


def test_encode_is_normalized():
    """Output vectors should be unit-length (L2 norm ≈ 1.0)."""
    svc = EmbeddingService(settings.embedding_model)
    vec = np.array(svc.encode("test normalization"))
    norm = float(np.linalg.norm(vec))
    assert abs(norm - 1.0) < 1e-5, f"Expected unit vector, got norm={norm}"


def test_dim_property():
    svc = EmbeddingService(settings.embedding_model)
    # Trigger model load
    _ = svc.encode("x")
    assert svc.dim > 0
    assert isinstance(svc.dim, int)
