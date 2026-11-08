"""Generate the local API contract from the same configured raw-input schema."""
from laia_flights.features import input_fields


def openapi_document(config):
    """Generate request/response documentation from the active feature contract.

    Semantic checks such as calendar validity and HHMM minute bounds still run
    in the shared validator; OpenAPI field bounds alone cannot express them all.
    """
    properties = {}
    requirements = []
    for name in input_fields(config):
        field = config['fields'][name]
        kind = field['type']
        spec = dict(type={'date':'string', 'hhmm':'integer'}.get(kind, kind),
                    description=field['reason'])
        for key in ('minimum', 'maximum', 'pattern'):
            if key in field:
                spec[key] = field[key]
        if kind == 'date':
            spec.update(format='date', pattern=r'^\d{4}-\d{2}-\d{2}$')
        if kind == 'hhmm':
            spec.update(minimum=0, maximum=2359,
                        description=spec['description'] + ' Integral HHMM; minute part <60; 2400 rejected.')
        properties[name] = spec
        aliases = field.get('aliases', [])
        for alias in aliases:
            properties[alias] = dict(spec, description='Alias for ' + name + '. ' + spec['description'])
        # Exactly one spelling must be present. With two aliases supplied, both
        # alternatives match and oneOf rejects the ambiguous record.
        requirements.append(dict(oneOf=[dict(required=[alias]) for alias in [name, *aliases]]))
    row_schema = dict(type='object', allOf=requirements, properties=properties,
                      additionalProperties=config['extra_fields'] == 'ignore')
    request_schema = dict(type='object', additionalProperties=False, required=['instances'],
                          properties={'instances': dict(type='array', minItems=1,
                              maxItems=config['max_batch_size'], items=row_schema)})
    response_schema = dict(type='object', required=['classifications'], properties={
        'classifications': dict(type='array', items=dict(type='string', enum=config['classes']))})
    responses = {str(code): dict(description=description) for code, description in {
        400: 'Malformed JSON or invalid input; details include row and field',
        413: 'Request exceeds configured byte limit', 415: 'Expected application/json',
        503: 'No trained flight model loaded', 500: 'Predictor failed; no partial predictions'
    }.items()}
    responses['200'] = dict(description='One class per instance in input order',
                            content={'application/json': {'schema': response_schema}})
    operation = dict(summary='Classify raw pre-scheduled-departure flight records',
        description='Strict JSON types; no numeric string coercion. Canonical names shown. '
                    'Configured BTS aliases are accepted; duplicate aliases rejected. '
                    'Extra row fields are ' + config['extra_fields'] + '; never used as predictors. '
                    'Batch rejects atomically on any invalid row.',
        requestBody=dict(required=True, content={'application/json': {'schema': request_schema}}),
        responses=responses)
    return dict(openapi='3.1.0', info=dict(title='Flight severity API', version='0.1.0'),
                paths={'/classify': {'post': operation}, '/health': {'get': dict(
                    summary='Readiness and feature configuration hash', responses={
                        '200': dict(description='Model loaded'),
                        '503': dict(description='No model')})}})
