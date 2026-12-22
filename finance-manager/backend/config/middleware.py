from vercel.headers import set_headers


class VercelHeadersMiddleware:
    """A fila se autentica com um token que a Vercel manda no cabeçalho de cada requisição."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_headers(request.headers)
        try:
            return self.get_response(request)
        finally:
            set_headers(None)
