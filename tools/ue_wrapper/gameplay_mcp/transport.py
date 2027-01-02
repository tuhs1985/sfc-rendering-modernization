"""Local newline-delimited JSON-RPC. No transport other than this caller's pipes."""
import json
import re

VERSIONS = ('2025-11-25','2025-06-18','2025-03-26','2024-11-05')
MAX_LINE = 32768
MAX_REPLY = 1024 * 1024


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate field')
    return obj


def reject(_):
    raise ValueError('Invalid constant')


def response(value, *, error=False):
    result = {'content':[dict(type='text',text=json.dumps(value,allow_nan=False,separators=(',',':')))],
              'structuredContent':value, 'isError':error}
    return result


def failure(reason):
    return response(dict(status='unavailable',reason=reason),error=True)


def tool(name, description, properties=None, required=(), *, write=False):
    return dict(name=name,description=description,
                inputSchema=dict(type='object',properties=properties or {},required=list(required),
                                 additionalProperties=False),
                annotations=dict(readOnlyHint=not write,destructiveHint=False,openWorldHint=False))


def valid(schema, args):
    if (type(args) is not dict or args.keys()-schema['properties'].keys()
            or set(schema['required'])-args.keys()):
        return False
    for key,value in args.items():
        rule = schema['properties'][key]
        if 'enum' in rule and value not in rule['enum']:
            return False
        kind = rule['type']
        if kind == 'integer':
            if type(value) is not int or not rule['minimum'] <= value <= rule['maximum']:
                return False
        elif kind == 'string':
            if (type(value) is not str or len(value) > rule.get('maxLength',128)
                    or ('pattern' in rule and not re.fullmatch(rule['pattern'],value))):
                return False
        elif kind == 'boolean':
            if type(value) is not bool:
                return False
        else:
            return False
    return True


def error(i, code, message):
    return dict(jsonrpc='2.0',id=i,error=dict(code=code,message=message))


class Protocol:
    def __init__(self, app):
        self.app = app
        self.stage = 'new'

    def handle(self, request):
        if type(request) is not dict:
            return error(None,-32600,'Invalid request')
        i = request.get('id')
        notification = 'id' not in request
        method = request.get('method')
        if (request.get('jsonrpc') != '2.0' or type(method) is not str
                or request.keys()-{'jsonrpc','method','id','params'}
                or not notification and (type(i) not in (int,str) or len(str(i)) > 128)):
            return error(None,-32600,'Invalid request')
        p = request.get('params',{})
        if type(p) is not dict or type(p.get('_meta',{})) is not dict:
            return None if notification else error(i,-32602,'Invalid parameters')
        p.pop('_meta',None)
        if notification:
            if method == 'notifications/initialized' and self.stage == 'starting' and not p:
                self.stage = 'ready'
            elif method == 'notifications/cancelled':
                self.app.cancel()
            return None
        if method == 'initialize' and self.stage == 'new':
            version = p.get('protocolVersion')
            client = p.get('clientInfo')
            if (type(version) is not str or type(p.get('capabilities')) is not dict
                    or type(client) is not dict or not all(type(client.get(k)) is str for k in ('name','version'))):
                return error(i,-32602,'Invalid client')
            self.stage = 'starting'
            result = dict(protocolVersion=version if version in VERSIONS else VERSIONS[0],
                          capabilities=dict(tools={}),serverInfo=dict(name='sfc-gameplay',version='0.1.0'))
        elif method == 'ping':
            result = {}
        elif self.stage != 'ready':
            return error(i,-32002,'Initialize this client first')
        elif method == 'tools/list':
            if p:
                return error(i,-32602,'No further pages')
            result = dict(tools=self.app.tools())
        elif method == 'tools/call':
            name = p.get('name')
            definition = next((x for x in self.app.tools() if x['name']==name),None)
            args = p.get('arguments',{})
            if (not definition or p.keys()-{'name','arguments'} or
                    not valid(definition['inputSchema'],args)):
                return error(i,-32602,'Unknown tool or invalid arguments')
            try:
                result = self.app.call(name,args)
            except Exception:
                # No exception text, environment or operator paths in protocol responses.
                self.app.cancel()
                result = failure('The selected evidence could not be verified.')
        else:
            return error(i,-32601,'Method not available')
        return dict(jsonrpc='2.0',id=i,result=result)


def serve(app, source, sink):
    protocol = Protocol(app)
    try:
        while line := source.readline(MAX_LINE+1):
            if len(line)>MAX_LINE or not line.endswith(b'\n'):
                while line and not line.endswith(b'\n'):
                    line = source.readline(MAX_LINE+1)
                result = error(None,-32700,'Request exceeds framing limit')
            else:
                try:
                    req = json.loads(line.decode('utf-8'),object_pairs_hook=unique,parse_constant=reject)
                    result = protocol.handle(req)
                except (ValueError,RecursionError):
                    result = error(None,-32700,'Invalid JSON')
            if result is not None:
                raw = json.dumps(result,allow_nan=False,separators=(',',':')).encode('ascii')
                if len(raw)>MAX_REPLY:
                    raw = json.dumps(error(result.get('id'),-32603,'Reply exceeds limit')).encode('ascii')
                sink.write(raw+b'\n')
                sink.flush()
    except (BrokenPipeError,OSError):
        pass
    finally:
        app.close()
