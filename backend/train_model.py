"""
Trains a RandomForest classifier to predict disease from symptoms.
Run: python train_model.py
Produces: app/model/model.joblib, app/model/label_encoder.joblib, app/model/symptom_list.json
"""
import json
import os

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.preprocessing import LabelEncoder

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "app", "data")
MODEL_DIR = os.path.join(BASE_DIR, "app", "model")
os.makedirs(MODEL_DIR, exist_ok=True)


def main():
    df = pd.read_csv(os.path.join(DATA_DIR, "Training.csv"))
    df = df.drop_duplicates()

    symptom_cols = [c for c in df.columns if c != "prognosis"]
    X = df[symptom_cols]
    y_raw = df["prognosis"]

    le = LabelEncoder()
    y = le.fit_transform(y_raw)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=300, max_depth=None, random_state=42, n_jobs=-1
    )
    clf.fit(X_train, y_train)

    train_acc = clf.score(X_train, y_train)
    test_acc = clf.score(X_test, y_test)
    cv_scores = cross_val_score(clf, X, y, cv=5)

    print(f"Train accuracy: {train_acc:.4f}")
    print(f"Test accuracy:  {test_acc:.4f}")
    print(f"5-fold CV accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

    joblib.dump(clf, os.path.join(MODEL_DIR, "model.joblib"))
    joblib.dump(le, os.path.join(MODEL_DIR, "label_encoder.joblib"))

    with open(os.path.join(MODEL_DIR, "symptom_list.json"), "w") as f:
        json.dump(symptom_cols, f, indent=2)

    print(f"Saved model + encoder + symptom list to {MODEL_DIR}")


if __name__ == "__main__":
    main()
