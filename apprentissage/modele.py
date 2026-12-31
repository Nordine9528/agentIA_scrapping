"""Offre -> vecteur -> probabilité que tu la choisisses."""
import numpy as np
import torch
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union
from sklearn.preprocessing import FunctionTransformer
from torch import nn

from offres import variables


def _titres(offres):
    return [o["titre"] for o in offres]


def _descriptions(offres):
    return [o.get("description") or "" for o in offres]


def _variables(offres):
    return [variables(o) for o in offres]


class E5(BaseEstimator, TransformerMixin):
    """Embeddings multilingues (FR/EN) figés : on ne réentraîne pas le transformer."""
    _modele = None
    _cache = {}

    def fit(self, X, y=None):
        return self

    def transform(self, offres):
        textes = [f"query: {t}" for t in _titres(offres)]
        textes += [f"query: {d}" for d in _descriptions(offres)]
        nouveaux = [t for t in dict.fromkeys(textes) if t not in E5._cache]
        if nouveaux:
            if E5._modele is None:
                from sentence_transformers import SentenceTransformer
                E5._modele = SentenceTransformer("intfloat/multilingual-e5-small")
            vecteurs = E5._modele.encode(nouveaux, normalize_embeddings=True)
            E5._cache.update(zip(nouveaux, vecteurs))
        v = np.array([E5._cache[t] for t in textes])
        n = len(offres)
        return np.hstack([v[:n], v[n:]])


class ReseauTorch(ClassifierMixin, BaseEstimator):
    """Petit MLP PyTorch avec l'interface scikit-learn (fit / predict_proba)."""

    def __init__(self, cache=32, dropout=0.4, lr=3e-3, weight_decay=1e-2, epoques=150, graine=0):
        self.cache = cache
        self.dropout = dropout
        self.lr = lr
        self.weight_decay = weight_decay
        self.epoques = epoques
        self.graine = graine

    @staticmethod
    def _tenseur(X):
        X = X.toarray() if hasattr(X, "toarray") else np.asarray(X)
        return torch.tensor(X, dtype=torch.float32)

    def fit(self, X, y):
        torch.manual_seed(self.graine)
        X = self._tenseur(X)
        y = torch.tensor(np.asarray(y), dtype=torch.float32)
        self.classes_ = np.array([0, 1])
        self.reseau_ = nn.Sequential(
            nn.Linear(X.shape[1], self.cache), nn.ReLU(), nn.Dropout(self.dropout),
            nn.Linear(self.cache, 1),
        )
        # Les "oui" sont rares : on leur donne plus de poids dans la perte.
        poids = (y == 0).sum() / (y == 1).sum().clamp(min=1)
        perte = nn.BCEWithLogitsLoss(pos_weight=poids)
        opt = torch.optim.AdamW(self.reseau_.parameters(), lr=self.lr, weight_decay=self.weight_decay)

        self.reseau_.train()
        for _ in range(self.epoques):
            ordre = torch.randperm(len(X))
            for lot in ordre.split(32):
                opt.zero_grad()
                perte(self.reseau_(X[lot]).squeeze(1), y[lot]).backward()
                opt.step()
        self.reseau_.eval()
        return self

    @torch.no_grad()
    def predict_proba(self, X):
        p = torch.sigmoid(self.reseau_(self._tenseur(X)).squeeze(1)).numpy()
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def construire(encodeur="tfidf", classifieur="logreg"):
    colonnes = make_pipeline(FunctionTransformer(_variables), DictVectorizer())
    if encodeur == "e5":
        texte = [E5()]
    else:
        opts = dict(sublinear_tf=True, strip_accents="unicode")
        texte = [
            make_pipeline(FunctionTransformer(_titres), TfidfVectorizer(ngram_range=(1, 2), **opts)),
            make_pipeline(FunctionTransformer(_descriptions), TfidfVectorizer(max_features=3000, max_df=0.6, **opts)),
        ]
    tete = ReseauTorch() if classifieur == "torch" else LogisticRegression(class_weight="balanced", max_iter=2000)
    return make_pipeline(make_union(*texte, colonnes), tete)
