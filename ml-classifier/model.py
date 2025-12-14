"""
ML Error Classifier Model with Multiple Algorithms
Uses TF-IDF + Multiple classifiers for comparison:
- Random Forest
- Gradient Boosting  
- SVM (Support Vector Machine)
- Logistic Regression
- Decision Tree
"""

import os
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for server
import matplotlib.pyplot as plt
import seaborn as sns

# Model file paths
MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
CATEGORY_MODEL_PATH = os.path.join(MODEL_DIR, "category_model.joblib")
FIXABLE_MODEL_PATH = os.path.join(MODEL_DIR, "fixable_model.joblib")
PRIORITY_MODEL_PATH = os.path.join(MODEL_DIR, "priority_model.joblib")
BEST_MODEL_INFO_PATH = os.path.join(MODEL_DIR, "best_model_info.joblib")

# Available models for comparison
AVAILABLE_MODELS = {
    "random_forest": lambda: RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
    "gradient_boosting": lambda: GradientBoostingClassifier(n_estimators=100, random_state=42),
    "svm": lambda: SVC(kernel='rbf', probability=True, random_state=42),
    "logistic_regression": lambda: LogisticRegression(max_iter=1000, random_state=42, n_jobs=-1),
    "decision_tree": lambda: DecisionTreeClassifier(random_state=42, max_depth=10),
}

