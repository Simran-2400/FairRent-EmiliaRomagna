# model/train_model.py
# FairRent — ML Training Pipeline
# Trains Random Forest + XGBoost on synthetic Emilia-Romagna rental data
# Saves best model to model/fairrent_model.pkl
# Author: Simran Vishnoi | GitHub: Simran-2400

import pickle
import numpy as np
import pandas as pd
from pathlib import Path

from sklearn.ensemble         import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing    import OrdinalEncoder, LabelEncoder
from sklearn.model_selection  import KFold, cross_val_score
from sklearn.metrics          import mean_absolute_error, r2_score, mean_squared_error
from sklearn.pipeline         import Pipeline
from sklearn.compose          import ColumnTransformer
from sklearn.preprocessing    import StandardScaler, OrdinalEncoder
from xgboost                  import XGBRegressor

DATA_PATH  = Path(__file__).parent.parent / "data" / "cleaned" / "listings_clean.csv"
MODEL_PATH = Path(__file__).parent / "fairrent_model.pkl"
MODEL_DIR  = Path(__file__).parent
MODEL_DIR.mkdir(exist_ok=True)

# ── Feature definitions ────────────────────────────────────────────────────────
NUMERIC_FEATURES = ["size_sqm", "rooms", "floor"]
BINARY_FEATURES  = ["furnished", "balcony", "parking", "elevator",
                    "near_university", "air_conditioning"]
ORDINAL_FEATURES = ["energy_class"]
CATEG_FEATURES   = ["city", "neighbourhood", "heating"]

ENERGY_ORDER = [["G","F","E","D","C","B","A1","A2","A3","A4"]]  # worst → best

# ── Preprocessor ──────────────────────────────────────────────────────────────

def build_preprocessor():
    return ColumnTransformer(transformers=[
        ("num",  StandardScaler(),                                NUMERIC_FEATURES),
        ("bin",  "passthrough",                                   BINARY_FEATURES),
        ("ord",  OrdinalEncoder(categories=ENERGY_ORDER,
                                handle_unknown="use_encoded_value",
                                unknown_value=-1),                ORDINAL_FEATURES),
        ("cat",  OrdinalEncoder(handle_unknown="use_encoded_value",
                                unknown_value=-1),                CATEG_FEATURES),
    ], remainder="drop")


# ── Load & prepare data ────────────────────────────────────────────────────────

def load_data():
    V_df = pd.read_csv(DATA_PATH)

    # Fill missing categoricals
    V_df["neighbourhood"] = V_df["neighbourhood"].fillna("Unknown")
    V_df["heating"]       = V_df["heating"].fillna("Autonomous (gas)")
    V_df["energy_class"]  = V_df["energy_class"].fillna("C")

    # Clip floor to reasonable range
    V_df["floor"] = V_df["floor"].clip(0, 15)

    V_all_features = NUMERIC_FEATURES + BINARY_FEATURES + ORDINAL_FEATURES + CATEG_FEATURES
    V_X = V_df[V_all_features].copy()
    V_y = V_df["price_eur"].values

    return V_X, V_y, V_df


# ── Model definitions ──────────────────────────────────────────────────────────

def get_models(V_preprocessor):
    return {
        "RandomForest": Pipeline([
            ("prep", V_preprocessor),
            ("model", RandomForestRegressor(
                n_estimators=300,
                max_depth=12,
                min_samples_leaf=4,
                max_features=0.7,
                random_state=42,
                n_jobs=-1,
            ))
        ]),
        "XGBoost": Pipeline([
            ("prep", V_preprocessor),
            ("model", XGBRegressor(
                n_estimators=400,
                learning_rate=0.05,
                max_depth=6,
                subsample=0.8,
                colsample_bytree=0.8,
                reg_alpha=0.1,
                reg_lambda=1.0,
                random_state=42,
                verbosity=0,
            ))
        ]),
        "GradientBoosting": Pipeline([
            ("prep", V_preprocessor),
            ("model", GradientBoostingRegressor(
                n_estimators=300,
                learning_rate=0.08,
                max_depth=5,
                subsample=0.85,
                random_state=42,
            ))
        ]),
    }


# ── Cross-validation ───────────────────────────────────────────────────────────

def cross_validate_models(V_models, V_X, V_y, V_folds=5):
    V_kf      = KFold(n_splits=V_folds, shuffle=True, random_state=42)
    V_results = {}

    for S_name, V_pipeline in V_models.items():
        V_mae_scores = -cross_val_score(
            V_pipeline, V_X, V_y,
            cv=V_kf, scoring="neg_mean_absolute_error", n_jobs=-1
        )
        V_r2_scores = cross_val_score(
            V_pipeline, V_X, V_y,
            cv=V_kf, scoring="r2", n_jobs=-1
        )
        V_results[S_name] = {
            "mae_mean":  round(V_mae_scores.mean(), 2),
            "mae_std":   round(V_mae_scores.std(), 2),
            "r2_mean":   round(V_r2_scores.mean(), 4),
            "r2_std":    round(V_r2_scores.std(), 4),
        }
        print(f"  {S_name:22s} MAE: €{V_mae_scores.mean():.1f} ± €{V_mae_scores.std():.1f}"
              f"  |  R²: {V_r2_scores.mean():.3f} ± {V_r2_scores.std():.3f}")

    return V_results


