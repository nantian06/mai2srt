"""Model-id rotation: try newest first, auto-fall-back to the older id.

Context: Microsoft retired the ``mai-transcribe-2`` playground id in favour
of ``mai-transcribe-2.5`` (``mai-transcribe-2-5``) on 2026-12-03. These tests
pin the pure logic that lets a build survive either id being served.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mai2srt import config
from mai2srt.transcribe import client


def test_model_ids_prefers_newest():
    assert config.MODEL_IDS[0] == "mai-transcribe-2-5"
    assert "mai-transcribe-2" in config.MODEL_IDS
    assert config.MODEL_ID == config.MODEL_IDS[0]


def test_detects_model_not_available():
    real = ('create_body=[{"error":{"message":"This model is not available",'
            '"code":-32003,"data":{"code":"FORBIDDEN","httpStatus":403}}}]')
    assert client.is_model_unavailable(real)
    assert client.is_model_unavailable('{"code":-32003}')      # code alone
    assert not client.is_model_unavailable("stream HTTP 500: boom")
    assert not client.is_model_unavailable("biometric-consent-required")


def test_advance_and_reset():
    client._reset_model()
    assert client._model_id() == config.MODEL_IDS[0]
    # exhausting every candidate yields None, never an IndexError
    nxt = client._advance_model()
    assert nxt == config.MODEL_IDS[1]
    assert client._model_id() == config.MODEL_IDS[1]
    assert client._advance_model() is None
    # stays pinned at the last candidate rather than crashing
    assert client._model_id() == config.MODEL_IDS[-1]
    client._reset_model()
    assert client._model_id() == config.MODEL_IDS[0]


def test_request_bodies_use_active_model():
    client._reset_model()
    assert client._create_body("t")["0"]["modelId"] == config.MODEL_IDS[0]
    assert client._add_body("c", "b64", "audio/mpeg",
                            "a.mp3")["0"]["modelId"] == config.MODEL_IDS[0]
    assert client._stream_body("c", "m", True)["modelId"] == config.MODEL_IDS[0]
    # after a fallback the very same builders carry the new id
    client._advance_model()
    assert client._create_body("t")["0"]["modelId"] == config.MODEL_IDS[1]
    client._reset_model()
