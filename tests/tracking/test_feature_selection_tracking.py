import json
from types import SimpleNamespace

from scripts.tracking.mlflow_tracking import ExperimentTracking


class Client:
    def __init__(self):
        self.calls = []
        self.next_run = 0

    def get_experiment_by_name(self, name):
        return SimpleNamespace(experiment_id='1')

    def create_run(self, experiment_id, tags):
        self.next_run += 1
        run_id = f'{self.next_run:032x}'
        self.calls.append(('create_run', run_id, tags))
        return SimpleNamespace(info=SimpleNamespace(run_id=run_id))

    def log_param(self, run_id, key, value):
        self.calls.append(('param', run_id, key, value))

    def log_metric(self, run_id, key, value):
        self.calls.append(('metric', run_id, key, value))

    def log_artifact(self, run_id, path, artifact_path=None):
        self.calls.append(('artifact', run_id, str(path), artifact_path))

    def set_terminated(self, run_id, status):
        self.calls.append(('terminated', run_id, status))


def _scores():
    return {
        'policy_version': 1,
        'sources': [{
            'source': 'DISTANCE', 'block_effects': [0.2, 0.3],
            'mean_points': 75, 'sample_sd_points': 10, 'stability_points': 65,
            'total_score': 70,
        }, {
            'source': 'DEST', 'block_effects': [0.4, 0.5],
            'mean_points': 50, 'sample_sd_points': 5, 'stability_points': 45,
            'total_score': 47.5,
        }],
        'blocks': [{
            'block': 1,
            'sources': {
                'DISTANCE': {
                    'points': 75, 'statistic_family': 'numeric', 'effect_size': 0.2,
                    'logical_components': [{'coordinates': [{'effect_size': 0.2}]}],
                },
                'DEST': {
                    'points': 50, 'statistic_family': 'categorical', 'effect_size': 0.4,
                    'sparse_warning': True,
                    'logical_components': [{'coordinates': [{
                        'cramers_v': 0.6, 'effect_size': 0.4,
                    }]}],
                },
            },
        }],
    }


def _selection():
    return {
        'policy_path': 'configs/training/feature-selection-policy.json',
        'policy_sha256': 'a' * 64, 'selected_k': 2,
        'selected_sources': ['DISTANCE', 'DEST'],
        'source_scores': _scores(),
        'policy': {'version': 1, 'n_blocks': 2},
        'provenance': {'input_scope': 'fixture'},
        'inner_search': {'feature_count_curve': {
            '1': {'best_macro_f1': 0.4}, '2': {'best_macro_f1': 0.5},
        }},
    }


def _report():
    selection = _selection()
    trial = dict(index=0, selected_k=2, scores={'macro_f1': 0.5},
                 folds=[{'fold': 1, 'scores': {'macro_f1': 0.5}}])
    return {
        'name': 'logistic/source-selection', 'seed': 42, 'status': 'evaluated',
        'settings': {'feature_selection': {
            key: selection[key] for key in
            ('policy_path', 'policy_sha256', 'policy', 'provenance')
        }},
        'scores': {'macro_f1': 0.5},
        'folds': [{
            'fold': 1, 'scores': {'macro_f1': 0.5},
            'search': {
                'candidates': [trial],
                'feature_count_curve': {
                    '1': {'best_macro_f1': 0.4}, '2': {'best_macro_f1': 0.5},
                },
            },
            'feature_selection': selection,
        }],
        'feature_selection': selection,
        'score_std': {'macro_f1': 0.01}, 'hyperparameters': {'C': 1},
        'config_sha256': 'b' * 64, 'experiment_sha256': 'c' * 64,
        'final_refit_seed': 42, 'refit_rows': 100,
    }


def test_mlflow_candidate_and_winner_log_exact_scores_curves_frequency_and_policy(
        tmp_path, monkeypatch):
    client = Client()
    tracker = ExperimentTracking(client, 'flight', 'd' * 40, 'r42')
    monkeypatch.setattr(
        tracker, 'publish',
        lambda run_id, output, model_name: dict(
            run_id=run_id, model_name=model_name, model_version='1'))
    candidate_path = tmp_path / 'candidate.json'
    candidate_path.write_text(json.dumps(_report()))
    candidate_run = tracker.candidate(
        candidate_path, {'experiment_sha256': 'c' * 64})
    assert ('param', candidate_run, 'feature_selection_policy_sha256', 'a' * 64) in client.calls
    assert ('param', candidate_run, 'feature_selection_policy_path',
            'configs/training/feature-selection-policy.json') in client.calls
    assert ('metric', candidate_run,
            'outer_1.feature_selection.source.DISTANCE.total_score', 70) in client.calls
    assert ('metric', candidate_run,
            'outer_1.feature_selection.block_1.source.DEST.corrected_cramers_v', 0.4) in client.calls
    assert ('metric', candidate_run,
            'outer_1.feature_count_curve.top_2.best_macro_f1', 0.5) in client.calls
    assert ('artifact', candidate_run, str(candidate_path), 'reports') in client.calls
    assert ('artifact', candidate_run,
            'configs/training/feature-selection-policy.json', 'selection/policy') in client.calls

    run_root = tmp_path / 'run'
    selected = run_root / 'selected'
    selected.mkdir(parents=True)
    final_report = _report()
    final_report['feature_selection']['inner_search'] = {
        'feature_count_curve': {
            '1': {'best_macro_f1': 0.4}, '2': {'best_macro_f1': 0.5},
        }}
    report_path = selected / 'report.json'
    report_path.write_text(json.dumps(final_report))
    (run_root / 'experiment.json').write_text('{}')
    (run_root / 'ranking.csv').write_text('name\n')
    (run_root / 'feature-selection-summary.json').write_text(json.dumps({
        'version': 1, 'policy': {'policy_sha256': 'a' * 64},
        'procedures': {'logistic/source-selection': {
            'selected_source_frequency': {'DISTANCE': 0.8, 'DEST': 0.6},
            'feature_count_curve': {'2': {'mean_macro_f1': 0.5}},
        }},
    }))
    tracker.winner(selected, 'flight-delay-model')
    final_run = next(call[1] for call in client.calls
                     if call[0] == 'create_run' and call[1] != candidate_run)
    assert ('metric', final_run, 'feature_selection.source.DISTANCE.total_score', 70) in client.calls
    assert ('metric', final_run,
            'selection_frequency.logistic/source-selection.DISTANCE', 0.8) in client.calls
    assert ('metric', final_run,
            'selection_curve.logistic/source-selection.top_2.macro_f1', 0.5) in client.calls
    assert ('artifact', final_run, str(run_root / 'feature-selection-summary.json'),
            'selection') in client.calls
    assert ('artifact', final_run,
            'configs/training/feature-selection-policy.json', 'selection/policy') in client.calls
