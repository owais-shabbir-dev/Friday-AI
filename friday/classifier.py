import csv
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.pipeline import make_pipeline, make_union

PATH = os.path.join(os.path.dirname(__file__), "..", "intents.csv")
_model = None

def _train():
    texts, labels = [], []
    with open(PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            texts.append(row["text"].lower())
            labels.append("volume" if row["intent"] in ("volume_up", "volume_down") else row["intent"])
    features = make_union(
        TfidfVectorizer(analyzer="word", ngram_range=(1, 2)),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)),
        )
    model = make_pipeline(features, LogisticRegression(C=20, max_iter=2000, class_weight="balanced"))
    model.fit(texts, labels)
    return model

def predict(text, threshold=0.4):
    global _model
    if _model is None:
        _model = _train()
    probs = _model.predict_proba([text.lower()])[0]
    i = probs.argmax()
    if probs[i] < threshold:
        return "unknown", float(probs[i])
    return _model.classes_[i], float(probs[i])