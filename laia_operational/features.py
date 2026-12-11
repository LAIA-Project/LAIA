"""Shared joining of operational feature components for replay and serving."""
from laia_operational.context import CONTEXT_FEATURES, request_context_features
from laia_operational.priors import PRIOR_FEATURES, arrival_prior_features


def combine_batch_features(targets, base_features, schedules, arrivals, departures, *, priors=None):
    """Combine the same request-scoped components for replay and inference."""
    targets, base_features = list(targets), list(base_features)
    if len(targets) != len(base_features):
        raise ValueError("Targets and base features must be aligned")
    if priors is None:
        priors = arrival_prior_features(targets, arrivals)
    else:
        priors = list(priors)
    context = request_context_features(targets, schedules, departures)
    if len(priors) != len(targets) or len(context) != len(targets):
        raise ValueError("Operational features are not aligned with targets")
    result = []
    for base, prior, extra in zip(base_features, priors, context, strict=True):
        if (not isinstance(base, dict) or set(prior) != set(PRIOR_FEATURES)
                or set(extra) != set(CONTEXT_FEATURES)):
            raise ValueError("Operational feature contract differs from the expected schema")
        if set(base) & (set(prior) | set(extra)) or set(prior) & set(extra):
            raise ValueError("Operational feature names collide")
        result.append({**base, **prior, **extra})
    return result
