# retraining/train.py — trains the KNN classifier on training_data.csv and saves
# the model to disk. Run this after build_dataset.py (or build_dataset_test.py)
# whenever the model needs to be retrained on new feedback data.
# The saved knn_model.pkl is then committed to the repo and used by api/model.py
# to classify new tickets.

import pandas as pd
import pickle
import os
from sentence_transformers import SentenceTransformer
from sklearn.neighbors import KNeighborsClassifier

TRAINING_DATA = "training_data.csv"
MODEL_DIR = "testing/model"

def main():
    # Read training data — columns are text (ticket content) and status (1=Routine, 0=Non-Routine)
    df = pd.read_csv(TRAINING_DATA)

    # Load nomic-embed-text-v1.5 which encodes text into dense 768-dimensional embeddings
    # that capture semantic meaning. Two tickets with similar intent cluster together
    # regardless of exact word choice, which is what KNN needs to work well.
    st_model = SentenceTransformer('nomic-ai/nomic-embed-text-v1.5', trust_remote_code=True)
    st_model.max_seq_length = 512

    # Encode all ticket texts into embeddings
    X = st_model.encode(df['text'].tolist(), batch_size=8)

    x_train, y_train = X, df['status']

    # k=3: each ticket is classified by majority vote of its 3 nearest neighbours.
    # Odd k avoids ties. Cosine distance works well for sentence embeddings since
    # it measures directional similarity rather than magnitude.
    knn = KNeighborsClassifier(n_neighbors=3, metric="cosine")
    knn.fit(x_train, y_train)

    os.makedirs(MODEL_DIR, exist_ok=True)

    # Save the KNN model — this is what gets committed to the repo and loaded by
    # api/model.py at classification time. The pickle already stores the training
    # embeddings internally so no separate .npy file is needed.
    with open(f"{MODEL_DIR}/knn_model.pkl", "wb") as f:
        pickle.dump(knn, f)

    print(f"Model saved to {MODEL_DIR}/")

if __name__ == "__main__":
    main()
