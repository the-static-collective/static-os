#!/usr/bin/env python3
"""Keep the existing ToolShed origin and Windowseed registry; add independently admitted rooms."""
import json,os,sys,threading,signal,secrets,http.server,pathlib,subprocess
from toolshed import Shed,canonical,need,MANAGER
from room_shed import Rooms
HERE=pathlib.Path(__file__).resolve().parent
def serve_furnished(shed,rooms):
 key=secrets.token_urlsafe(32)
 class Common(http.server.BaseHTTPRequestHandler):
  timeout=90
  def log_message(self,*_):pass
  def send(self,b,code=200,typ='text/html',csp="default-src 'none'"):
   if isinstance(b,dict):b=canonical(b);typ='application/json'
   self.send_response(code);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store')
   self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',csp);self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(b)
 class App(Common):
  def do_GET(self):
   if self.headers.get('Host')!='127.0.0.1:18767' or self.path!='/':return self.send(b'Unavailable',404)
   try:self.send(shed.artifact(),csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
   except (ValueError,OSError):self.send(b'App unavailable. Return to ToolShed and review its installation.',409)
 class Manager(Common):
  def do_GET(self):
   if self.headers.get('Host')!='127.0.0.1:18768' or self.path not in ('/','/manager.js','/rooms.js'):return self.send(b'Unavailable',404)
   file='manager-004.html' if self.path=='/' else self.path[1:];self.send((HERE/file).read_bytes(),typ='text/html' if file.endswith('html') else 'text/javascript',csp="default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
  def do_POST(self):
   if self.path!='/api' or self.headers.get('Host')!='127.0.0.1:18768' or self.headers.get('Origin')!=MANAGER or not secrets.compare_digest(self.headers.get('X-ToolShed-Key',''),key):return self.send({'error':'Local ToolShed session required'},403)
   try:
    n=int(self.headers.get('Content-Length','0'));need(0<n<=16000,'Invalid request size');a=json.loads(self.rfile.read(n));op=a.get('op')
    if op=='status':out=shed.state()
    elif op=='rooms_status':out=rooms.state()
    elif op=='room_prepare':out=rooms.prepare(a.get('app'),a.get('confirm'))
    elif op=='room_activate':out=rooms.activate(a.get('app'),a.get('id'),a.get('expected'),a.get('confirm'))
    elif op=='prepare':need(a.get('confirm') is True,'Choose to run this pinned build');out=shed.prepare(a['release'])
    elif op in ('activate','rollback'):out=shed.activate(a['id'],a.get('expected'),a.get('confirm'),op=='rollback')
    else:raise ValueError('Unknown request')
    self.send(out)
   except (KeyError,ValueError,OSError,subprocess.SubprocessError) as e:self.send({'error':str(e)[:300]},400)
 app=http.server.ThreadingHTTPServer(('127.0.0.1',18767),App);mgr=http.server.ThreadingHTTPServer(('127.0.0.1',18768),Manager)
 t=threading.Thread(target=app.serve_forever,daemon=True);t.start()
 print('TOOLSHED_URL='+MANAGER+'/#'+key,flush=True)
 try:mgr.serve_forever()
 finally:rooms.close();app.shutdown();app.server_close();mgr.server_close()

if __name__=='__main__':
 os.umask(0o077)
 home=pathlib.Path.home()/'.static-toolshed'
 def exit_signal(*_):raise SystemExit(0)
 signal.signal(signal.SIGTERM,exit_signal)
 serve_furnished(Shed(home),Rooms(home))
