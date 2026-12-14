import http.server, socketserver, json, sys, os

MESSAGES = []
MAX = 2000

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dist'), **kw)

    def do_POST(self):
        if self.path == '/__console':
            n = int(self.headers.get('Content-Length', 0) or 0)
            body = self.rfile.read(n).decode('utf-8', 'replace')
            MESSAGES.append(body)
            if len(MESSAGES) > MAX:
                del MESSAGES[:len(MESSAGES) - MAX]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'ok')
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path.startswith('/__console'):
            data = json.dumps(MESSAGES).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', port), Handler)
    print('console-relay server on port', port, flush=True)
    httpd.serve_forever()
