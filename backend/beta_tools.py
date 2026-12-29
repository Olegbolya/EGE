"""Private, stateless Python and printed-text worker. No DB, API secrets or external network."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import subprocess

from code_sandbox import run_python_sandbox


def recognize(data):
    if not data.startswith((b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff')) and not (
        data.startswith(b'RIFF') and data[8:12] == b'WEBP'
    ):
        raise ValueError('image format')
    result = subprocess.run(
        ['tesseract', 'stdin', 'stdout', '-l', 'rus+eng', '--psm', '6'],
        input=data, capture_output=True, timeout=8, check=True,
        env={'OMP_THREAD_LIMIT': '1'},
    )
    return result.stdout.decode().strip()[:6000]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            self.connection.settimeout(10)
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 5 * 1024 * 1024:
                raise ValueError('size')
            data = self.rfile.read(size)
            if self.path == '/python':
                item = json.loads(data)
                result = run_python_sandbox(item['code'], item.get('stdin', ''))
            elif self.path == '/ocr':
                result = {'text': recognize(data)}
            else:
                return self.send_error(404)
            body = json.dumps(result).encode()
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
            return self.send_error(422)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    HTTPServer(('0.0.0.0', 8001), Handler).serve_forever()
