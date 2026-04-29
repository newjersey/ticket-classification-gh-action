# api/model.py — shared model loading and prediction logic used by the pipeline and retraining layer.
# load_model() loads the KNN classifier from disk.
# get_st_model() returns the shared SentenceTransformer instance, loading it on first call.
# predict() classifies a single ticket text and returns "Routine" or "Non-Routine".

import pickle
from sentence_transformers import SentenceTransformer

ST_MODEL_NAME = 'nomic-ai/nomic-embed-text-v1.5'

# Module-level singleton for the SentenceTransformer. None until get_st_model() is first
# called, then reused for every subsequent call in the same process. Avoids reloading
# ~550MB of weights on every predict() call.
_st_model = None


def get_st_model():
    # Lazy initialization — load the model on first use and cache it at module level.
    # trust_remote_code=True is required by nomic-embed-text-v1.5 which ships custom
    # pooling code. max_seq_length caps input at 512 tokens to keep memory usage predictable.
    global _st_model
    if _st_model is None:
        _st_model = SentenceTransformer(ST_MODEL_NAME, trust_remote_code=True)
        _st_model.max_seq_length = 512
    return _st_model


def load_model(model_path):
    # Load the pre-trained KNN classifier from its pickle file.
    with open(model_path, "rb") as f:
        knn = pickle.load(f)
    return knn


def predict(text, knn):
    # Encode the ticket text into a dense embedding using the shared ST model,
    # then run KNN classification. Returns "Routine" (label 1) or "Non-Routine" (label 0).
    embedding = get_st_model().encode([text])
    prediction = knn.predict(embedding)[0]
    return "Routine" if prediction == 1 else "Non-Routine"
