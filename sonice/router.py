import re
from collections import namedtuple

Route = namedtuple('Route', ['method', 'pattern', 'handler', 'kwargs'])

class Router:
    def __init__(self):
        self.routes = []
        self.middleware = []

    def use(self, callback):
        self.middleware.append(callback)

    def route(self, path, method=None, **kwargs):
        def decorator(handler):
            pattern = re.sub(r'\{(\w+)\}', r'(?P<\1>[^/]+)', path)
            pattern = f"^{pattern}$"
            self.routes.append(Route(method, re.compile(pattern), handler, kwargs))
            return handler
        return decorator

    def get(self, path, **kwargs):
        return self.route(path, method='GET', **kwargs)

    def post(self, path, **kwargs):
        return self.route(path, method='POST', **kwargs)

    def put(self, path, **kwargs):
        return self.route(path, method='PUT', **kwargs)

    def delete(self, path, **kwargs):
        return self.route(path, method='DELETE', **kwargs)

    def __call__(self, context, *args, **kwargs):
        """entry point"""
        
        request = context.request
        path_info = request.path_info
        method = request.method
        
        for route in self.routes:
            if route.method and route.method != method:
                continue
            
            match = route.pattern.match(path_info)
            if match:
                route_kwargs = match.groupdict()
                route_kwargs.update(route.kwargs)
                
                handler = route.handler
                
                def wrapped_endpoint(ctx, **k):
                    return handler(ctx, **k)

                for mw in reversed(self.middleware):
                    next_call = wrapped_endpoint
                    def make_wrapper(m, n):
                        def wrapper(ctx, **k):
                           return m(ctx, n, **k)
                        return wrapper
                    wrapped_endpoint = make_wrapper(mw, next_call)

                return wrapped_endpoint(context, **route_kwargs)
        
        from web.exc import HTTPNotFound
        raise HTTPNotFound()
