import csv
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

PATH = os.path.join(os.path.dirname(__file__), "..", "intents.csv")
_model = None

def _train():
    texts, labels = [], []
    with open(PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            texts.append(row["text"].lower())
            labels.append(row["intent"])
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)),
        LogisticRegression(C=10, max_iter=1000),
    )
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