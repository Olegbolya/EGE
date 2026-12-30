"""Private, stateless Python and printed-text worker. No DB, API secrets or external network."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import subprocess

from code_sandbox import run_python_sandbox


def normalize_image(data):
    """Decode only bounded, single-frame PNG/JPEG/WebP; strip metadata before OCR.

    This is not a malware isolation boundary: the worker must still run with
    no network/credentials, a read-only filesystem and container limits.
    """
    from io import BytesIO
    import warnings
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not isinstance(data, bytes) or not 0 < len(data) <= 5 * 1024 * 1024:
        raise ValueError('image size')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=['PNG', 'JPEG', 'WEBP']) as image:
                width, height = image.size
                if width < 1 or height < 1 or max(width, height) > 6000 or width * height > 8_000_000:
                    raise ValueError('image dimensions')
                if getattr(image, 'n_frames', 1) != 1:
                    raise ValueError('animated image')
                image.load()
                clean = ImageOps.exif_transpose(image).convert('RGB')
                clean.info.clear()
                stream = BytesIO()
                clean.save(stream, format='PNG', optimize=False)
                result = stream.getvalue()
                if len(result) > 24 * 1024 * 1024:
                    raise ValueError('decoded image size')
                return result
    except (UnidentifiedImageError, OSError, Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
        raise ValueError('invalid image') from exc


def recognize(data):
    result = subprocess.run(
        ['tesseract', 'stdin', 'stdout', '-l', 'rus+eng', '--psm', '6'],
        input=normalize_image(data), capture_output=True, timeout=8, check=True,
        env={'OMP_THREAD_LIMIT': '1'},
    )
    text = result.stdout.decode('utf-8', errors='strict').strip()
    if len(text) > 6000:
        # Never grade or silently cut a partially recognized answer.
        raise ValueError('recognized text too long; crop the photo or type it')
    return text


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # No image contents, addresses or request paths in worker logs.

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
