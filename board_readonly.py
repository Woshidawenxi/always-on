"""Temporary diagnostic reader for a board server started before diagnostics shipped."""
import json
import urllib.request
from http.server import BaseHTTPRequestHandler,HTTPServer
import board_diagnostics
import queue_store as q

from queue_config import load
from queue_profile import SITE
PORT = SITE.get('reader_port',48770)
ORIGIN = 'http://127.0.0.1:'+str(load()['port'])


class Reader(BaseHTTPRequestHandler):
    def do_GET(self):
        if (self.path!='/diagnosis' or self.headers.get('Host')!='127.0.0.1:'+str(PORT)
                or self.headers.get('Origin')!=ORIGIN):
            return self.send_error(403)
        s = q.snapshot()
        data = board_diagnostics.collect(q,s)
        data['version'] = [[r['id'],r['updated'],r['status']] for r in s['tasks']+s['phases']]
        data['mode'] = [s['paused'],s['drain_only']]
        body=json.dumps(data).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Access-Control-Allow-Origin',ORIGIN)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self,*args):
        pass


if __name__=='__main__':
    import time
    with HTTPServer(('127.0.0.1',PORT),Reader) as server:
        server.timeout=15
        check=time.monotonic()+60
        while True:
            server.handle_request()
            if time.monotonic()>check:
                check=time.monotonic()+60
                try:
                    with urllib.request.urlopen(ORIGIN+'/api/tasks',timeout=3) as response:
                        if 'diagnostics' in json.load(response):
                            break
                except (OSError,ValueError):
                    pass