class ErrorClassifier:
    """
    ML-based error classifier that predicts:
    - Error category (syntax, runtime, test, dependency, config, network)
    - Whether error is auto-fixable
    - Priority level (high, medium, low)
    
    Supports multiple algorithms with performance comparison.
    """
    
    def __init__(self):
        self.category_model = None
        self.fixable_model = None
        self.priority_model = None
        self.best_model_name = "random_forest"
        self.model_scores = {}
        self._load_models()
    
    def _load_models(self):
        """Load pre-trained models if they exist."""
        try:
            if os.path.exists(CATEGORY_MODEL_PATH):
                self.category_model = joblib.load(CATEGORY_MODEL_PATH)
            if os.path.exists(FIXABLE_MODEL_PATH):
                self.fixable_model = joblib.load(FIXABLE_MODEL_PATH)
            if os.path.exists(PRIORITY_MODEL_PATH):
                self.priority_model = joblib.load(PRIORITY_MODEL_PATH)
            if os.path.exists(BEST_MODEL_INFO_PATH):
                info = joblib.load(BEST_MODEL_INFO_PATH)
                self.best_model_name = info.get("best_model", "random_forest")
                self.model_scores = info.get("scores", {})
        except Exception as e:
            print(f"Warning: Could not load models: {e}")
    
    def is_trained(self) -> bool:
        """Check if all models are trained."""
        return all([
            self.category_model is not None,
            self.fixable_model is not None,
            self.priority_model is not None
        ])
    
    def compare_models(self, texts: list, labels: list, task_name: str = "category", show_confusion_matrix: bool = True):
        """
        Compare all available models and return performance metrics.
        
        Args:
            texts: List of text samples
            labels: List of corresponding labels
            task_name: Name of the classification task
            show_confusion_matrix: Whether to display confusion matrix for each model
            
        Returns:
            Dict with model names and their scores
        """
        print(f"\n{'='*60}")
        print(f"Comparing Models for: {task_name}")
        print(f"{'='*60}")
        
        # Train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.2, random_state=42, stratify=labels
        )
        
        print(f"Training samples: {len(X_train)}, Test samples: {len(X_test)}")
        
        # Get unique labels for confusion matrix
        unique_labels = sorted(list(set(labels)))
        
        results = {}
        best_score = 0
        best_model_name = None
        best_pipeline = None
        confusion_matrices = {}
        
        for model_name, model_fn in AVAILABLE_MODELS.items():
            print(f"\n--- {model_name.upper()} ---")
            
            # Create pipeline
            pipeline = Pipeline([
                ('tfidf', TfidfVectorizer(ngram_range=(1, 3), max_features=1000)),
                ('clf', model_fn())
            ])
            
            # Train
            pipeline.fit(X_train, y_train)
            
            # Evaluate
            y_pred = pipeline.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            # Cross-validation
            cv_scores = cross_val_score(pipeline, texts, labels, cv=5)
            cv_mean = cv_scores.mean()
            cv_std = cv_scores.std()
            
            # Confusion Matrix
            cm = confusion_matrix(y_test, y_pred, labels=unique_labels)
            confusion_matrices[model_name] = cm
            
            print(f"Test Accuracy: {accuracy:.2%}")
            print(f"Cross-Val Accuracy: {cv_mean:.2%} (+/- {cv_std:.2%})")
            
            results[model_name] = {
                "test_accuracy": accuracy,
                "cv_mean": cv_mean,
                "cv_std": cv_std,
                "pipeline": pipeline,
                "confusion_matrix": cm
            }
            
            # Track best model
            if cv_mean > best_score:
                best_score = cv_mean
                best_model_name = model_name
                best_pipeline = pipeline
        
        # Summary table
        print(f"\n{'='*60}")
        print(f"MODEL COMPARISON SUMMARY - {task_name}")
        print(f"{'='*60}")
        print(f"{'Model':<25} {'Test Acc':>12} {'CV Mean':>12} {'CV Std':>10}")
        print("-" * 60)
        
        for name, data in sorted(results.items(), key=lambda x: x[1]['cv_mean'], reverse=True):
            marker = " ★ BEST" if name == best_model_name else ""
            print(f"{name:<25} {data['test_accuracy']:>11.2%} {data['cv_mean']:>11.2%} {data['cv_std']:>9.2%}{marker}")
        
        print("-" * 60)
        
        # Display confusion matrices
        if show_confusion_matrix:
            self._display_confusion_matrices(results, unique_labels, task_name)
        
        return results, best_model_name, best_pipeline
    
    def _display_confusion_matrices(self, results: dict, labels: list, task_name: str):
        """
        Display confusion matrices for all models in ASCII format.
        
        Args:
            results: Dict with model results including confusion matrices
            labels: List of class labels
            task_name: Name of the classification task
        """
        print(f"\n{'='*80}")
        print(f"CONFUSION MATRICES - {task_name}")
        print(f"{'='*80}")
        print("(Rows = Actual, Columns = Predicted)")
        print("Diagonal values = Correct predictions ✓")
        
        # Shorten labels for display if needed
        short_labels = []
        for lbl in labels:
            if isinstance(lbl, bool):
                short_labels.append("Yes" if lbl else "No")
            elif isinstance(lbl, str) and len(lbl) > 10:
                short_labels.append(lbl[:8] + "..")
            else:
                short_labels.append(str(lbl))
        
        for model_name in sorted(results.keys(), key=lambda x: results[x]['cv_mean'], reverse=True):
            cm = results[model_name]["confusion_matrix"]
            acc = results[model_name]["test_accuracy"]
            cv_mean = results[model_name]["cv_mean"]
            
            print(f"\n┌{'─'*60}┐")
            print(f"│ {model_name.upper():<40} Acc: {acc:.1%} (CV: {cv_mean:.1%}) │")
            print(f"├{'─'*60}┤")
            
            # Header row
            header = "│ Actual\\Pred │"
            for lbl in short_labels:
                header += f" {lbl:>8} │"
            print(header)
            print(f"├{'─'*13}┼" + "┼".join(["─"*10 for _ in short_labels]) + "┤")
            
            # Data rows
            for i, (row, actual_lbl) in enumerate(zip(cm, short_labels)):
                row_str = f"│ {actual_lbl:>11} │"
                for j, val in enumerate(row):
                    if i == j:  # Diagonal (correct predictions)
                        row_str += f" {val:>6} ✓ │"
                    else:
                        row_str += f" {val:>8} │" if val > 0 else f" {'·':>8} │"
                print(row_str)
            
            print(f"└{'─'*13}┴" + "┴".join(["─"*10 for _ in short_labels]) + "┘")
            
            # Per-class metrics
            print(f"\n  Per-class Performance:")
            for i, lbl in enumerate(labels):
                tp = cm[i, i]
                fn = cm[i, :].sum() - tp  # false negatives
                fp = cm[:, i].sum() - tp  # false positives
                precision = tp / (tp + fp) if (tp + fp) > 0 else 0
                recall = tp / (tp + fn) if (tp + fn) > 0 else 0
                f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
                print(f"    {str(lbl):<20} Precision: {precision:.1%}  Recall: {recall:.1%}  F1: {f1:.1%}")
        
        # Generate heatmap PNGs
        self._generate_heatmap_pngs(results, labels, task_name)
    
    def _generate_heatmap_pngs(self, results: dict, labels: list, task_name: str):
        """
        Generate heatmap confusion matrix PNG images for each model.
        
        Args:
            results: Dict with model results including confusion matrices
            labels: List of class labels
            task_name: Name of the classification task
        """
        # Create output directory
        output_dir = os.path.join(MODEL_DIR, "confusion_matrices")
        os.makedirs(output_dir, exist_ok=True)
        
        # Clean task name for filename
        task_clean = task_name.lower().replace(" ", "_").replace("-", "_")
        
        # Shorten labels for display
        display_labels = []
        for lbl in labels:
            if isinstance(lbl, bool):
                display_labels.append("Fixable" if lbl else "Not Fixable")
            elif isinstance(lbl, str):
                # Make labels more readable
                display_labels.append(lbl.replace("_", " ").title())
            else:
                display_labels.append(str(lbl))
        
        print(f"\n📊 Generating Heatmap PNGs...")
        
        # Sort models by performance
        sorted_models = sorted(results.keys(), key=lambda x: results[x]['cv_mean'], reverse=True)
        
        for rank, model_name in enumerate(sorted_models, 1):
            cm = results[model_name]["confusion_matrix"]
            acc = results[model_name]["test_accuracy"]
            cv_mean = results[model_name]["cv_mean"]
            
            # Create figure
            fig, ax = plt.subplots(figsize=(10, 8))
            
            # Create heatmap
            sns.heatmap(
                cm, 
                annot=True, 
                fmt='d', 
                cmap='Blues',
                xticklabels=display_labels,
                yticklabels=display_labels,
                ax=ax,
                cbar_kws={'label': 'Count'},
                annot_kws={'size': 12, 'weight': 'bold'}
            )
            
            # Style
            ax.set_xlabel('Predicted Label', fontsize=12, fontweight='bold')
            ax.set_ylabel('Actual Label', fontsize=12, fontweight='bold')
            
            # Title with metrics
            best_marker = " ★ BEST" if rank == 1 else ""
            ax.set_title(
                f'{model_name.upper()}{best_marker}\n'
                f'Test Accuracy: {acc:.1%} | Cross-Val: {cv_mean:.1%}',
                fontsize=14, 
                fontweight='bold',
                pad=20
            )
            
            # Rotate labels
            plt.xticks(rotation=45, ha='right')
            plt.yticks(rotation=0)
            
            # Tight layout
            plt.tight_layout()
            
            # Save PNG
            filename = f"{task_clean}_{model_name}.png"
            filepath = os.path.join(output_dir, filename)
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close(fig)
            
            print(f"   ✅ Saved: {filename}")
        
        # Generate combined comparison image
        self._generate_combined_heatmap(results, labels, display_labels, task_name, output_dir)
        
        print(f"\n📁 All heatmaps saved to: {output_dir}")
    
    def _generate_combined_heatmap(self, results: dict, labels: list, display_labels: list, task_name: str, output_dir: str):
        """Generate a combined image with all model confusion matrices."""
        
        sorted_models = sorted(results.keys(), key=lambda x: results[x]['cv_mean'], reverse=True)
        n_models = len(sorted_models)
        
        # Create figure with subplots
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        axes = axes.flatten()
        
        for idx, model_name in enumerate(sorted_models):
            if idx >= 6:  # Max 6 models
                break
                
            cm = results[model_name]["confusion_matrix"]
            acc = results[model_name]["test_accuracy"]
            cv_mean = results[model_name]["cv_mean"]
            ax = axes[idx]
            
            # Create heatmap
            sns.heatmap(
                cm, 
                annot=True, 
                fmt='d', 
                cmap='Blues',
                xticklabels=display_labels,
                yticklabels=display_labels,
                ax=ax,
                cbar=False,
                annot_kws={'size': 9}
            )
            
            best_marker = " ★" if idx == 0 else ""
            ax.set_title(f'{model_name.upper()}{best_marker}\nAcc: {acc:.1%} (CV: {cv_mean:.1%})', fontsize=10, fontweight='bold')
            ax.set_xlabel('Predicted', fontsize=8)
            ax.set_ylabel('Actual', fontsize=8)
            ax.tick_params(axis='both', labelsize=7)
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # Hide unused subplots
        for idx in range(n_models, 6):
            axes[idx].axis('off')
        
        # Main title
        fig.suptitle(f'Model Comparison - {task_name}', fontsize=16, fontweight='bold', y=1.02)
        
        plt.tight_layout()
        
        # Save
        task_clean = task_name.lower().replace(" ", "_").replace("-", "_")
        filepath = os.path.join(output_dir, f"{task_clean}_comparison.png")
        plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)
        
        print(f"   ✅ Saved: {task_clean}_comparison.png (combined)")

    def train(self, training_data: list, compare_all: bool = True):
        """
        Train all classification models.
        
        Args:
            training_data: List of dicts with 'text', 'category', 'fixable', 'priority'
            compare_all: Whether to compare all models
        """
        texts = [d["text"] for d in training_data]
        categories = [d["category"] for d in training_data]
        fixable = [d["fixable"] for d in training_data]
        priorities = [d["priority"] for d in training_data]
        
        model_scores = {}
        
        # Compare and train category classifier
        if compare_all:
            results, best_name, best_pipeline = self.compare_models(texts, categories, "Category Classification")
            self.category_model = best_pipeline
            model_scores["category"] = {k: {"cv_mean": v["cv_mean"], "test_acc": v["test_accuracy"]} 
                                        for k, v in results.items()}
            self.best_model_name = best_name
        else:
            print("Training category classifier with Random Forest...")
            self.category_model = Pipeline([
                ('tfidf', TfidfVectorizer(ngram_range=(1, 3), max_features=1000)),
                ('clf', RandomForestClassifier(n_estimators=100, random_state=42))
            ])
            self.category_model.fit(texts, categories)
        
        # Compare and train fixable classifier
        if compare_all:
            results, _, best_pipeline = self.compare_models(texts, fixable, "Fixable Classification")
            self.fixable_model = best_pipeline
            model_scores["fixable"] = {k: {"cv_mean": v["cv_mean"], "test_acc": v["test_accuracy"]} 
                                       for k, v in results.items()}
        else:
            print("Training fixable classifier...")
            self.fixable_model = Pipeline([
                ('tfidf', TfidfVectorizer(ngram_range=(1, 3), max_features=1000)),
                ('clf', RandomForestClassifier(n_estimators=100, random_state=42))
            ])
            self.fixable_model.fit(texts, fixable)
        
        # Train priority classifier (simpler, often doesn't need comparison)
        print("\nTraining priority classifier...")
        self.priority_model = Pipeline([
            ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=500)),
            ('clf', RandomForestClassifier(n_estimators=100, random_state=42))
        ])
        self.priority_model.fit(texts, priorities)
        
        # Save models and info
        self._save_models()
        self.model_scores = model_scores
        
        # Save best model info
        joblib.dump({
            "best_model": self.best_model_name,
            "scores": model_scores
        }, BEST_MODEL_INFO_PATH)
        
        print("\n✅ All models trained and saved!")
    
    def _save_models(self):
        """Save trained models to disk."""
        joblib.dump(self.category_model, CATEGORY_MODEL_PATH)
        joblib.dump(self.fixable_model, FIXABLE_MODEL_PATH)
        joblib.dump(self.priority_model, PRIORITY_MODEL_PATH)
    
    def predict(self, error_log: str) -> dict:
        """
        Classify an error log.
        
        Args:
            error_log: The error log text to classify
            
        Returns:
            Dict with category, fixable, priority, and confidence
        """
        if not self.is_trained():
            return {
                "category": "unknown",
                "fixable": False,
                "priority": "medium",
                "confidence": 0.0,
                "error": "Models not trained"
            }
        
        # Get predictions
        category = self.category_model.predict([error_log])[0]
        fixable = self.fixable_model.predict([error_log])[0]
        priority = self.priority_model.predict([error_log])[0]
        
        # Get confidence (probability of predicted class)
        category_proba = np.max(self.category_model.predict_proba([error_log]))
        fixable_proba = np.max(self.fixable_model.predict_proba([error_log]))
        
        # Average confidence
        confidence = (category_proba + fixable_proba) / 2
        
        return {
            "category": category,
            "fixable": bool(fixable),
            "priority": priority,
            "confidence": round(float(confidence), 3),
            "model_used": self.best_model_name
        }
    
    def evaluate(self, test_data: list):
        """Evaluate model performance on test data."""
        texts = [d["text"] for d in test_data]
        categories = [d["category"] for d in test_data]
        
        predictions = self.category_model.predict(texts)
        print("\nCategory Classification Report:")
        print(classification_report(categories, predictions))
        
        print("\nConfusion Matrix:")
        cm = confusion_matrix(categories, predictions)
        print(cm)


# Global classifier instance
_classifier = None

def get_classifier() -> ErrorClassifier:
    """Get or create the global classifier instance."""
    global _classifier
    if _classifier is None:
        _classifier = ErrorClassifier()
    return _classifier
