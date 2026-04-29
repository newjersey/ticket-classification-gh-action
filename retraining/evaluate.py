# retraining/evaluate.py — evaluates the trained model against the held-out test set.
# Run this after build_dataset_test.py and train.py to see how well the model performs
# before deciding whether to deploy it. Prints precision and recall for Routine and
# Non-Routine separately so you can see if the model is biased toward one class.
#
# Step 1: Load the KNN model saved by train.py
# Step 2: Evaluate on testing_data.csv (proper ground truth, never seen in training)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from sklearn.metrics import precision_score, recall_score
from api.model import load_model, get_st_model

TESTING_DATA = "testing_data.csv"
MODEL_PATH = "testing/model/knn_model.pkl"

def main():
    knn = load_model(MODEL_PATH)

    test_df = pd.read_csv(TESTING_DATA)

    # Encode test tickets using the shared ST model from api/model.py — same model
    # and config (nomic-embed-text-v1.5, max_seq_length=512) that the pipeline uses
    # at classification time, so evaluation reflects real-world prediction behaviour.
    x_test = get_st_model().encode(test_df["text"].tolist(), batch_size=8)
    y_test = test_df["status"]  # ground truth labels

    # Predict labels for every ticket in the test set
    y_pred = knn.predict(x_test)

    print("=" * 60)
    print("TEST SET EVALUATION")
    print(f"  Total test tickets:  {len(test_df)}")
    print(f"  Routine (1):      {(y_test == 1).sum()}")
    print(f"  Non-Routine (0):  {(y_test == 0).sum()}")
    print()

    # Compute precision and recall separately for each class by comparing
    # y_test (ground truth) and y_pred (predicted labels) without averaging
    precision = precision_score(y_test, y_pred, average=None, labels=[0, 1])
    recall    = recall_score(y_test, y_pred, average=None, labels=[0, 1])

    print(f"{'':20} {'precision':>10} {'recall':>10}")
    print(f"{'non-routine':20} {precision[0]:>10.2f} {recall[0]:>10.2f}")
    print(f"{'routine':20} {precision[1]:>10.2f} {recall[1]:>10.2f}")

if __name__ == "__main__":
    main()
