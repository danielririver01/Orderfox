"""Conservar diagnóstico técnico sin códigos, credenciales o contactos OAuth."""
from urllib.parse import urlsplit, urlunsplit


def scrub_event(event, hint):
    request = event.get('request') or {}
    try:
        url = urlsplit(request.get('url', ''))
        clean_url = urlunsplit((url.scheme, url.netloc, url.path, '', ''))
    except ValueError:
        clean_url = '[Filtered]'
    if request:
        event['request'] = {'method': request.get('method'), 'url': clean_url,
                            'query_string': '[Filtered]', 'data': '[Filtered]', 'headers': {}}
    for key in ('breadcrumbs', 'extra', 'user', 'logentry', 'spans', 'tags'):
        event.pop(key, None)
    if 'message' in event:
        event['message'] = 'OAuth Connect event'
    for group in ('exception', 'threads'):
        for item in (event.get(group) or {}).get('values', []):
            if 'value' in item:
                item['value'] = 'OAuth Connect error'
            for frame in item.get('stacktrace', {}).get('frames', []):
                frame['vars'] = {}
    trace = (event.get('contexts') or {}).get('trace') or {}
    event['contexts'] = {'trace': {key: trace[key] for key in
                                  ('trace_id', 'span_id', 'parent_span_id', 'op', 'status') if key in trace}}
    return event
