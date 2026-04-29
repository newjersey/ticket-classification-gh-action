# retraining/build_dataset_test.py — reads the ticket JSONs in tickets/ and produces both
# training_data.csv and testing_data.csv using an 80/20 split. Used when you want to
# evaluate how well the model performs on unseen data before deciding whether to retrain.
# For production retraining without evaluation, use build_dataset.py instead.

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.features import load_tickets
from sklearn.model_selection import train_test_split

TRAIN_OUTPUT = "training_data.csv"
TEST_OUTPUT = "testing_data.csv"

def main():
    df = load_tickets()
    # Just printing the sum of usable routine and non-routine tickets
    print(f"Total usable tickets: {len(df)} ({df['status'].sum()} Routine, {(df['status'] == 0).sum()} Non-Routine)")

    # Divides the train/test data set into 80/20. Random_state fixes the shuffle so the split is
    # identical every run, ensures results change only from code changes, not random variation in data!
    # Stratify just ensures that the ratio is maintained through the training and testing dataset
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42, stratify=df['status'])

    # Saves the files to file_paths and index=False stops useless row numbers
    train_df.to_csv(TRAIN_OUTPUT, index=False)
    test_df.to_csv(TEST_OUTPUT, index=False)

    print(f"Train: {len(train_df)} rows → {TRAIN_OUTPUT}")
    print(f"Test:  {len(test_df)} rows → {TEST_OUTPUT}")

if __name__ == "__main__":
    main()
