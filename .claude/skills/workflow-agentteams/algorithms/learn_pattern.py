#!/usr/bin/env python3
"""
Pattern Learning - Learn optimal topologies from historical runs

Trains decision tree classifier on task features → topology outcomes
to predict optimal initial topology for future tasks.
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional

try:
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.model_selection import cross_val_score
    import joblib
except ImportError:
    print("ERROR: scikit-learn not installed. Run: pip install scikit-learn joblib", file=sys.stderr)
    sys.exit(1)


def extract_features(task_features: Dict[str, Any]) -> List[float]:
    """
    Extract feature vector from task features.

    Features:
    - num_subtasks
    - avg_coupling
    - max_coupling
    - complexity_score
    - parallelizability
    """
    return [
        float(task_features.get('num_subtasks', 0)),
        float(task_features.get('avg_coupling', 0.0)),
        float(task_features.get('max_coupling', 0.0)),
        float(task_features.get('complexity_score', 0)),
        float(task_features.get('parallelizability', 0.5))
    ]


def record_pattern(
    task_features: Dict[str, Any],
    topology_history: List[Dict[str, Any]],
    outcome: Dict[str, Any],
    output_path: str
) -> Dict[str, Any]:
    """
    Record a successful pattern for learning.

    Args:
        task_features: Task characteristics
        topology_history: Evolution of topology during run
        outcome: Run outcome metrics
        output_path: Where to save pattern

    Returns:
        Pattern record
    """
    # Determine final topology
    if topology_history:
        final_topology = topology_history[-1]
    else:
        final_topology = {"structure": "peer_to_peer", "agent_count": 0}

    pattern = {
        "task_features": task_features,
        "topology_evolution": topology_history,
        "final_topology": {
            "structure": final_topology.get('structure', 'peer_to_peer'),
            "coordinator_spawned": any(
                step.get('structure') in ['hub_and_spoke', 'hierarchical']
                for step in topology_history
            ),
            "coordinator_split": any(
                step.get('structure') == 'hierarchical'
                for step in topology_history
            ),
            "final_agent_count": final_topology.get('agent_count', 0)
        },
        "outcome": outcome,
        "recorded_at": outcome.get('timestamp', '')
    }

    # Save pattern
    with open(output_path, 'w') as f:
        json.dump(pattern, f, indent=2)

    return pattern


def load_all_patterns(patterns_dir: str) -> List[Dict[str, Any]]:
    """
    Load all pattern files from directory.

    Returns:
        List of pattern records
    """
    patterns_path = Path(patterns_dir)
    if not patterns_path.exists():
        return []

    patterns = []
    for pattern_file in patterns_path.glob('pattern-*.json'):
        try:
            with open(pattern_file) as f:
                pattern = json.load(f)
                patterns.append(pattern)
        except Exception as e:
            print(f"Warning: Failed to load {pattern_file}: {e}", file=sys.stderr)

    return patterns


def train_topology_predictor(patterns: List[Dict[str, Any]], model_path: str) -> Optional[Dict[str, Any]]:
    """
    Train decision tree classifier on patterns.

    Args:
        patterns: List of pattern records
        model_path: Where to save trained model

    Returns:
        Training report with accuracy metrics
    """
    if len(patterns) < 5:
        return {
            "status": "insufficient_data",
            "reason": f"Need at least 5 patterns, have {len(patterns)}",
            "model_saved": False
        }

    # Extract features and labels
    X = []
    y = []

    for pattern in patterns:
        features = extract_features(pattern['task_features'])
        label = pattern['final_topology']['structure']

        X.append(features)
        y.append(label)

    # Train classifier
    clf = DecisionTreeClassifier(
        max_depth=4,
        min_samples_split=2,
        random_state=42
    )
    clf.fit(X, y)

    # Cross-validation score (if enough data)
    cv_scores = None
    if len(patterns) >= 10:
        cv_scores = cross_val_score(clf, X, y, cv=min(5, len(patterns) // 2))

    # Save model
    joblib.dump(clf, model_path)

    # Get feature importances
    feature_names = [
        'num_subtasks',
        'avg_coupling',
        'max_coupling',
        'complexity_score',
        'parallelizability'
    ]
    importances = dict(zip(feature_names, clf.feature_importances_.tolist()))

    return {
        "status": "trained",
        "model_saved": True,
        "model_path": model_path,
        "training_data": {
            "num_patterns": len(patterns),
            "unique_topologies": list(set(y))
        },
        "accuracy": {
            "training_score": clf.score(X, y),
            "cv_scores": cv_scores.tolist() if cv_scores is not None else None,
            "cv_mean": float(cv_scores.mean()) if cv_scores is not None else None
        },
        "feature_importances": {
            k: round(v, 3) for k, v in sorted(importances.items(), key=lambda x: x[1], reverse=True)
        }
    }


def predict_topology(task_features: Dict[str, Any], model_path: str) -> Dict[str, Any]:
    """
    Predict optimal topology for new task.

    Args:
        task_features: Task characteristics
        model_path: Path to trained model

    Returns:
        Prediction with confidence
    """
    model_file = Path(model_path)

    if not model_file.exists():
        return {
            "prediction": "peer_to_peer",
            "confidence": 0.0,
            "reason": "No trained model available - using default",
            "model_available": False
        }

    # Load model
    clf = joblib.load(model_path)

    # Extract features
    features = extract_features(task_features)

    # Predict
    prediction = clf.predict([features])[0]

    # Get confidence (probability if available)
    try:
        probabilities = clf.predict_proba([features])[0]
        confidence = float(max(probabilities))
        class_probabilities = {
            cls: float(prob)
            for cls, prob in zip(clf.classes_, probabilities)
        }
    except:
        confidence = 1.0 / len(clf.classes_)  # Uniform fallback
        class_probabilities = {}

    return {
        "prediction": prediction,
        "confidence": round(confidence, 2),
        "reason": f"Predicted from {clf.n_features_in_} features",
        "model_available": True,
        "class_probabilities": {k: round(v, 2) for k, v in class_probabilities.items()}
    }


def main():
    parser = argparse.ArgumentParser(
        description="Learn topology patterns and make predictions"
    )
    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Record command
    record_parser = subparsers.add_parser('record', help='Record a new pattern')
    record_parser.add_argument('--task-features', required=True, help='Path to task-features.json')
    record_parser.add_argument('--topology-history', required=True, help='Path to topology history')
    record_parser.add_argument('--outcome', required=True, help='Path to outcome.json')
    record_parser.add_argument('--output', required=True, help='Path to save pattern')

    # Train command
    train_parser = subparsers.add_parser('train', help='Train predictor from patterns')
    train_parser.add_argument('--patterns-dir', required=True, help='Directory with pattern files')
    train_parser.add_argument('--model', required=True, help='Path to save model')
    train_parser.add_argument('--report', help='Path to save training report')

    # Predict command
    predict_parser = subparsers.add_parser('predict', help='Predict topology for new task')
    predict_parser.add_argument('--task-features', required=True, help='Path to task-features.json')
    predict_parser.add_argument('--model', required=True, help='Path to trained model')
    predict_parser.add_argument('--output', help='Path to save prediction')

    parser.add_argument('--verbose', action='store_true', help='Print detailed output')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Execute command
    if args.command == 'record':
        # Load inputs
        with open(args.task_features) as f:
            task_features = json.load(f)
        with open(args.topology_history) as f:
            topology_history = json.load(f)
        with open(args.outcome) as f:
            outcome = json.load(f)

        # Record pattern
        pattern = record_pattern(task_features, topology_history, outcome, args.output)

        if args.verbose:
            print(f"✓ Pattern recorded: {args.output}")
            print(f"  Final topology: {pattern['final_topology']['structure']}")
            print(f"  Agent count: {pattern['final_topology']['final_agent_count']}")
            print(f"  Success: {outcome.get('success', False)}")

    elif args.command == 'train':
        # Load patterns
        patterns = load_all_patterns(args.patterns_dir)

        if args.verbose:
            print(f"Loaded {len(patterns)} patterns from {args.patterns_dir}")

        # Train model
        report = train_topology_predictor(patterns, args.model)

        # Save report if requested
        if args.report:
            with open(args.report, 'w') as f:
                json.dump(report, f, indent=2)

        if args.verbose:
            print(f"\n✓ Training complete")
            print(f"  Status: {report['status']}")
            if report['model_saved']:
                print(f"  Model saved: {args.model}")
                print(f"  Training accuracy: {report['accuracy']['training_score']:.2%}")
                if report['accuracy']['cv_mean']:
                    print(f"  CV accuracy: {report['accuracy']['cv_mean']:.2%}")
                print(f"\n  Feature importances:")
                for feature, importance in report['feature_importances'].items():
                    print(f"    {feature}: {importance:.3f}")

    elif args.command == 'predict':
        # Load task features
        with open(args.task_features) as f:
            task_features = json.load(f)

        # Predict
        prediction = predict_topology(task_features, args.model)

        # Save if requested
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(prediction, f, indent=2)

        if args.verbose:
            print(f"✓ Prediction complete")
            print(f"  Predicted topology: {prediction['prediction']}")
            print(f"  Confidence: {prediction['confidence']:.0%}")
            if prediction.get('class_probabilities'):
                print(f"\n  Class probabilities:")
                for cls, prob in sorted(prediction['class_probabilities'].items(), key=lambda x: x[1], reverse=True):
                    print(f"    {cls}: {prob:.0%}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
