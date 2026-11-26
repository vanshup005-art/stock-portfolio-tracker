"""Machine-learning strategies: Random Forest (scikit-learn) and LSTM (TensorFlow).

Both models predict whether tomorrow's close will be higher than today's.
The data is split by TIME (first 70% train, last 30% test) - never shuffled -
and the back-test runs on the unseen test period only.
"""
import numpy as np
import pandas as pd

import metrics
import signals as sig

TRAIN_FRACTION = 0.70
BUY_THRESHOLD = 0.52    # probability of "up" at or above this -> BUY
SELL_THRESHOLD = 0.48   # probability at or below this -> SELL
MIN_ROWS = 300


def _prepare(df: pd.DataFrame):
    if len(df) < MIN_ROWS:
        raise ValueError(f"ML strategies need at least {MIN_ROWS} days of prices (use period 5y); got {len(df)}")
    feats = sig.make_features(df)
    target = sig.next_day_up(df["Close"])
    data = feats.dropna()
    labelled = data.join(target.rename("y")).dropna(subset=["y"])
    split = int(len(labelled) * TRAIN_FRACTION)
    return data, labelled, split


def _to_signals(proba: pd.Series) -> pd.Series:
    out = pd.Series("HOLD", index=proba.index)
    out[proba >= BUY_THRESHOLD] = "BUY"
    out[proba <= SELL_THRESHOLD] = "SELL"
    return out


def _finish(name, df, proba, y_test, params, extra=None) -> dict:
    """Turn test-period probabilities into signals, a back-test and model scores."""
    signals = _to_signals(proba)
    bt = sig.backtest(df["Close"], signals)
    common = y_test.index.intersection(proba.index)
    pred = (proba.loc[common] >= 0.5).astype(int)
    actual = y_test.loc[common].astype(int)
    tp = int(((pred == 1) & (actual == 1)).sum())
    fp = int(((pred == 1) & (actual == 0)).sum())
    model = {
        "test_accuracy": metrics.clean((pred == actual).mean(), 4),
        "baseline_accuracy": metrics.clean(max(actual.mean(), 1 - actual.mean()), 4),
        "test_precision": metrics.clean(tp / (tp + fp), 4) if tp + fp else None,
        "train_rows": params.pop("train_rows"),
        "test_rows": int(len(common)),
        "buy_threshold": BUY_THRESHOLD,
        "sell_threshold": SELL_THRESHOLD,
    }
    if extra:
        model.update(extra)
    return {"strategy": name, "parameters": params, "model": model,
            **sig.latest_and_recent(signals, proba),
            "backtest": bt["summary"], "curve": bt["curve"]}


def run_random_forest(df: pd.DataFrame) -> dict:
    from sklearn.ensemble import RandomForestClassifier

    data, labelled, split = _prepare(df)
    cols = list(data.columns)
    train, test = labelled.iloc[:split], labelled.iloc[split:]
    clf = RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=20,
                                 random_state=42, n_jobs=-1)
    clf.fit(train[cols], train["y"])
    # predict for the test period AND the final day (which has no label yet)
    predict_rows = data.loc[data.index >= test.index[0]]
    proba = pd.Series(clf.predict_proba(predict_rows[cols])[:, 1], index=predict_rows.index)
    importance = dict(sorted(zip(cols, (round(float(v), 4) for v in clf.feature_importances_)),
                             key=lambda kv: -kv[1]))
    return _finish("RANDOM_FOREST", df, proba, test["y"],
                   {"n_estimators": 300, "max_depth": 5, "train_rows": int(len(train))},
                   {"feature_importance": importance})


def run_lstm(df: pd.DataFrame, window: int = 20, epochs: int = 40) -> dict:
    try:
        import tensorflow as tf
        from tensorflow import keras
    except ImportError:
        raise RuntimeError("TensorFlow is not installed. Run: pip install -r requirements-ml.txt")
    from sklearn.preprocessing import StandardScaler

    tf.random.set_seed(42)
    np.random.seed(42)
    data, labelled, split = _prepare(df)
    cols = list(data.columns)
    split_date = labelled.index[split]

    # scaler learns from training rows only, so the test period stays unseen
    scaler = StandardScaler().fit(data.loc[data.index < split_date, cols])
    scaled = pd.DataFrame(scaler.transform(data[cols]), index=data.index, columns=cols)

    def sequences(index):
        X, kept = [], []
        pos = {d: i for i, d in enumerate(scaled.index)}
        for d in index:
            i = pos[d]
            if i >= window - 1:
                X.append(scaled.iloc[i - window + 1:i + 1].values)
                kept.append(d)
        return np.array(X, dtype="float32"), kept

    X_train, train_idx = sequences(labelled.index[:split])
    y_train = labelled.loc[train_idx, "y"].values.astype("float32")
    test_days = data.index[data.index >= split_date]
    X_test, test_idx = sequences(test_days)

    model = keras.Sequential([
        keras.Input(shape=(window, len(cols))),
        keras.layers.LSTM(32),
        keras.layers.Dropout(0.3),
        keras.layers.Dense(16, activation="relu"),
        keras.layers.Dense(1, activation="sigmoid"),
    ])
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="binary_crossentropy", metrics=["accuracy"])
    stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=6, restore_best_weights=True)
    hist = model.fit(X_train, y_train, epochs=epochs, batch_size=32, validation_split=0.15,
                     shuffle=False, callbacks=[stop], verbose=0)
    proba = pd.Series(model.predict(X_test, verbose=0).ravel(), index=test_idx)
    y_test = labelled.loc[labelled.index.isin(test_idx), "y"]
    return _finish("LSTM", df, proba, y_test,
                   {"window": window, "epochs_run": len(hist.history["loss"]), "train_rows": int(len(X_train))},
                   {"final_val_loss": metrics.clean(hist.history["val_loss"][-1], 4)})


def run_strategy(name: str, df: pd.DataFrame) -> dict:
    """Entry point used by the API."""
    runners = {"MA_CROSSOVER": sig.run_ma_crossover, "RANDOM_FOREST": run_random_forest, "LSTM": run_lstm}
    if name not in runners:
        raise ValueError(f"strategy must be one of {list(runners)}")
    result = runners[name](df)
    result["disclaimer"] = "Simulation on historical data only. Not investment advice."
    return result