# ── Feature importance ────────────────────────────────────────────────────────

def get_feature_importance(V_pipeline) -> pd.DataFrame:
    """Extract feature importances from the best trained model."""
    V_all_features = (NUMERIC_FEATURES + BINARY_FEATURES +
                      ORDINAL_FEATURES + CATEG_FEATURES)
    try:
        V_model = V_pipeline.named_steps["model"]
        if hasattr(V_model, "feature_importances_"):
            V_imp = V_model.feature_importances_
            V_df  = pd.DataFrame({
                "feature":    V_all_features[:len(V_imp)],
                "importance": V_imp,
            }).sort_values("importance", ascending=False)
            return V_df
    except Exception:
        pass
    return pd.DataFrame()


# ── Final evaluation on held-out 20% ─────────────────────────────────────────

def final_evaluation(V_pipeline, V_X, V_y):
    from sklearn.model_selection import train_test_split
    V_X_tr, V_X_te, V_y_tr, V_y_te = train_test_split(
        V_X, V_y, test_size=0.2, random_state=42
    )
    V_pipeline.fit(V_X_tr, V_y_tr)
    V_preds = V_pipeline.predict(V_X_te)

    V_mae  = mean_absolute_error(V_y_te, V_preds)
    V_rmse = np.sqrt(mean_squared_error(V_y_te, V_preds))
    V_r2   = r2_score(V_y_te, V_preds)
    V_mape = np.mean(np.abs((V_y_te - V_preds) / V_y_te)) * 100

    return {
        "mae":  round(V_mae, 2),
        "rmse": round(V_rmse, 2),
        "r2":   round(V_r2, 4),
        "mape": round(V_mape, 2),
        "y_true": V_y_te,
        "y_pred": V_preds,
    }


# ── Save model bundle ─────────────────────────────────────────────────────────

def save_model(V_pipeline, V_cv_results, V_eval, V_importance_df):
    V_bundle = {
        "pipeline":     V_pipeline,
        "cv_results":   V_cv_results,
        "eval_metrics": V_eval,
        "feature_importance": V_importance_df,
        "feature_names": (NUMERIC_FEATURES + BINARY_FEATURES +
                          ORDINAL_FEATURES + CATEG_FEATURES),
    }
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(V_bundle, f)
    print(f"\n💾 Model saved → {MODEL_PATH}")
    return MODEL_PATH


# ── Main training run ─────────────────────────────────────────────────────────

def train(V_verbose=True):
    if V_verbose:
        print("=" * 55)
        print("  FairRent — ML Model Training")
        print("=" * 55)

    # Load data
    V_X, V_y, V_df = load_data()
    if V_verbose:
        print(f"\n📥 Dataset: {len(V_df)} listings | {V_X.shape[1]} features")
        print(f"   Price range: €{V_y.min():.0f} – €{V_y.max():.0f}")
        print(f"   Median price: €{np.median(V_y):.0f}\n")

    # Build models
    V_prep   = build_preprocessor()
    V_models = get_models(V_prep)

    # Cross-validate all 3 models
    if V_verbose:
        print("🔁 5-Fold Cross-Validation:")
    V_cv_results = cross_validate_models(V_models, V_X, V_y)

    # Pick best model by MAE
    S_best = min(V_cv_results, key=lambda k: V_cv_results[k]["mae_mean"])
    if V_verbose:
        print(f"\n🏆 Best model: {S_best} "
              f"(MAE €{V_cv_results[S_best]['mae_mean']:.1f})")

    # Final fit + evaluation on held-out set
    V_best_pipeline = get_models(build_preprocessor())[S_best]
    V_eval          = final_evaluation(V_best_pipeline, V_X, V_y)

    if V_verbose:
        print(f"\n📊 Final Evaluation (20% held-out test set):")
        print(f"   MAE  : €{V_eval['mae']:.1f}  ← avg prediction error")
        print(f"   RMSE : €{V_eval['rmse']:.1f}")
        print(f"   R²   : {V_eval['r2']:.3f}  ← 1.0 = perfect")
        print(f"   MAPE : {V_eval['mape']:.1f}%")

    # Refit best model on ALL data for production
    V_best_pipeline.fit(V_X, V_y)

    # Feature importance
    V_imp = get_feature_importance(V_best_pipeline)
    if V_verbose and not V_imp.empty:
        print(f"\n🔍 Top 5 Features:")
        for _, row in V_imp.head(5).iterrows():
            bar = "█" * int(row["importance"] * 40)
            print(f"   {row['feature']:22s} {bar} {row['importance']:.3f}")

    # Save
    V_path = save_model(V_best_pipeline, V_cv_results, V_eval, V_imp)

    return V_best_pipeline, V_cv_results, V_eval


# ── CLI ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    train()
