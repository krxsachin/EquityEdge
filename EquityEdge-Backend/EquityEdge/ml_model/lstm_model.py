"""LSTM and StockFusion deep learning multi-task neural network architecture.

Implements Conv1D temporal feature extraction, Bidirectional LSTM,
Multi-Head Attention with residual skip connection, and dual task heads
for price forecasting (regression) and Buy/Hold/Sell signal (classification).
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Optional

try:
    import tensorflow as tf
except ImportError:
    tf = None

from config import MODELS_PATH, SEQUENCE_LENGTH

LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parent
ARCHITECTURE_FILENAME = "stockfusion_architecture.keras"
FEATURE_MANIFEST_FILENAME = "feature_columns.json"


class ModelArchitectureError(RuntimeError):
    """Raised when model input metadata or TensorFlow is unavailable."""


def _require_tensorflow() -> Any:
    if tf is None:
        raise ModelArchitectureError(
            "TensorFlow is required to build the LSTM model. Install requirements.txt in the active environment."
        )
    return tf


def load_feature_manifest(models_dir: str | Path | None = None) -> dict[str, Any]:
    """Load the sequence-preparation metadata used to size the model input."""
    directory = Path(models_dir) if models_dir is not None else (PROJECT_ROOT / "models")
    manifest_path = directory / FEATURE_MANIFEST_FILENAME
    if not manifest_path.exists():
        raise ModelArchitectureError(
            f"Feature manifest is missing at {manifest_path}. Run preprocess.py first."
        )
    with manifest_path.open("r", encoding="utf-8") as manifest_file:
        manifest = json.load(manifest_file)
    return manifest


def build_lstm_model(
    feature_count: int,
    sequence_length: int = SEQUENCE_LENGTH,
    signal_class_count: int = 3,
):
    """Build the Conv1D + BiLSTM + MultiHeadAttention multi-output neural network."""
    tensorflow = _require_tensorflow()
    if feature_count < 1:
        raise ModelArchitectureError("feature_count must be greater than zero.")
    if sequence_length < 2:
        raise ModelArchitectureError("sequence_length must be at least 2 for MaxPooling1D.")
    if signal_class_count < 2:
        raise ModelArchitectureError("signal_class_count must be at least 2.")

    layers = tensorflow.keras.layers
    inputs = tensorflow.keras.Input(
        shape=(sequence_length, feature_count), name="StockFusion_Input"
    )

    # 1. Temporal Feature Extraction (Conv1D + MaxPool)
    features = layers.Conv1D(
        filters=64,
        kernel_size=3,
        padding="same",
        activation="relu",
        name="Temporal_Conv1D",
    )(inputs)
    features = layers.MaxPooling1D(pool_size=2, name="Temporal_MaxPool")(features)

    # 2. Recurrent Sequence Encoding (Bidirectional LSTM)
    features = layers.Bidirectional(
        layers.LSTM(64, return_sequences=True), name="Bidirectional_LSTM"
    )(features)
    features = layers.Dropout(0.25, name="Sequence_Dropout")(features)

    # 3. Temporal Self-Attention with Residual Addition
    attention = layers.MultiHeadAttention(
        num_heads=4,
        key_dim=32,
        dropout=0.10,
        name="Self_Attention",
    )(features, features)
    features = layers.Add(name="Attention_Residual")([features, attention])
    features = layers.LayerNormalization(epsilon=1e-6, name="Attention_Normalization")(features)

    # 4. Dense Projection & Feature Aggregation
    features = layers.GlobalAveragePooling1D(name="Temporal_Average_Pooling")(features)
    features = layers.Dense(128, activation="relu", name="Shared_Dense")(features)
    features = layers.Dropout(0.30, name="Dense_Dropout")(features)
    features = layers.LayerNormalization(epsilon=1e-6, name="Head_Normalization")(features)

    # 5. Multi-Task Output Heads
    price_output = layers.Dense(1, name="Price_Output")(features)
    signal_output = layers.Dense(
        signal_class_count, activation="softmax", name="Signal_Output"
    )(features)

    return tensorflow.keras.Model(
        inputs=inputs,
        outputs={"Price_Output": price_output, "Signal_Output": signal_output},
        name="StockFusionNetV2",
    )


# Standard aliases for backward compatibility and notebook imports
build_stockfusion_model = build_lstm_model
build_model = build_lstm_model


def save_model_architecture(
    models_dir: str | Path | None = None,
    feature_count: Optional[int] = None,
    sequence_length: Optional[int] = None,
):
    """Build and save an untrained architecture after validating its metadata."""
    directory = Path(models_dir) if models_dir is not None else (PROJECT_ROOT / "models")
    manifest = load_feature_manifest(directory)
    manifest_features = manifest["feature_columns"]
    resolved_feature_count = feature_count if feature_count is not None else len(manifest_features)
    resolved_sequence_length = (
        sequence_length
        if sequence_length is not None
        else int(manifest.get("sequence_length", SEQUENCE_LENGTH))
    )

    model = build_lstm_model(
        feature_count=resolved_feature_count,
        sequence_length=resolved_sequence_length,
    )
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / ARCHITECTURE_FILENAME
    model.save(destination)
    LOGGER.info("Saved untrained architecture to %s", destination)
    return destination


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        dest = save_model_architecture()
        print(f"Model architecture saved successfully to {dest}")
    except Exception as e:
        print(f"Notice: {e}")
