
from xgboost import XGBClassifier
from pathlib import Path
import json
import math


# ============================================================
# 1. FILE PATHS
# ============================================================

MODEL_PATH = (
    Path(__file__).parent
    / "models"
    / "xgboost_model.json"
)

FEATURE_PATH = (
    Path(__file__).parent
    / "models"
    / "feature_columns.json"
)


# ============================================================
# 2. LOAD TRAINED XGBOOST MODEL
# ============================================================

model = XGBClassifier()
model.load_model(MODEL_PATH)


# ============================================================
# 3. LOAD FEATURE COLUMNS
# ============================================================

with open(FEATURE_PATH, "r", encoding="utf-8") as file:
    feature_columns = json.load(file)


if not isinstance(feature_columns, list):
    raise ValueError("Feature columns must be a list.")

if len(feature_columns) != 70:
    raise ValueError(
        f"Expected exactly 70 model features, "
        f"found {len(feature_columns)}."
    )

if len(set(feature_columns)) != len(feature_columns):
    raise ValueError("Duplicate feature names detected.")


print("XGBoost model loaded successfully.")
print("Number of features:", len(feature_columns))


# ============================================================
# 4. VALIDATE A SINGLE FLOW
# ============================================================

def validate_flow(features):

    if not isinstance(features, (list, tuple)):
        raise ValueError(
            "Flow features must be a list or tuple."
        )

    if len(features) != len(feature_columns):
        raise ValueError(
            f"Expected {len(feature_columns)} features, "
            f"but received {len(features)}."
        )

    validated_features = []

    for index, value in enumerate(features):

        if isinstance(value, bool):
            raise ValueError(
                f"Invalid boolean feature at index {index}."
            )

        try:
            numeric_value = float(value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(
                f"Non-numeric feature at index {index}."
            )

        if not math.isfinite(numeric_value):
            raise ValueError(
                f"Non-finite feature at index {index}."
            )

        validated_features.append(numeric_value)

    return validated_features


# ============================================================
# 5. SINGLE-FLOW PREDICTION
# ============================================================

def predict_risk(features):

    validated_features = validate_flow(features)

    probability = float(
        model.predict_proba([validated_features])[0][1]
    )

    if not math.isfinite(probability):
        raise ValueError(
            "Model returned an invalid probability."
        )

    probability = max(0.0, min(1.0, probability))

    ml_risk = probability * 100

    prediction = (
        "ATTACK"
        if probability >= 0.5
        else "BENIGN"
    )

    return {
        "attack_probability": round(probability, 4),
        "ml_risk": round(ml_risk, 2),
        "prediction": prediction
    }


# ============================================================
# 6. MULTI-FLOW NETWORK PREDICTION
# ============================================================

def predict_network_risk(flows):

    if not isinstance(flows, (list, tuple)) or not flows:
        raise ValueError(
            "No valid network flows available."
        )

    validated_flows = [
        validate_flow(flow)
        for flow in flows
    ]

    # Predict every flow independently.
    probabilities = model.predict_proba(
        validated_flows
    )[:, 1]

    flow_predictions = []

    for probability in probabilities:

        probability = float(probability)

        if not math.isfinite(probability):
            raise ValueError(
                "Model returned an invalid probability."
            )

        probability = max(0.0, min(1.0, probability))

        risk = probability * 100

        prediction = (
            "ATTACK"
            if probability >= 0.5
            else "BENIGN"
        )

        flow_predictions.append({
            "attack_probability": round(probability, 4),
            "ml_risk": round(risk, 2),
            "prediction": prediction
        })

    # Calculate average flow risk.
    average_probability = sum(
        result["attack_probability"]
        for result in flow_predictions
    ) / len(flow_predictions)

    average_risk = average_probability * 100

    maximum_risk = max(
        result["ml_risk"]
        for result in flow_predictions
    )

    attack_count = sum(
        result["prediction"] == "ATTACK"
        for result in flow_predictions
    )

    return {
        "attack_probability": round(
            average_probability, 4
        ),

        "ml_risk": round(
            average_risk, 2
        ),

        "maximum_flow_risk": round(
            maximum_risk, 2
        ),

        "prediction": (
            "ATTACK"
            if attack_count > 0
            else "BENIGN"
        ),

        "flow_count": len(flow_predictions),

        "attack_flow_count": attack_count,

        "flow_predictions": flow_predictions
    }


# ============================================================
# 7. TESTING
# ============================================================

if __name__ == "__main__":

    import pandas as pd

    TEST_DATA_PATH = (
        Path(__file__).parent.parent
        / "data"
        / "processed"
        / "X_test.csv"
    )

    test_data = pd.read_csv(TEST_DATA_PATH)

    if test_data.empty:
        raise ValueError("Test dataset is empty.")

    sample = test_data[
        feature_columns
    ].iloc[0].tolist()

    print("\nSingle Flow Prediction:")

    single_result = predict_risk(sample)

    print(single_result)

    print("\nMulti-Flow Prediction:")

    network_result = predict_network_risk([
        sample,
        sample
    ])

    print(network_result)
