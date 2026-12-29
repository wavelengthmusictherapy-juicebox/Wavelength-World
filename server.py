"""Local-only integration server. Do not expose to the internet or use clinical data."""
import argparse, hashlib, hmac, json, mimetypes, os, secrets, sqlite3, time, threading
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
GAMES={'body-blast':'Body Blast','rock-band-revival':'Rock Band Revival','boomwhack-attack':'Boomwhack Attack','piano-falls':'Piano Falls','meadow-town':'Meadow Town','pass-the-song':'Pass the Song','rhythm-garden':'Rhythm Garden','mindfulness-mountain':'Mindfulness Mountain','clowning-around':'Clowning Around'}
DB=Path(os.environ.get('WW_DB',str(ROOT/'local.sqlite3')))
TTL=8*3600
LOCK=threading.Lock(); failures=[]
def connect():
    con=sqlite3.connect(DB);con.row_factory=sqlite3.Row;return con
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def password_hash(password,salt): return hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1).hex()
def init():
    with connect() as c:
        c.executescript('CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY,salt TEXT NOT NULL,hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN (\'therapist\',\'admin\')));CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,email TEXT NOT NULL REFERENCES users(email),expires INTEGER NOT NULL);')
        email=os.environ.get('WW_THERAPIST_EMAIL','').strip().lower();pw=os.environ.get('WW_THERAPIST_PASSWORD','')
        if email and len(pw)>=12:
            salt=secrets.token_bytes(16);c.execute('INSERT OR IGNORE INTO users VALUES(?,?,?,?)',(email,salt.hex(),password_hash(pw,salt),'therapist'))
        c.execute('DELETE FROM sessions WHERE expires<=?',(int(time.time()),))
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,status,body,ctype='application/json; charset=utf-8',cookie=None):
        if isinstance(body,dict):body=json.dumps(body).encode()
        elif isinstance(body,str):body=body.encode()
        self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY')
        if cookie:self.send_header('Set-Cookie',cookie)
        self.end_headers();self.wfile.write(body)
    def token(self):
        try:
            jar=SimpleCookie();jar.load(self.headers.get('Cookie',''));return jar['ww_session'].value
        except (KeyError,ValueError):return ''
    def user(self):
        token=self.token()
        if not token or len(token)>128:return None
        with connect() as c:return c.execute('SELECT u.email,u.role FROM sessions s JOIN users u ON s.email=u.email WHERE token_hash=? AND expires>?',(digest(token),int(time.time()))).fetchone()
    def file(self,p):
        if not p.is_file():return self.send(404,{'error':'Source import pending'})
        self.send(200,p.read_bytes(),mimetypes.guess_type(p)[0] or 'application/octet-stream')
    def do_GET(self):
        if self.headers.get('Host','') not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:return self.send(403,{'error':'Invalid host'})
        path=urlsplit(self.path).path
        if path=='/':return self.file(ROOT/'public/index.html')
        if path=='/api/session':
            u=self.user();return self.send(200,{'role':u['role'] if u else 'guest'})
        if path=='/api/games':return self.send(200,{'games':[{ 'id':k,'title':v,'available':(ROOT/'games'/f'{k}.html').is_file()} for k,v in GAMES.items()]})
        if path=='/therapesia':
            if not self.user():return self.send(401,{'error':'Therapist login required'})
            return self.file(ROOT/'private/therapesia.html')
        if path.startswith('/games/') and path[7:] in GAMES:return self.file(ROOT/'games'/f'{path[7:]}.html')
        return self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.headers.get('Origin') != f'http://{self.headers.get("Host","")}' or self.headers.get('Host','') not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:return self.send(403,{'error':'Invalid origin'})
        try:
            length=int(self.headers.get('Content-Length',0))
            if not 0<=length<=8192:raise ValueError('length')
            data=json.loads(self.rfile.read(length) or b'{}')
            if not isinstance(data,dict):raise ValueError('body')
        except Exception:return self.send(400,{'error':'Invalid request'})
        if self.path=='/api/logout':
            with connect() as c:c.execute('DELETE FROM sessions WHERE token_hash=?',(digest(self.token()),))
            return self.send(200,{'role':'guest'},cookie='ww_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
        if self.path!='/api/login':return self.send(404,{'error':'Not found'})
        with LOCK:
            now=time.time();failures[:]=[t for t in failures if now-t<60]
            if len(failures)>=10:return self.send(429,{'error':'Try again in a minute'})
            failures.append(now)
        email=data.get('email','');pw=data.get('password','')
        if not isinstance(email,str) or not isinstance(pw,str) or len(pw)>1024 or len(email)>254:return self.send(400,{'error':'Invalid request'})
        with connect() as c:
            u=c.execute('SELECT * FROM users WHERE email=?',(email.strip().lower(),)).fetchone();salt=bytes.fromhex(u['salt']) if u else b'\x00'*16;calculated=password_hash(pw,salt)
            if not u or not hmac.compare_digest(calculated,u['hash']):return self.send(401,{'error':'Invalid credentials'})
            token=secrets.token_urlsafe(32);c.execute('DELETE FROM sessions WHERE token_hash=? OR expires<=?',(digest(self.token()),int(time.time())));c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),u['email'],int(time.time())+TTL))
        return self.send(200,{'role':u['role']},cookie=f'ww_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={TTL}')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);args=p.parse_args();init();print(f'Wavelength World: http://127.0.0.1:{args.port} (local demo only)',flush=True);ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
