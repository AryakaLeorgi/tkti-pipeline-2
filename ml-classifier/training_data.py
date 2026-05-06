"""
Training data for error classification model.
EXTRA LARGE DATASET - 350+ samples for maximum accuracy.
"""
import csv
import os

def load_training_data():
    """Load training data from CSV file."""
    data = []
    csv_path = os.path.join(os.path.dirname(__file__), 'training_data.csv')
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert string representation of boolean back to actual boolean
            row['fixable'] = row['fixable'].lower() == 'true'
            data.append(row)
    return data

# Load data once when module is imported
TRAINING_DATA = load_training_data()

def get_all_training_data():
    """Return all training data."""
    return TRAINING_DATA

def get_category_counts():
    """Return count of samples per category."""
    counts = {}
    for d in TRAINING_DATA:
        cat = d["category"]
        counts[cat] = counts.get(cat, 0) + 1
    return counts
