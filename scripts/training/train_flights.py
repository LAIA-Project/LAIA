"""Train a bounded flight baseline on train only; report validation only.

The protected test period is never labeled, scored or selected on by this command.
Use a new output directory; existing artifacts are never overwritten.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import time

import joblib

from laia_flights.data import development_sample
from laia_flights.features import FROZEN_PROFILE, load_config, with_profile
from laia_flights.models.predictor import fit_baseline


def source_state():
    """Return (commit, dirty). Delivery's container has no Git, so it passes LAIA_SOURCE_SHA."""
    if os.environ.get('LAIA_SOURCE_SHA'):
        return os.environ['LAIA_SOURCE_SHA'], False
    return (subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
            bool(subprocess.check_output(['git', 'status', '--porcelain'])))


def train(paths, output, config, model='logistic', limit=10000):
    """Prepare disjoint development samples, fit once and export a complete run.

    This is a local baseline command. It neither opens final-test outcomes nor
    promotes a registry model; downstream serving must use the exported config
    and learned estimator together.
    """
    from laia_flights.training.evaluation import evaluate
    output = Path(output)
    if output.exists():
        raise ValueError('Use a new output directory')
    start = time.monotonic()
    source_sha, source_dirty = source_state()
    samples, counts = development_sample(paths, config, max_per_split=limit)
    if any(not samples[name] for name in ('train', 'validation')):
        raise ValueError('Both train and validation data are required; no test fallback')
    train_rows = [s['record'] for s in samples['train']]
    train_labels = [s['label'] for s in samples['train']]
    predictor = fit_baseline(train_rows, train_labels, config, model)
    # Validation measures this fitted model; it must not update its vocabulary,
    # scaler or coefficients. The sampler has already withheld test outcomes.
    rows = [s['record'] for s in samples['validation']]
    labels = [s['label'] for s in samples['validation']]
    metrics = evaluate(predictor, rows, labels)
    report = dict(model=model, profile=predictor.config['active_profile'],
                  config_sha256=predictor.config_hash, configuration=predictor.config,
                  hyperparameters=predictor.estimator.steps[-1][1].get_params(deep=False),
                  seed=42, max_per_split=limit, counts=counts,
                  sample_support={name: dict(Counter(s['label'] for s in values))
                                  for name, values in samples.items()},
                  validation=metrics,
                  elapsed_seconds=time.monotonic() - start,
                  source_sha=source_sha, source_dirty=source_dirty,
                  input_paths=[str(p) for p in paths], test_evaluated=False)
    from scripts.data.download_bts import sha256
    # A Git SHA alone cannot reproduce an uncommitted experiment. Include the
    # dirty flag and implementation/config/data hashes for honest local lineage.
    report['input_sha256'] = {str(p): sha256(p) for p in paths}
    root = Path(__file__).resolve().parents[2]
    source_files = [*sorted((root / 'laia_flights').rglob('*.py')),
                    root / 'scripts/training/train_flights.py']
    report['source_file_sha256'] = {str(p.relative_to(root)):sha256(p) for p in source_files}
    output.mkdir(parents=True)
    # Save the full raw-record predictor, not just its final classifier: serving
    # needs identical deterministic extraction and fitted preprocessing state.
    joblib.dump(predictor, output / 'predictor.joblib')
    report['predictor_sha256'] = sha256(output / 'predictor.joblib')
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    (output / 'feature_config.json').write_text(json.dumps(predictor.config, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--profile', choices=(FROZEN_PROFILE, 'numeric', 'textual', 'cyclical', 'cyclical_with_arrival'))
    parser.add_argument('--model', choices=('dummy', 'logistic'), default='logistic')
    parser.add_argument('--limit', type=int, default=10000)
    args = parser.parse_args()
    config = load_config(args.config) if args.config else load_config()
    if args.profile:
        config = with_profile(config, args.profile)
    result = train(args.data, args.output, config, args.model, args.limit)
    print(json.dumps(result['validation'], indent=2))
