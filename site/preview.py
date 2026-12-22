"""Local preview of Cloudflare's default HTML URL handling. Production uses Workers static assets."""
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, urlunsplit

from build import PUBLIC


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        request = urlsplit(self.path)
        path = request.path
        target = Path(self.translate_path(path))
        if path != '/' and path.endswith('/index.html'):
            return self.redirect(request, path[:-len('index.html')])
        if path.endswith('.html') and target.is_file() and not path.endswith('/index.html'):
            return self.redirect(request, path[:-len('.html')])
        if not path.endswith('/') and target.is_dir() and (target / 'index.html').is_file():
            return self.redirect(request, path + '/')
        if not path.endswith('/') and not target.exists() and Path(str(target) + '.html').is_file():
            self.path = urlunsplit(request._replace(path=path + '.html'))
        return super().send_head()

    def redirect(self, request, path):
        self.send_response(308)
        self.send_header('Location', urlunsplit(request._replace(path=path)))
        self.send_header('Content-Length', '0')
        self.end_headers()
        return None


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 8787), partial(PreviewHandler, directory=str(PUBLIC))) as server:
        print('Local preview: http://127.0.0.1:8787', flush=True)
        server.serve_forever()
