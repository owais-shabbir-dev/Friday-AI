import csv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_score, cross_val_predict, StratifiedKFold
from sklearn.metrics import classification_report
from sklearn.pipeline import make_pipeline, make_union

texts, labels = [], []
with open("intents.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        texts.append(row["text"].lower())
        labels.append("volume" if row["intent"] in ("volume_up", "volume_down") else row["intent"])

features = make_union(
    TfidfVectorizer(analyzer="word", ngram_range=(1, 2)),
    TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)),
)
model = make_pipeline(features, LogisticRegression(C=20, max_iter=2000, class_weight="balanced"))
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(model, texts, labels, cv=cv)
print(f"Accuracy: {scores.mean():.2%} (+/- {scores.std():.2%})\n")
print(classification_report(labels, cross_val_predict(model, texts, labels, cv=cv)))