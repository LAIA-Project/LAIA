"""Deterministic validation-artifact selection and all-seed audit statistics."""
import math
from statistics import stdev

BEST_VALIDATION = 'best_validation'
LEGACY = 'all_seeds_mean'
RULE = ['macro_f1_desc', 'delay_precision_desc', 'severe_recall_desc', 'seed_asc']
METRICS = {'macro_f1', 'delay_precision', 'delay_recall', 'delay_f0_5',
           'severe_precision', 'severe_recall', 'accuracy'}


def policy(experiment):
    return experiment.get('selection', {}).get('seed_policy', LEGACY)


def validate_scores(members):
    for member in members:
        scores = member['scores']
        if set(scores) != METRICS or any(isinstance(value, bool) or not isinstance(value, (int, float)) or
                not math.isfinite(value) or not 0 <= value <= 1 for value in scores.values()):
            raise ValueError('Invalid per-seed validation metrics')


def selected_member(finalist):
    members = finalist['members']
    validate_scores(members)
    return min(members, key=lambda member: (-member['scores']['macro_f1'],
        -member['scores']['delay_precision'], -member['scores']['severe_recall'], member['seed']))


def selection_record(finalist):
    member = selected_member(finalist)
    return dict(seed=member['seed'], sha256=member['sha256'])


def validation_std(finalist):
    validate_scores(finalist['members'])
    return {key: stdev([member['scores'][key] for member in finalist['members']]) for key in sorted(METRICS)}


def vm_members(manifest, finalist):
    if manifest.get('seed_policy', LEGACY) == BEST_VALIDATION:
        selected = finalist['selected_member']
        return [next(member for member in finalist['members'] if member['seed'] == selected['seed'])]
    return finalist['members']
