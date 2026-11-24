"""Generate the local API contract from the same configured raw-input schema."""
from laia_flights.features import input_fields
from laia_flights.monitoring.store import LEADERBOARD_MODES


MAX_BATCH_SIZE = 2000
MAX_REQUEST_BYTES = 8 * 1024 * 1024


def openapi_document(config):
    """Describe the HTTP envelope and the loaded model's raw inputs."""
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
    mode_schema = dict(type='string', enum=list(LEADERBOARD_MODES))
    source_id_schema = dict(type='string', minLength=1, maxLength=256)
    instance_schema = dict(description='Rows that fail ModelInput validation receive on_time.')
    request_schema = dict(type='object', required=['instances'], properties={
        'request_id': source_id_schema, 'mode': mode_schema,
        'instances': dict(type='array', maxItems=MAX_BATCH_SIZE, items=instance_schema)})
    response_schema = dict(type='object', required=['classifications'], properties={
        'classifications': dict(type='array', items=dict(type='string', enum=config['classes']))})
    responses = {str(code): dict(description=description) for code, description in {
        400: 'Malformed JSON or invalid request envelope',
        413: 'Request exceeds 8 MiB', 415: 'Expected application/json',
        503: 'Model or enabled monitoring storage unavailable', 500: 'Predictor failed'
    }.items()}
    responses['200'] = dict(description='One class per instance in input order',
                            content={'application/json': {'schema': response_schema}})
    operation = dict(summary='Classify raw pre-scheduled-departure flight records',
        description='Mode defaults to manual; unusable mode or request_id values are recorded as absent. '
                    'Extra top-level fields are ignored. '
                    'ModelInput describes valid rows, including configured BTS aliases.',
        requestBody=dict(required=True, content={'application/json': {'schema': request_schema}}),
        responses=responses)
    label_request = dict(type='object', required=['request_id', 'mode', 'labels', 'outcomes'], properties={
        'request_id': source_id_schema, 'mode': mode_schema,
        'labels': dict(type='array', maxItems=MAX_BATCH_SIZE, items=dict(type='string', enum=config['classes'])),
        'outcomes': dict(type='array', maxItems=MAX_BATCH_SIZE, items=dict(type='object'))})
    label_operation = dict(summary='Receive real outcomes in original instance order',
                           requestBody=dict(required=True, content={'application/json': {'schema': label_request}}),
                           responses={'200': dict(description='Received; counts include invalid positions '
                                                              'and conflicting or differently sized attempts'),
                                      '400': dict(description='Invalid mode, request_id or label/outcome arrays'),
                                      '503': dict(description='Enabled monitoring storage unavailable')})
    return dict(openapi='3.1.0', info=dict(title='Flight severity API', version='0.2.0'),
                components={'schemas': {'ModelInput': row_schema}},
                paths={'/classify': {'post': operation}, '/labels': {'post': label_operation}, '/health': {'get': dict(
                    summary='Readiness and feature configuration hash', responses={
                        '200': dict(description='Model loaded'),
                        '503': dict(description='No model')})}})
