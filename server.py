#!/usr/bin/env python3
"""NEUMA phase 2 demo server: tenant-scoped SQLite songbook + sessions."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sqlite3, json, os, secrets, hashlib, hmac, time, urllib.parse, urllib.request, urllib.error, mimetypes, datetime, threading, re, gzip, unicodedata, base64, shutil

ROOT=Path(__file__).resolve().parent
DATABASE_URL=os.environ.get('DATABASE_URL','').strip()
DB=Path(os.environ.get('NEUMA_DB_PATH',str(ROOT/'neuma.sqlite3'))).expanduser()
MEDIA_ROOT=Path(os.environ.get('NEUMA_MEDIA_DIR',str(ROOT/'uploads'/'media'))).expanduser()
MAX_MEDIA_UPLOAD=int(os.environ.get('NEUMA_MAX_MEDIA_BYTES',str(1024*1024*1024)))
MAX_SHARED_IMAGE=25*1024*1024
if MAX_MEDIA_UPLOAD<1:MAX_MEDIA_UPLOAD=1024*1024*1024
try:
 import psycopg
 from psycopg.rows import dict_row
except ImportError:
 psycopg=None; dict_row=None
DB_INTEGRITY_ERRORS=(sqlite3.IntegrityError,)+( (psycopg.IntegrityError,) if psycopg else () )
SESSION_TTL=int(os.environ.get('SESSION_TTL_HOURS','168'))*3600
VAPID_PUBLIC_KEY=os.environ.get('VAPID_PUBLIC_KEY','').strip()
VAPID_PRIVATE_KEY_FILE=os.environ.get('VAPID_PRIVATE_KEY_FILE','').strip()
VAPID_PRIVATE_KEY=os.environ.get('VAPID_PRIVATE_KEY','').replace('\\n','\n').strip()
VAPID_SUBJECT=os.environ.get('VAPID_SUBJECT','mailto:admin@neuma.local').strip()
REGISTRATION_LIMIT_PER_HOUR=10
_REGISTRATION_LOCK=threading.Lock()
_REGISTRATION_ATTEMPTS={}
def allow_church_registration(client_ip):
 now=time.time()
 with _REGISTRATION_LOCK:
  attempts=[stamp for stamp in _REGISTRATION_ATTEMPTS.get(client_ip,[]) if now-stamp<3600]
  if len(attempts)>=REGISTRATION_LIMIT_PER_HOUR:
   _REGISTRATION_ATTEMPTS[client_ip]=attempts
   return False
  attempts.append(now);_REGISTRATION_ATTEMPTS[client_ip]=attempts
  if len(_REGISTRATION_ATTEMPTS)>2048:
   for ip,stamps in list(_REGISTRATION_ATTEMPTS.items()):
    fresh=[stamp for stamp in stamps if now-stamp<3600]
    if fresh:_REGISTRATION_ATTEMPTS[ip]=fresh
    else:_REGISTRATION_ATTEMPTS.pop(ip,None)
  return True
DEMO_MODE=os.environ.get('NEUMA_DEMO_MODE','1').strip().lower() in ('1','true','yes','on')
DEMO_EMAIL=os.environ.get('NEUMA_ADMIN_EMAIL','admin@neuma.local' if DEMO_MODE else '').strip().lower()
DEMO_PASSWORD=os.environ.get('NEUMA_ADMIN_PASSWORD','NeumaDemo2026!' if DEMO_MODE else '')
CHURCH_NAME=os.environ.get('NEUMA_CHURCH_NAME','Iglesia Vida Nueva').strip()
ADMIN_NAME=os.environ.get('NEUMA_ADMIN_NAME','Daniela Martínez').strip()
_BIBLE_RVR1909=None
_BIBLE_RVR1909_LOCK=threading.Lock()
def bible_text_key(value):
 return ''.join(ch for ch in unicodedata.normalize('NFD',str(value or '').casefold()) if not unicodedata.combining(ch) and ch.isalnum())
def load_bible_rvr1909():
 global _BIBLE_RVR1909
 if _BIBLE_RVR1909 is None:
  with _BIBLE_RVR1909_LOCK:
   if _BIBLE_RVR1909 is None:
    path=ROOT/'rv1909.json.gz'
    if not path.exists():path=ROOT/'bible_data'/'rv1909.json.gz'
    with gzip.open(path,'rt',encoding='utf-8') as f:_BIBLE_RVR1909=json.load(f)
 return _BIBLE_RVR1909

def parse_bible_verse_selection(raw,total):
 if not str(raw or '').strip():return list(range(1,total+1))
 chosen=[]
 for part in str(raw).split(','):
  m=re.fullmatch(r'\s*(\d+)(?:\s*-\s*(\d+))?\s*',part)
  if not m:raise ValueError('Versículos inválidos. Usa formatos como 1-5 o 1,3,5.')
  start=int(m.group(1));end=int(m.group(2) or start)
  if start<1 or end<start or end>total:raise ValueError(f'El capítulo tiene {total} versículos; revisa el rango.')
  if end-start>59:raise ValueError('Selecciona hasta 60 versículos por consulta.')
  chosen.extend(range(start,end+1))
 chosen=list(dict.fromkeys(chosen))
 if len(chosen)>60:raise ValueError('Selecciona hasta 60 versículos por consulta.')
 return chosen

SEED=[
 (1,'A Dios sea la gloria','Miel San Marcos','G',72,'Intro · Verso · Coro · Puente','[Verso]\n[G]Señor, mi Dios, al contemplar los cielos\n[C]El firmamento y las estrellas mil\n[G]Al oír tu voz en los potentes truenos\n[D]Y ver brillar el sol en su cenit\n\n[Coro]\n[G]A Dios sea la gloria, a Dios sea la gloria\n[C]A Dios sea la gloria por lo que hizo en mí\n[G]Con su sangre me ha salvado, su poder me ha transformado\n[D]A Dios sea la gloria por lo que hizo en mí',1),
 (2,'Bueno es Dios','Christine D’Clario','D',68,'Intro · Verso · Coro · Puente','[Verso]\n[D]En la oscuridad, tu luz me guiará\n[A]Tu amor nunca falla, siempre permanecerá\n\n[Coro]\n[G]Bueno es Dios, bueno es Dios\n[D]Tu fidelidad me alcanzará\n[A]Bueno es Dios, bueno es Dios\n[G]Por siempre cantaré de tu amor',0),
 (3,'Tu fidelidad','Marcos Witt','A',74,'Intro · Verso · Coro','[Verso]\n[A]Tu fidelidad es grande\n[D]Tu fidelidad incomparable es\n[A]Nadie como tú, bendito Dios\n[E]Grande es tu fidelidad',1),
 (4,'La bondad de Dios','Bethel Music','G',68,'Intro · Verso · Coro · Puente','[Verso]\n[G]Te amo Dios, tu amor nunca me falla\n[C]Mi existir en tus manos está\n\n[Coro]\n[G]En mi vida has sido bueno\n[D]En mi vida has sido tan, tan fiel\n[Em]Con mi ser, con cada aliento\n[C]Yo cantaré de la bondad de Dios',0),
 (5,'Aquí estás','Miel San Marcos','E',70,'Verso · Coro · Puente','[Verso]\n[E]Aquí estás, te vemos mover\n[A]Te adoraré, te adoraré\n\n[Coro]\n[E]Milagroso, abres caminos\n[A]Cumples promesas, luz en tinieblas',0),
 (6,'Digno y Santo','Christine D’Clario','C',65,'Verso · Coro','[Verso]\n[C]Digno y santo, el cordero\n[F]Inmolado en la cruz\n\n[Coro]\n[C]Nuevo canto levantamos\n[G]Al que en el trono está',0),
]

ROLE_GROUPS={
 'Banda':['Piano','Guitarra acústica','Guitarra eléctrica','Bajo','Batería'],
 'Voces':['Líder de alabanza','Tenor','Contralto','Soprano'],
 'Multimedia':['Mezcla en vivo','Letras','Video/Cámara'],
 'Bienvenida':['Anfitrión','Ujier']
}

class PGResult:
 def __init__(self,cursor,first=None,has_first=False,lastrowid=None):self.cursor=cursor;self.first=first;self.has_first=has_first;self.lastrowid=lastrowid
 @property
 def rowcount(self):return self.cursor.rowcount
 def fetchone(self):
  if self.has_first:self.has_first=False;return self.first
  return self.cursor.fetchone()
 def fetchall(self):
  rows=[]
  if self.has_first:self.has_first=False;rows.append(self.first)
  rows.extend(self.cursor.fetchall());return rows

class PGConnection:
 def __init__(self,raw):self.raw=raw
 def __enter__(self):return self
 def __exit__(self,exc_type,exc,tb):
  try:self.raw.rollback() if exc_type else self.raw.commit()
  finally:self.raw.close()
 def _sql(self,sql,serial=False):
  text=sql.strip()
  if text.upper().startswith('PRAGMA '):return None,False
  text=re.sub(r'\s+COLLATE\s+NOCASE\b','',text,flags=re.I)
  text=re.sub(r'\bBEGIN\s+IMMEDIATE\b','BEGIN',text,flags=re.I)
  ignored=bool(re.match(r'INSERT\s+OR\s+IGNORE\s+INTO\b',text,re.I))
  if ignored:text=re.sub(r'INSERT\s+OR\s+IGNORE\s+INTO\b','INSERT INTO',text,count=1,flags=re.I)
  text=text.replace('?','%s')
  table_match=re.match(r'INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)',text,re.I)
  table=table_match.group(1).lower() if table_match else ''
  serial_tables={'users','invites','events','event_role_slots','teams','group_messages','shared_media','projection_items','event_setlist_items','tasks','notifications'}
  add_return=bool(table in serial_tables and 'RETURNING' not in text.upper())
  if ignored and 'ON CONFLICT' not in text.upper():text += ' ON CONFLICT DO NOTHING'
  if add_return:text += ' RETURNING id'
  return text,add_return
 def execute(self,sql,params=()):
  text,add_return=self._sql(sql)
  if text is None:return PGResult(self.raw.cursor())
  cur=self.raw.cursor(row_factory=dict_row);cur.execute(text,params or ())
  first=cur.fetchone() if add_return else None
  return PGResult(cur,first,add_return,first.get('id') if first else None)
 def executemany(self,sql,seq):
  text,_=self._sql(sql);cur=self.raw.cursor(row_factory=dict_row);cur.executemany(text,seq);return PGResult(cur)
 def executescript(self,script):
  script=re.sub(r'INTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT','SERIAL PRIMARY KEY',script,flags=re.I)
  for statement in script.split(';'):
   if statement.strip():self.execute(statement)

def conn():
 if DATABASE_URL:
  if psycopg is None:raise RuntimeError('Falta psycopg para conectar a PostgreSQL; instala requirements.txt.')
  return PGConnection(psycopg.connect(DATABASE_URL,connect_timeout=15))
 DB.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA busy_timeout=15000'); return c

def hash_pw(password, salt=None):
 salt=salt or secrets.token_bytes(16)
 digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,210000)
 return salt.hex()+':'+digest.hex()

def verify_pw(password, encoded):
 try:
  salt,expected=encoded.split(':',1)
  return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),210000).hex(),expected)
 except Exception: return False

def init_db():
 if not DEMO_MODE and (not DEMO_EMAIL or len(DEMO_PASSWORD)<16 or 'REPLACE' in DEMO_PASSWORD.upper()):raise RuntimeError('Configura NEUMA_ADMIN_EMAIL y una NEUMA_ADMIN_PASSWORD segura de 16+ caracteres antes del despliegue.')
 with conn() as c:
  if not DATABASE_URL:
   c.execute('PRAGMA journal_mode=WAL')
   c.execute('PRAGMA synchronous=NORMAL')
  c.executescript('''CREATE TABLE IF NOT EXISTS churches(id TEXT PRIMARY KEY,name TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,display_name TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS memberships(user_id INTEGER NOT NULL,church_id TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('admin','editor','viewer')),PRIMARY KEY(user_id,church_id),FOREIGN KEY(user_id) REFERENCES users(id),FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS songs(church_id TEXT NOT NULL,id TEXT NOT NULL,title TEXT NOT NULL,artist TEXT NOT NULL,key TEXT NOT NULL,bpm INTEGER NOT NULL,structure TEXT NOT NULL,lyrics TEXT NOT NULL,source_url TEXT NOT NULL DEFAULT '',time_signature TEXT NOT NULL DEFAULT '',fav INTEGER NOT NULL DEFAULT 0,updated_at INTEGER NOT NULL,PRIMARY KEY(church_id,id),FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS invites(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,code_hash TEXT NOT NULL UNIQUE,role TEXT NOT NULL CHECK(role IN ('editor','viewer')),created_by INTEGER NOT NULL,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL,max_uses INTEGER NOT NULL DEFAULT 1,uses INTEGER NOT NULL DEFAULT 0,revoked INTEGER NOT NULL DEFAULT 0,team_id INTEGER,FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,title TEXT NOT NULL,event_date TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',event_type TEXT NOT NULL,created_by INTEGER NOT NULL,created_at INTEGER NOT NULL,parent_event_id INTEGER,FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS event_assignments(event_id INTEGER NOT NULL,user_id INTEGER NOT NULL,church_id TEXT NOT NULL,role_on_event TEXT NOT NULL DEFAULT 'Participante',PRIMARY KEY(event_id,user_id),FOREIGN KEY(event_id) REFERENCES events(id),FOREIGN KEY(user_id) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS event_role_slots(id INTEGER PRIMARY KEY AUTOINCREMENT,event_id INTEGER NOT NULL,church_id TEXT NOT NULL,group_name TEXT NOT NULL,role_name TEXT NOT NULL,group_order INTEGER NOT NULL DEFAULT 0,role_order INTEGER NOT NULL DEFAULT 0,user_id INTEGER,UNIQUE(event_id,group_name,role_name),FOREIGN KEY(event_id) REFERENCES events(id),FOREIGN KEY(user_id) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,name TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',created_at INTEGER NOT NULL,category TEXT NOT NULL DEFAULT 'Servicio',call_room TEXT NOT NULL DEFAULT '',UNIQUE(church_id,name),FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS team_members(team_id INTEGER NOT NULL,user_id INTEGER NOT NULL,church_id TEXT NOT NULL,role_on_team TEXT NOT NULL DEFAULT 'Integrante',joined_at INTEGER NOT NULL,PRIMARY KEY(team_id,user_id),FOREIGN KEY(team_id) REFERENCES teams(id),FOREIGN KEY(user_id) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS group_messages(id INTEGER PRIMARY KEY AUTOINCREMENT,team_id INTEGER NOT NULL,church_id TEXT NOT NULL,user_id INTEGER NOT NULL,message TEXT NOT NULL,created_at INTEGER NOT NULL,message_type TEXT NOT NULL DEFAULT 'text',media_data TEXT NOT NULL DEFAULT '',media_type TEXT NOT NULL DEFAULT '',media_duration INTEGER NOT NULL DEFAULT 0,media_path TEXT NOT NULL DEFAULT '',media_name TEXT NOT NULL DEFAULT '',media_size INTEGER NOT NULL DEFAULT 0,FOREIGN KEY(team_id) REFERENCES teams(id),FOREIGN KEY(user_id) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS shared_media(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,uploaded_by INTEGER NOT NULL,media_path TEXT NOT NULL,media_type TEXT NOT NULL,filename TEXT NOT NULL,size_bytes INTEGER NOT NULL,created_at INTEGER NOT NULL,FOREIGN KEY(church_id) REFERENCES churches(id),FOREIGN KEY(uploaded_by) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS projection_items(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,item_type TEXT NOT NULL CHECK(item_type IN ('song','verse')),title TEXT NOT NULL,reference TEXT NOT NULL DEFAULT '',content TEXT NOT NULL DEFAULT '',source_id TEXT NOT NULL DEFAULT '',position INTEGER NOT NULL DEFAULT 0,created_by INTEGER NOT NULL,created_at INTEGER NOT NULL,FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS event_setlist_items(id INTEGER PRIMARY KEY AUTOINCREMENT,event_id INTEGER NOT NULL,church_id TEXT NOT NULL,song_id TEXT NOT NULL,key_override TEXT NOT NULL DEFAULT '',position INTEGER NOT NULL,created_by INTEGER NOT NULL,created_at INTEGER NOT NULL,UNIQUE(event_id,song_id),FOREIGN KEY(event_id) REFERENCES events(id));
  CREATE TABLE IF NOT EXISTS church_settings(church_id TEXT PRIMARY KEY,verse_text TEXT NOT NULL,verse_reference TEXT NOT NULL,verse_image TEXT NOT NULL DEFAULT '',updated_by INTEGER,updated_at INTEGER NOT NULL,FOREIGN KEY(church_id) REFERENCES churches(id));
  CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',due_at TEXT NOT NULL DEFAULT '',assigned_to INTEGER,completed INTEGER NOT NULL DEFAULT 0,created_by INTEGER NOT NULL,created_at INTEGER NOT NULL,FOREIGN KEY(church_id) REFERENCES churches(id),FOREIGN KEY(assigned_to) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,church_id TEXT NOT NULL,user_id INTEGER NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL DEFAULT '',link TEXT NOT NULL DEFAULT '',created_by INTEGER,created_at INTEGER NOT NULL,read_at INTEGER,FOREIGN KEY(church_id) REFERENCES churches(id),FOREIGN KEY(user_id) REFERENCES users(id));
  CREATE TABLE IF NOT EXISTS auth_sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
  CREATE INDEX IF NOT EXISTS idx_auth_sessions_expiry ON auth_sessions(expires_at);
  CREATE TABLE IF NOT EXISTS push_subscriptions(endpoint TEXT PRIMARY KEY,church_id TEXT NOT NULL,user_id INTEGER NOT NULL,subscription_json TEXT NOT NULL,created_at INTEGER NOT NULL,FOREIGN KEY(church_id) REFERENCES churches(id),FOREIGN KEY(user_id) REFERENCES users(id));
  CREATE INDEX IF NOT EXISTS idx_push_user ON push_subscriptions(church_id,user_id);''')
  if DATABASE_URL:
   c.execute("ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS message_type TEXT NOT NULL DEFAULT 'text'")
   c.execute("ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS media_data TEXT NOT NULL DEFAULT ''")
   c.execute("ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS media_type TEXT NOT NULL DEFAULT ''")
   c.execute('ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS media_duration INTEGER NOT NULL DEFAULT 0')
   c.execute("ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS media_path TEXT NOT NULL DEFAULT ''")
   c.execute("ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS media_name TEXT NOT NULL DEFAULT ''")
   c.execute('ALTER TABLE group_messages ADD COLUMN IF NOT EXISTS media_size INTEGER NOT NULL DEFAULT 0')
   c.execute('ALTER TABLE invites ADD COLUMN IF NOT EXISTS team_id INTEGER')
  else:
   message_cols={row[1] for row in c.execute('PRAGMA table_info(group_messages)').fetchall()}
   if 'message_type' not in message_cols:c.execute("ALTER TABLE group_messages ADD COLUMN message_type TEXT NOT NULL DEFAULT 'text'")
   if 'media_data' not in message_cols:c.execute("ALTER TABLE group_messages ADD COLUMN media_data TEXT NOT NULL DEFAULT ''")
   if 'media_type' not in message_cols:c.execute("ALTER TABLE group_messages ADD COLUMN media_type TEXT NOT NULL DEFAULT ''")
   if 'media_duration' not in message_cols:c.execute('ALTER TABLE group_messages ADD COLUMN media_duration INTEGER NOT NULL DEFAULT 0')
   if 'media_path' not in message_cols:c.execute("ALTER TABLE group_messages ADD COLUMN media_path TEXT NOT NULL DEFAULT ''")
   if 'media_name' not in message_cols:c.execute("ALTER TABLE group_messages ADD COLUMN media_name TEXT NOT NULL DEFAULT ''")
   if 'media_size' not in message_cols:c.execute('ALTER TABLE group_messages ADD COLUMN media_size INTEGER NOT NULL DEFAULT 0')
  if not DATABASE_URL:
   invite_cols={row[1] for row in c.execute('PRAGMA table_info(invites)').fetchall()}
   if 'team_id' not in invite_cols:c.execute('ALTER TABLE invites ADD COLUMN team_id INTEGER')
  if DATABASE_URL:
   c.execute("ALTER TABLE songs ADD COLUMN IF NOT EXISTS source_url TEXT NOT NULL DEFAULT ''")
   c.execute("ALTER TABLE songs ADD COLUMN IF NOT EXISTS time_signature TEXT NOT NULL DEFAULT ''")
  song_cols={row[1] for row in c.execute('PRAGMA table_info(songs)').fetchall()} if not DATABASE_URL else {'source_url','time_signature'}
  if 'source_url' not in song_cols:c.execute("ALTER TABLE songs ADD COLUMN source_url TEXT NOT NULL DEFAULT ''")
  if 'time_signature' not in song_cols:c.execute("ALTER TABLE songs ADD COLUMN time_signature TEXT NOT NULL DEFAULT ''")
  team_cols={row[1] for row in c.execute('PRAGMA table_info(teams)').fetchall()} if not DATABASE_URL else {'category','call_room'}
  if 'category' not in team_cols:c.execute("ALTER TABLE teams ADD COLUMN category TEXT NOT NULL DEFAULT 'Servicio'")
  if 'call_room' not in team_cols:c.execute("ALTER TABLE teams ADD COLUMN call_room TEXT NOT NULL DEFAULT ''")
  event_cols={row[1] for row in c.execute('PRAGMA table_info(events)').fetchall()} if not DATABASE_URL else {'parent_event_id'}
  if 'parent_event_id' not in event_cols:c.execute('ALTER TABLE events ADD COLUMN parent_event_id INTEGER')
  if DATABASE_URL:c.execute("ALTER TABLE event_setlist_items ADD COLUMN IF NOT EXISTS key_override TEXT NOT NULL DEFAULT ''")
  else:
   setlist_cols={row[1] for row in c.execute('PRAGMA table_info(event_setlist_items)').fetchall()}
   if 'key_override' not in setlist_cols:c.execute("ALTER TABLE event_setlist_items ADD COLUMN key_override TEXT NOT NULL DEFAULT ''")
  c.execute('INSERT OR IGNORE INTO churches(id,name) VALUES(?,?)',('vida-nueva',CHURCH_NAME))
  user=c.execute('SELECT id FROM users WHERE email=?',(DEMO_EMAIL,)).fetchone()
  if not user:
   cur=c.execute('INSERT INTO users(email,password_hash,display_name) VALUES(?,?,?)',(DEMO_EMAIL,hash_pw(DEMO_PASSWORD),ADMIN_NAME)); uid=cur.lastrowid
  else:
   uid=user['id']
   if not DEMO_MODE:c.execute('UPDATE users SET password_hash=? WHERE id=?',(hash_pw(DEMO_PASSWORD),uid))
  c.execute('INSERT OR IGNORE INTO memberships(user_id,church_id,role) VALUES(?,?,?)',(uid,'vida-nueva','admin'))
  if DEMO_MODE:
   for team_name,team_desc in [('Banda','Instrumentistas y dirección musical'),('Voces','Voces principales y coros'),('Multimedia','Audio, letras y video'),('Bienvenida','Recepción y servicio')]:c.execute("INSERT OR IGNORE INTO teams(church_id,name,description,category,call_room,created_at) VALUES(?,?,?,'Servicio',?,?)",('vida-nueva',team_name,team_desc,'neuma-'+secrets.token_hex(12),int(time.time())))
   for group_name,category,description in [('Círculo de oración','Oración','Comparte motivos de oración y acompáñense durante la semana.'),('Discipulado inicial','Discipulado','Crezcan juntos en la fe y conversen sobre la Palabra.'),('Clase bíblica','Clases','Aprendizaje y estudio bíblico en comunidad.')]:c.execute('INSERT OR IGNORE INTO teams(church_id,name,description,category,call_room,created_at) VALUES(?,?,?,?,?,?)',('vida-nueva',group_name,description,category,'neuma-'+secrets.token_hex(12),int(time.time())))
   for t in c.execute("SELECT id,call_room FROM teams",()).fetchall():
    if not t['call_room'] or not re.fullmatch(r'[A-Za-z0-9-]{8,80}',t['call_room']):c.execute('UPDATE teams SET call_room=? WHERE id=?',('neuma-'+secrets.token_hex(12),t['id']))
   if not c.execute('SELECT 1 FROM songs WHERE church_id=? LIMIT 1',('vida-nueva',)).fetchone():
    for x in SEED: c.execute('INSERT INTO songs(church_id,id,title,artist,key,bpm,structure,lyrics,fav,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)',('vida-nueva',str(x[0]),*x[1:],int(time.time())))
   if not c.execute('SELECT 1 FROM events WHERE church_id=? LIMIT 1',('vida-nueva',)).fetchone():
    today=datetime.date.today()
    demo_events=[(0,10,'Servicio de celebración','Auditorio principal','service'),(2,19,'Ensayo de alabanza','Sala de música','rehearsal'),(5,20,'Noche de oración','Auditorio principal','event')]
    for offset,hour,title,details,event_type in demo_events:
     when=datetime.datetime.combine(today+datetime.timedelta(days=offset),datetime.time(hour=hour)).isoformat(timespec='minutes')
     c.execute('INSERT INTO events(church_id,title,event_date,details,event_type,created_by,created_at) VALUES(?,?,?,?,?,?,?)',('vida-nueva',title,when,details,event_type,uid,int(time.time())))
   c.execute('INSERT OR IGNORE INTO church_settings(church_id,verse_text,verse_reference,verse_image,updated_by,updated_at) VALUES(?,?,?,?,?,?)',('vida-nueva','Pero los que esperan a Jehová tendrán nuevas fuerzas; levantarán alas como las águilas.','Isaías 40:31','',uid,int(time.time())))
   if not c.execute('SELECT 1 FROM tasks WHERE church_id=? LIMIT 1',('vida-nueva',)).fetchone():
    for title,details in [('Preparar lista de canciones del domingo','Alabanza'),('Subir letras para proyección','Proyección'),('Confirmar músicos para el ensayo','Equipo de alabanza')]:c.execute('INSERT INTO tasks(church_id,title,details,due_at,created_by,created_at) VALUES(?,?,?,?,?,?)',('vida-nueva',title,details,'',uid,int(time.time())))

def push_ready():
 if not VAPID_PUBLIC_KEY or not (VAPID_PRIVATE_KEY or (VAPID_PRIVATE_KEY_FILE and Path(VAPID_PRIVATE_KEY_FILE).is_file())):return False
 try:import pywebpush;return True
 except ImportError:return False

def send_push_to_user(user_id,payload,church_id=None):
 if not push_ready():return
 try:
  from pywebpush import webpush, WebPushException
 except ImportError:return
 with conn() as c:rows=c.execute('SELECT endpoint,subscription_json FROM push_subscriptions WHERE user_id=? AND church_id=?',(user_id,church_id)).fetchall() if church_id else c.execute('SELECT endpoint,subscription_json FROM push_subscriptions WHERE user_id=?',(user_id,)).fetchall()
 for row in rows:
  try:webpush(subscription_info=json.loads(row['subscription_json']),data=json.dumps(payload,ensure_ascii=False),vapid_private_key=(VAPID_PRIVATE_KEY or VAPID_PRIVATE_KEY_FILE),vapid_claims={'sub':VAPID_SUBJECT},ttl=3600)
  except WebPushException as e:
   status=getattr(getattr(e,'response',None),'status_code',None)
   if status in (404,410):
    with conn() as c:c.execute('DELETE FROM push_subscriptions WHERE endpoint=? AND church_id=?',(row['endpoint'],church_id)) if church_id else c.execute('DELETE FROM push_subscriptions WHERE endpoint=?',(row['endpoint'],))
  except Exception as e:print('Push delivery failed:',str(e)[:180])

def add_notification(c,church_id,user_id,kind,title,body,link,created_by):
 if not user_id or int(user_id)==int(created_by):return
 now=int(time.time());title=title[:120];body=body[:500];link=link[:500]
 cur=c.execute('INSERT INTO notifications(church_id,user_id,kind,title,body,link,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)',(church_id,user_id,kind,title,body,link,created_by,now))
 try:threading.Thread(target=send_push_to_user,args=(int(user_id),{'title':title,'body':body,'link':link,'tag':f'neuma-{church_id}-{cur.lastrowid}'},church_id),daemon=True).start()
 except Exception:pass

def notify_team_chat(c,church_id,team_id,sender_id,sender_name,message,message_type='text'):
 team=c.execute('SELECT name FROM teams WHERE id=? AND church_id=?',(team_id,church_id)).fetchone()
 if not team:return
 recipients=c.execute("SELECT DISTINCT m.user_id FROM memberships m LEFT JOIN team_members tm ON tm.user_id=m.user_id AND tm.team_id=? AND tm.church_id=m.church_id WHERE m.church_id=? AND (tm.user_id IS NOT NULL OR m.role IN ('admin','editor')) AND m.user_id<>?",(team_id,church_id,sender_id)).fetchall()
 if message_type=='audio':preview='compartió un audio.'
 elif message_type=='image':preview='compartió una imagen.'
 elif message_type=='file':preview='compartió un archivo.'
 else:
  clean=' '.join(str(message or '').split())
  preview=(clean[:150]+'…') if len(clean)>150 else clean
 body=(str(sender_name or 'Un integrante')+': '+preview)[:500]
 for recipient in recipients:
  add_notification(c,church_id,int(recipient['user_id']),'chat_message','Nuevo mensaje en '+team['name'],body,'team:'+str(team_id),sender_id)

def song_obj(r): return {'id':r['id'],'title':r['title'],'artist':r['artist'],'key':r['key'],'bpm':r['bpm'],'time_signature':r['time_signature'] if 'time_signature' in r.keys() else '', 'structure':r['structure'],'lyrics':r['lyrics'],'source_url':r['source_url'] if 'source_url' in r.keys() else '', 'fav':bool(r['fav'])}

def event_obj(r, assigned=None):
 try: dt=datetime.datetime.fromisoformat(r['event_date'])
 except Exception: dt=datetime.datetime.now()
 months=['ENE','FEB','MAR','ABR','MAY','JUN','JUL','AGO','SEP','OCT','NOV','DIC']
 weekdays=['LUN','MAR','MIÉ','JUE','VIE','SÁB','DOM']
 meta=f"{weekdays[dt.weekday()]} {dt.day} {months[dt.month-1]} · {dt.strftime('%H:%M')}"
 if r['details']: meta+=f" · {r['details']}"
 return {'id':r['id'],'title':r['title'],'date':r['event_date'],'day':dt.strftime('%d'),'month':months[dt.month-1],'meta':meta,'type':r['event_type'],'location':r['details'],'assigned':assigned or [],'parent_event_id':r['parent_event_id'] if 'parent_event_id' in r.keys() else None}

class Handler(SimpleHTTPRequestHandler):
 server_version='NeumaDemo/0.2'
 def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
 def log_message(self,fmt,*args): print('%s - %s'%(self.address_string(),fmt%args))
 def send_json(self,status,obj,extra=None):
  body=json.dumps(obj,ensure_ascii=False).encode()
  self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store')
  for k,v in (extra or {}).items(): self.send_header(k,v)
  self.end_headers(); self.wfile.write(body)
 def send_bytes(self,status,body,content_type,extra=None):
  self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','private, no-store');self.send_header('X-Content-Type-Options','nosniff')
  for k,v in (extra or {}).items():self.send_header(k,v)
  self.end_headers();self.wfile.write(body)
 def body_json(self):
  n=int(self.headers.get('Content-Length','0'))
  path=urllib.parse.urlparse(self.path).path
  limit=5_000_000 if path=='/api/verse' else 3_000_000 if path.startswith('/api/teams/') and path.endswith('/messages') else 1_000_000
  if n>limit: raise ValueError('La solicitud supera el límite permitido')
  return json.loads(self.rfile.read(n) or b'{}')
 def cookie_header(self,sid,max_age):
  secure=os.environ.get('COOKIE_SECURE','').lower() in ('1','true','yes','on') or self.headers.get('X-Forwarded-Proto','').lower()=='https'
  return f"neuma_session={sid}; HttpOnly; SameSite=Lax; Path=/; Max-Age={max_age}"+('; Secure' if secure else '')
 def issue_session(self,user_id,status=200):
  sid=secrets.token_urlsafe(36);now=int(time.time());expires=now+SESSION_TTL
  with conn() as c:
   c.execute('DELETE FROM auth_sessions WHERE expires_at<=?',(now,))
   c.execute('INSERT INTO auth_sessions(token_hash,user_id,created_at,expires_at) VALUES(?,?,?,?)',(hashlib.sha256(sid.encode()).hexdigest(),user_id,now,expires))
  return self.send_json(status,{'ok':True},{'Set-Cookie':self.cookie_header(sid,SESSION_TTL)})
 def auth(self):
  sid=None
  for part in self.headers.get('Cookie','').split(';'):
   if part.strip().startswith('neuma_session='):sid=part.strip().split('=',1)[1]
  if not sid:return None
  token_hash=hashlib.sha256(sid.encode()).hexdigest();now=int(time.time())
  with conn() as c:
   data=c.execute('SELECT user_id,expires_at FROM auth_sessions WHERE token_hash=?',(token_hash,)).fetchone()
   if not data or data['expires_at']<now:
    c.execute('DELETE FROM auth_sessions WHERE token_hash=?',(token_hash,));return None
   row=c.execute('SELECT u.id,u.email,u.display_name,m.church_id,m.role,ch.name church_name FROM users u JOIN memberships m ON m.user_id=u.id JOIN churches ch ON ch.id=m.church_id WHERE u.id=?',(data['user_id'],)).fetchone()
  if not row:return None
  return (sid,row)
 def do_GET(self):
  path=urllib.parse.urlparse(self.path).path
  if path.startswith('/api/'):
   a=self.auth()
   if path=='/api/config':return self.send_json(200,{'demo_mode':DEMO_MODE,'demo_email':DEMO_EMAIL if DEMO_MODE else '','demo_password':DEMO_PASSWORD if DEMO_MODE else ''})
   if path=='/api/me':
    if not a: return self.send_json(401,{'error':'Inicia sesión'})
    _,u=a; return self.send_json(200,{'user':{'id':u['id'],'email':u['email'],'name':u['display_name'],'role':u['role']},'church':{'id':u['church_id'],'name':u['church_name']}})
   if not a: return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if path.startswith('/api/bible/rvr1909/'): 
    try:data=load_bible_rvr1909()
    except Exception:return self.send_json(503,{'error':'No está disponible el texto local RVR1909.'})
    books=data['books'];by_name={bible_text_key(b['name']):b for b in books}
    by_name.update({bible_text_key(b.get('source_name','')):b for b in books})
    query=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
    if path=='/api/bible/rvr1909/passage':
     book_name=(query.get('book') or [''])[0];book=by_name.get(bible_text_key(book_name))
     if not book:return self.send_json(404,{'error':'No encontramos ese libro en RVR1909.'})
     try:chapter=int((query.get('chapter') or ['1'])[0])
     except:return self.send_json(400,{'error':'Capítulo inválido.'})
     if chapter<1 or chapter>len(book['chapters']):return self.send_json(404,{'error':'Ese capítulo no existe.'})
     chapter_data=book['chapters'][chapter-1]
     try:nums=parse_bible_verse_selection((query.get('verses') or [''])[0],len(chapter_data))
     except ValueError as e:return self.send_json(400,{'error':str(e)})
     verses=[{'number':n,'text':chapter_data[n-1]} for n in nums if chapter_data[n-1]]
     selected=(query.get('verses') or [''])[0].strip();reference=book['name']+' '+str(chapter)+(':'+selected if selected else '')
     text='\n'.join(str(v['number'])+'. '+v['text'] for v in verses)
     return self.send_json(200,{'version':'RVR1909','reference':reference,'verses':verses,'text':text})
    if path=='/api/bible/rvr1909/search':
     term=(query.get('q') or [''])[0].strip()[:80];needle=bible_text_key(term)
     if len(needle)<2:return self.send_json(400,{'error':'Escribe al menos dos letras para buscar.'})
     hits=[]
     for book in books:
      for ci,chapter_data in enumerate(book['chapters'],1):
       for vi,text in enumerate(chapter_data,1):
        if needle in bible_text_key(text):
         reference=book['name']+' '+str(ci)+':'+str(vi)
         hits.append({'reference':reference,'book':book['name'],'chapter':ci,'verse':vi,'text':text})
         if len(hits)>=25:break
       if len(hits)>=25:break
      if len(hits)>=25:break
     return self.send_json(200,{'version':'RVR1909','query':term,'results':hits,'limit':25})
    return self.send_json(404,{'error':'Ruta bíblica no encontrada.'})
   if path=='/api/push/public-key':return self.send_json(200,{'public_key':VAPID_PUBLIC_KEY,'available':push_ready()})
   if path=='/api/push/status':
    query=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
    endpoint=(query.get('endpoint') or [''])[0].strip()
    if endpoint and len(endpoint)<=2000:
     with conn() as c:r=c.execute('SELECT 1 FROM push_subscriptions WHERE endpoint=? AND user_id=? AND church_id=? LIMIT 1',(endpoint,u['id'],u['church_id'])).fetchone()
    else:r=None
    return self.send_json(200,{'subscribed':bool(r),'available':push_ready()})
   if path=='/api/notifications':
    with conn() as c:
     rows=c.execute('SELECT id,kind,title,body,link,created_at,read_at FROM notifications WHERE church_id=? AND user_id=? ORDER BY id DESC LIMIT 50',(u['church_id'],u['id'])).fetchall()
     unread=c.execute('SELECT COUNT(*) n FROM notifications WHERE church_id=? AND user_id=? AND read_at IS NULL',(u['church_id'],u['id'])).fetchone()['n']
    return self.send_json(200,{'notifications':[dict(r) for r in rows],'unread_count':unread})
   if path=='/api/verse':
    with conn() as c:r=c.execute('SELECT verse_text,verse_reference,verse_image,updated_at FROM church_settings WHERE church_id=?',(u['church_id'],)).fetchone()
    if not r:return self.send_json(200,{'text':'','reference':'','image':''})
    return self.send_json(200,{'text':r['verse_text'],'reference':r['verse_reference'],'image':r['verse_image']})
   if path=='/api/tasks':
    with conn() as c:rows=c.execute('SELECT t.id,t.title,t.details,t.due_at,t.assigned_to,t.completed,u.display_name assigned_name FROM tasks t LEFT JOIN users u ON u.id=t.assigned_to WHERE t.church_id=? ORDER BY t.completed,t.id DESC',(u['church_id'],)).fetchall()
    return self.send_json(200,{'tasks':[{'id':r['id'],'title':r['title'],'details':r['details'],'due_at':r['due_at'],'assigned_to':r['assigned_to'],'assigned_name':r['assigned_name'],'completed':bool(r['completed'])} for r in rows]})
   if path=='/api/songs':
    with conn() as c: rows=c.execute('SELECT * FROM songs WHERE church_id=? ORDER BY title COLLATE NOCASE',(u['church_id'],)).fetchall()
    return self.send_json(200,{'songs':[song_obj(r) for r in rows]})
   if path=='/api/events':
    with conn() as c:
     rows=c.execute('SELECT * FROM events WHERE church_id=? ORDER BY event_date',(u['church_id'],)).fetchall()
     out=[]
     for r in rows:
      assigned=c.execute('SELECT u.id,u.display_name name,s.role_name role,s.group_name group_name FROM event_role_slots s JOIN users u ON u.id=s.user_id WHERE s.event_id=? AND s.church_id=? ORDER BY s.group_order,s.role_order',(r['id'],u['church_id'])).fetchall()
      out.append(event_obj(r,[{'id':x['id'],'name':x['name'],'role':x['role'],'group':x['group_name']} for x in assigned]))
    return self.send_json(200,{'events':out})
   if path.startswith('/api/events/') and path.endswith('/setlist'):
    try:eid=int(path.split('/')[-2])
    except:return self.send_json(400,{'error':'Evento inválido'})
    with conn() as c:
     ev=c.execute('SELECT id FROM events WHERE id=? AND church_id=?',(eid,u['church_id'])).fetchone()
     if not ev:return self.send_json(404,{'error':'Evento no encontrado'})
     rows=c.execute('SELECT i.id item_id,i.position,i.key_override,s.id,s.title,s.artist,s.key,s.bpm,s.structure,s.lyrics FROM event_setlist_items i JOIN songs s ON s.church_id=i.church_id AND s.id=i.song_id WHERE i.event_id=? AND i.church_id=? ORDER BY i.position',(eid,u['church_id'])).fetchall()
    return self.send_json(200,{'items':[{'id':r['item_id'],'position':r['position'],'song':{'id':r['id'],'title':r['title'],'artist':r['artist'],'key':r['key_override'] or r['key'],'base_key':r['key'],'key_override':r['key_override'],'bpm':r['bpm'],'structure':r['structure'],'lyrics':r['lyrics']}} for r in rows]})
   if path.startswith('/api/events/') and path.endswith('/roles'):
    try:eid=int(path.split('/')[-2])
    except:return self.send_json(400,{'error':'Evento inválido'})
    with conn() as c:
     ev=c.execute('SELECT id FROM events WHERE id=? AND church_id=?',(eid,u['church_id'])).fetchone()
     if not ev:return self.send_json(404,{'error':'Evento no encontrado'})
     has=c.execute('SELECT 1 FROM event_role_slots WHERE event_id=? LIMIT 1',(eid,)).fetchone()
     if not has:
      for gi,(group,roles) in enumerate(ROLE_GROUPS.items()):
       for ri,role_name in enumerate(roles):c.execute('INSERT OR IGNORE INTO event_role_slots(event_id,church_id,group_name,role_name,group_order,role_order) VALUES(?,?,?,?,?,?)',(eid,u['church_id'],group,role_name,gi,ri))
     rows=c.execute('SELECT s.group_name,s.role_name,s.group_order,s.role_order,s.user_id,u.display_name,u.email FROM event_role_slots s LEFT JOIN users u ON u.id=s.user_id WHERE s.event_id=? AND s.church_id=? ORDER BY s.group_order,s.role_order',(eid,u['church_id'])).fetchall()
    groups=[]
    for group in dict.fromkeys([x['group_name'] for x in rows]):
     groups.append({'name':group,'roles':[{'name':x['role_name'],'user_id':x['user_id'],'member_name':x['display_name'],'email':x['email']} for x in rows if x['group_name']==group]})
    return self.send_json(200,{'groups':groups})
   if path=='/api/projection':
    with conn() as c:rows=c.execute('SELECT id,item_type,title,reference,content,source_id,position FROM projection_items WHERE church_id=? ORDER BY position,id',(u['church_id'],)).fetchall()
    return self.send_json(200,{'items':[dict(r) for r in rows]})
   if path.startswith('/api/media/'):
    try:mid=int(path.rstrip('/').split('/')[-1])
    except:return self.send_json(400,{'error':'Imagen inválida'})
    with conn() as c:row=c.execute('SELECT media_path,media_type,filename FROM shared_media WHERE id=? AND church_id=?',(mid,u['church_id'])).fetchone()
    if not row:return self.send_json(404,{'error':'Imagen no encontrada'})
    file_path=Path(row['media_path']).resolve()
    if MEDIA_ROOT.resolve() not in file_path.parents or not file_path.is_file():return self.send_json(404,{'error':'Imagen no encontrada'})
    self.send_response(200);self.send_header('Content-Type',row['media_type']);self.send_header('Content-Length',str(file_path.stat().st_size));self.send_header('Cache-Control','private, no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Disposition',f"inline; filename*=UTF-8''{urllib.parse.quote(row['filename'])}");self.end_headers()
    try:
     with file_path.open('rb') as f:
      while True:
       chunk=f.read(256*1024)
       if not chunk:break
       self.wfile.write(chunk)
    except (BrokenPipeError,ConnectionResetError):pass
    return
   if path.startswith('/api/teams/') and (path.endswith('/audio') or path.endswith('/media')):
    parts=path.strip('/').split('/')
    if len(parts)!=6:return self.send_json(404,{'error':'Archivo no encontrado'})
    try:tid=int(parts[2]);mid=int(parts[4])
    except:return self.send_json(400,{'error':'Archivo inválido'})
    with conn() as c:
     allowed=u['role'] in ('admin','editor') or c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,u['id'],u['church_id'])).fetchone()
     if not allowed:return self.send_json(403,{'error':'Solo integrantes del grupo pueden abrir este archivo'})
     row=c.execute('SELECT media_data,media_type,media_path,media_name,media_size,message_type FROM group_messages WHERE id=? AND team_id=? AND church_id=?',(mid,tid,u['church_id'])).fetchone()
    if not row:return self.send_json(404,{'error':'Archivo no encontrado'})
    mime=row['media_type'] if row['media_type'] else 'application/octet-stream'
    media_path=row['media_path'] if 'media_path' in row.keys() else ''
    if media_path:
     file_path=Path(media_path).resolve()
     if MEDIA_ROOT.resolve() not in file_path.parents or not file_path.is_file():return self.send_json(404,{'error':'Archivo no encontrado'})
     size=file_path.stat().st_size;start=0;end=size-1;status=200
     range_header=self.headers.get('Range','')
     if range_header.startswith('bytes='):
      try:
       value=range_header[6:].split(',',1)[0].strip();left,right=value.split('-',1)
       if left:start=max(0,int(left));end=min(size-1,int(right)) if right else size-1
       elif right:start=max(0,size-int(right))
       if start> end or start>=size:raise ValueError()
       status=206
      except Exception:
       self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.send_header('Content-Length','0');self.end_headers();return
     length=end-start+1
     self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(length));self.send_header('Accept-Ranges','bytes');self.send_header('Cache-Control','private, no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Disposition',f"{'attachment' if row['message_type']=='file' else 'inline'}; filename*=UTF-8''{urllib.parse.quote(row['media_name'] or 'archivo')}")
     if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
     self.end_headers()
     try:
      with file_path.open('rb') as f:
       f.seek(start);remaining=length
       while remaining:
        chunk=f.read(min(1024*1024,remaining))
        if not chunk:break
        self.wfile.write(chunk);remaining-=len(chunk)
     except (BrokenPipeError,ConnectionResetError):pass
     return
    try:audio=base64.b64decode(row['media_data'],validate=True)
    except Exception:return self.send_json(500,{'error':'No se pudo leer el audio guardado'})
    if not audio or len(audio)>1_500_000:return self.send_json(500,{'error':'El audio guardado no es válido'})
    return self.send_bytes(200,audio,mime,{'Accept-Ranges':'none'})
   if path=='/api/teams':
    with conn() as c:
     rows=c.execute('SELECT t.id,t.name,t.description,t.category,t.call_room,COUNT(tm.user_id) member_count FROM teams t LEFT JOIN team_members tm ON tm.team_id=t.id AND tm.church_id=t.church_id WHERE t.church_id=? GROUP BY t.id ORDER BY t.category COLLATE NOCASE,t.name COLLATE NOCASE',(u['church_id'],)).fetchall()
    return self.send_json(200,{'teams':[{'id':r['id'],'name':r['name'],'description':r['description'],'category':r['category'],'member_count':r['member_count']} for r in rows]})
   if path.startswith('/api/teams/'):
    try:tid=int(path.split('/')[3])
    except:return self.send_json(400,{'error':'Grupo inválido'})
    with conn() as c:
     team=c.execute('SELECT id,name,description,category,call_room FROM teams WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone()
     if not team:return self.send_json(404,{'error':'Grupo no encontrado'})
     if path.endswith('/members'):
      with conn() as c:allowed=u['role'] in ('admin','editor') or c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,u['id'],u['church_id'])).fetchone()
      team_out=dict(team)
      if not allowed:team_out['call_room']=''
      rows=c.execute('SELECT u.id,u.display_name,u.email,tm.role_on_team FROM team_members tm JOIN users u ON u.id=tm.user_id WHERE tm.team_id=? AND tm.church_id=? ORDER BY u.display_name COLLATE NOCASE',(tid,u['church_id'])).fetchall()
      return self.send_json(200,{'team':team_out,'members':[{'id':r['id'],'name':r['display_name'],'email':r['email'],'role':r['role_on_team']} for r in rows]})
     if path.endswith('/messages'):
      with conn() as c:allowed=u['role'] in ('admin','editor') or c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,u['id'],u['church_id'])).fetchone()
      if not allowed:return self.send_json(403,{'error':'Solo los integrantes de este grupo pueden ver el chat'})
      query=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query);after=max(0,int((query.get('after') or ['0'])[0]))
      with conn() as c:rows=c.execute('SELECT m.id,m.message,m.created_at,m.message_type,m.media_type,m.media_duration,m.media_path,m.media_name,m.media_size,u.id user_id,u.display_name FROM group_messages m JOIN users u ON u.id=m.user_id WHERE m.team_id=? AND m.church_id=? AND m.id>? ORDER BY m.id DESC LIMIT 100',(tid,u['church_id'],after)).fetchall()
      rows=list(reversed(rows));return self.send_json(200,{'messages':[{'id':r['id'],'message':r['message'],'created_at':r['created_at'],'message_type':r['message_type'] if 'message_type' in r.keys() else 'text','media_type':r['media_type'] if 'media_type' in r.keys() else '','duration':r['media_duration'] if 'media_duration' in r.keys() else 0,'audio_url':f"/api/teams/{tid}/messages/{r['id']}/media" if ('media_path' in r.keys() and r['media_path']) else (f"/api/teams/{tid}/messages/{r['id']}/audio" if ('message_type' in r.keys() and r['message_type']=='audio') else ''),'media_url':f"/api/teams/{tid}/messages/{r['id']}/media" if ('media_path' in r.keys() and r['media_path']) else '', 'media_name':r['media_name'] if 'media_name' in r.keys() else '', 'media_size':r['media_size'] if 'media_size' in r.keys() else 0,'user_id':r['user_id'],'name':r['display_name']} for r in rows]})
    return self.send_json(404,{'error':'Ruta no encontrada'})
   if path=='/api/members':
    with conn() as c:
     rows=c.execute("SELECT u.id,u.email,u.display_name,m.role FROM users u JOIN memberships m ON m.user_id=u.id WHERE m.church_id=? ORDER BY CASE m.role WHEN 'admin' THEN 0 WHEN 'editor' THEN 1 ELSE 2 END,u.display_name COLLATE NOCASE",(u['church_id'],)).fetchall()
     count=len(rows)
    return self.send_json(200,{'members':[{'id':r['id'],'email':r['email'],'name':r['display_name'],'role':r['role']} for r in rows],'count':count,'limit':50})
   if path=='/api/invites':
    if u['role']!='admin': return self.send_json(403,{'error':'Solo la administradora puede gestionar invitaciones'})
    with conn() as c: rows=c.execute('SELECT id,role,created_at,expires_at,max_uses,uses,revoked FROM invites WHERE church_id=? ORDER BY id DESC',(u['church_id'],)).fetchall()
    return self.send_json(200,{'invites':[{'id':r['id'],'role':r['role'],'created_at':r['created_at'],'expires_at':r['expires_at'],'max_uses':r['max_uses'],'uses':r['uses'],'revoked':bool(r['revoked'])} for r in rows]})
   return self.send_json(404,{'error':'Ruta no encontrada'})
  if path=='/':self.path='/neuma-music.html';path='/neuma-music.html'
  if path not in ('/neuma-music.html','/sw.js','/manifest.webmanifest','/icon.svg','/icon-192.png','/icon-512.png','/neuma-brand.jpg','/projection-soft-slate.jpg','/projection-soft-sand.jpg','/projection-soft-forest.jpg','/rv1909.json.gz'):return self.send_error(404,'Not found')
  return super().do_GET()
 def handle_shared_image_upload(self):
  a=self.auth()
  if not a:return self.send_json(401,{'error':'Inicia sesión'})
  _,u=a
  if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no puede editar canciones'})
  try:n=int(self.headers.get('Content-Length','-1'))
  except:return self.send_json(400,{'error':'Tamaño de imagen inválido'})
  if n<1:return self.send_json(400,{'error':'La imagen está vacía'})
  if n>MAX_SHARED_IMAGE:return self.send_json(413,{'error':'La imagen supera 25 MB'})
  mime=self.headers.get('X-NEUMA-Media-Type','').split(';',1)[0].lower()
  if mime not in ('image/jpeg','image/png','image/webp','image/gif'):return self.send_json(415,{'error':'Usa una imagen JPG, PNG, WebP o GIF'})
  filename=Path(urllib.parse.unquote(self.headers.get('X-NEUMA-Filename','imagen')).replace('\\','/')).name[:180] or 'imagen'
  MEDIA_ROOT.mkdir(parents=True,exist_ok=True);dest=MEDIA_ROOT/(secrets.token_hex(16)+'.media');received=0
  try:
   with dest.open('wb') as f:
    while received<n:
     chunk=self.rfile.read(min(1024*1024,n-received))
     if not chunk:raise IOError('La conexión se interrumpió')
     f.write(chunk);received+=len(chunk)
   with conn() as c:
    cur=c.execute('INSERT INTO shared_media(church_id,uploaded_by,media_path,media_type,filename,size_bytes,created_at) VALUES(?,?,?,?,?,?,?)',(u['church_id'],u['id'],str(dest),mime,filename,received,int(time.time())))
    mid=cur.lastrowid
   return self.send_json(201,{'id':mid,'url':f'/api/media/{mid}','filename':filename,'size':received})
  except Exception as e:
   dest.unlink(missing_ok=True)
   return self.send_json(400,{'error':str(e)[:200] or 'No se pudo guardar la imagen'})
 def handle_team_upload(self,path):
  a=self.auth()
  if not a:return self.send_json(401,{'error':'Inicia sesión'})
  _,u=a
  try:tid=int(path.strip('/').split('/')[2])
  except:return self.send_json(400,{'error':'Grupo inválido'})
  try:n=int(self.headers.get('Content-Length','-1'))
  except:return self.send_json(400,{'error':'Tamaño de archivo inválido'})
  if n<1:return self.send_json(400,{'error':'El archivo está vacío'})
  if n>MAX_MEDIA_UPLOAD:return self.send_json(413,{'error':'El archivo supera el límite de 1 GB'})
  media_kind=self.headers.get('X-NEUMA-Media-Kind','file').lower()
  if media_kind not in ('audio','image','file'):return self.send_json(400,{'error':'Tipo de archivo inválido'})
  mime=self.headers.get('X-NEUMA-Media-Type','application/octet-stream').split(';',1)[0].lower()[:120]
  original=urllib.parse.unquote(self.headers.get('X-NEUMA-Filename','archivo'))
  filename=Path(original.replace('\\','/')).name[:180] or 'archivo'
  if any(ord(ch)<32 for ch in filename):filename='archivo'
  if media_kind=='audio' and not mime.startswith('audio/'):return self.send_json(415,{'error':'El archivo no parece ser un audio'})
  if media_kind=='image' and mime not in ('image/jpeg','image/png','image/webp','image/gif'):return self.send_json(415,{'error':'Usa una imagen JPG, PNG, WebP o GIF'})
  if media_kind=='file':mime='application/octet-stream'
  with conn() as c:
   team=c.execute('SELECT id FROM teams WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone()
   allowed=u['role'] in ('admin','editor') or c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,u['id'],u['church_id'])).fetchone()
  if not team:return self.send_json(404,{'error':'Grupo no encontrado'})
  if not allowed:return self.send_json(403,{'error':'Solo integrantes del grupo pueden enviar archivos'})
  MEDIA_ROOT.mkdir(parents=True,exist_ok=True)
  filename_disk=secrets.token_hex(16)+'.media'; dest=MEDIA_ROOT/filename_disk;received=0
  try:
   with dest.open('wb') as f:
    while received<n:
     chunk=self.rfile.read(min(1024*1024,n-received))
     if not chunk:raise IOError('La conexión se interrumpió antes de completar el archivo')
     f.write(chunk);received+=len(chunk)
   message=f'{filename}' if media_kind=='file' else ('Imagen' if media_kind=='image' else 'Audio')
   now=int(time.time())
   with conn() as c:
    cur=c.execute('INSERT INTO group_messages(team_id,church_id,user_id,message,created_at,message_type,media_type,media_path,media_name,media_size) VALUES(?,?,?,?,?,?,?,?,?,?)',(tid,u['church_id'],u['id'],message,now,media_kind,mime,str(dest),filename,received))
    row=c.execute('SELECT m.id,m.message,m.created_at,m.message_type,m.media_type,m.media_name,m.media_size,u.id user_id,u.display_name FROM group_messages m JOIN users u ON u.id=m.user_id WHERE m.id=?',(cur.lastrowid,)).fetchone()
    notify_team_chat(c,u['church_id'],tid,u['id'],u['display_name'],message,media_kind)
   mid=row['id'];url=f'/api/teams/{tid}/messages/{mid}/media'
   return self.send_json(201,{'message':{'id':mid,'message':row['message'],'created_at':row['created_at'],'message_type':row['message_type'],'media_type':row['media_type'],'media_name':row['media_name'],'media_size':row['media_size'],'media_url':url,'audio_url':url if media_kind=='audio' else '','user_id':row['user_id'],'name':row['display_name']}})
  except Exception as e:
   try:dest.unlink(missing_ok=True)
   except Exception:pass
   return self.send_json(400,{'error':str(e)[:200] or 'No se pudo guardar el archivo'})
 def do_POST(self):
  path=urllib.parse.urlparse(self.path).path
  if path.startswith('/api/teams/') and path.endswith('/messages/upload'):
   return self.handle_team_upload(path)
  if path=='/api/media/upload':
   return self.handle_shared_image_upload()
  try: data=self.body_json()
  except Exception as e: return self.send_json(400,{'error':str(e)})
  if path=='/api/register-church':
   client_ip=self.client_address[0] if getattr(self,'client_address',None) else 'unknown'
   if not allow_church_registration(client_ip):return self.send_json(429,{'error':'Se alcanzó el límite temporal de registros desde esta conexión. Intenta más tarde.'})
   email=str(data.get('email','')).strip().lower()[:254]
   name=str(data.get('name','')).strip()[:120]
   church_name=str(data.get('church_name','')).strip()[:120]
   password=str(data.get('password',''))
   if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or not name or len(name)<2 or not church_name or len(church_name)<2 or len(password)<10 or len(password)>256:
    return self.send_json(400,{'error':'Completa nombre, iglesia, correo válido y contraseña de 10 a 256 caracteres.'})
   church_id='church-'+secrets.token_hex(12);now=int(time.time())
   default_teams=[('Banda','Instrumentistas y dirección musical','Servicio'),('Voces','Voces principales y coros','Servicio'),('Multimedia','Audio, letras y video','Servicio'),('Bienvenida','Recepción y servicio','Servicio'),('Círculo de oración','Comparte motivos de oración y acompáñense durante la semana.','Oración'),('Discipulado inicial','Crezcan juntos en la fe y conversen sobre la Palabra.','Discipulado'),('Clase bíblica','Aprendizaje y estudio bíblico.','Clases')]
   try:
    with conn() as c:
     c.execute('BEGIN IMMEDIATE')
     if c.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone():return self.send_json(409,{'error':'Ese correo ya tiene una cuenta. Inicia sesión o usa otro correo.'})
     c.execute('INSERT INTO churches(id,name) VALUES(?,?)',(church_id,church_name))
     cur=c.execute('INSERT INTO users(email,password_hash,display_name) VALUES(?,?,?)',(email,hash_pw(password),name));user_id=cur.lastrowid
     c.execute('INSERT INTO memberships(user_id,church_id,role) VALUES(?,?,?)',(user_id,church_id,'admin'))
     for team_name,description,category in default_teams:
      c.execute('INSERT INTO teams(church_id,name,description,category,call_room,created_at) VALUES(?,?,?,?,?,?)',(church_id,team_name,description,category,'neuma-'+secrets.token_hex(12),now))
     c.execute('INSERT INTO church_settings(church_id,verse_text,verse_reference,verse_image,updated_by,updated_at) VALUES(?,?,?,?,?,?)',(church_id,'Pero los que esperan a Jehová tendrán nuevas fuerzas; levantarán alas como las águilas.','Isaías 40:31','',user_id,now))
   except DB_INTEGRITY_ERRORS:return self.send_json(409,{'error':'No se pudo crear la iglesia; revisa el correo e intenta de nuevo.'})
   return self.issue_session(user_id,201)
  if path=='/api/join':
   email=str(data.get('email','')).strip().lower()[:254]; name=str(data.get('name','')).strip()[:120]; password=str(data.get('password','')); code=str(data.get('code','')).strip().upper()
   if '@' not in email or len(password)<10 or not name or not code: return self.send_json(400,{'error':'Completa nombre, correo, código y contraseña (mínimo 10 caracteres).'})
   code_hash=hashlib.sha256(code.encode()).hexdigest(); now=int(time.time())
   try:
    with conn() as c:
     c.execute('BEGIN IMMEDIATE')
     inv=c.execute('SELECT * FROM invites WHERE code_hash=? AND revoked=0 AND expires_at>? AND uses<max_uses',(code_hash,now)).fetchone()
     if not inv: return self.send_json(400,{'error':'El código no existe, venció o ya fue utilizado.'})
     count=c.execute('SELECT COUNT(*) n FROM memberships WHERE church_id=?',(inv['church_id'],)).fetchone()['n']
     if count>=50: return self.send_json(400,{'error':'El espacio ya alcanzó el límite de 50 miembros.'})
     if c.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone(): return self.send_json(409,{'error':'Ese correo ya tiene cuenta. Pide a la administradora que te agregue.'})
     cur=c.execute('INSERT INTO users(email,password_hash,display_name) VALUES(?,?,?)',(email,hash_pw(password),name));uid=cur.lastrowid
     c.execute('INSERT INTO memberships(user_id,church_id,role) VALUES(?,?,?)',(uid,inv['church_id'],inv['role']))
     team_id=inv['team_id'] if 'team_id' in inv.keys() else None
     if team_id:
      group=c.execute('SELECT id,name FROM teams WHERE id=? AND church_id=?',(team_id,inv['church_id'])).fetchone()
      if group:
       c.execute('INSERT INTO team_members(team_id,user_id,church_id,role_on_team,joined_at) VALUES(?,?,?,?,?) ON CONFLICT(team_id,user_id) DO NOTHING',(team_id,uid,inv['church_id'],'Integrante',now))
       add_notification(c,inv['church_id'],uid,'group_added','Ya formas parte de un grupo',f'Te uniste a {group['name']} al crear tu cuenta.',f'team:{team_id}',inv['created_by'])
     c.execute('UPDATE invites SET uses=uses+1 WHERE id=?',(inv['id'],))
   except DB_INTEGRITY_ERRORS: return self.send_json(409,{'error':'No se pudo crear la cuenta con esos datos.'})
   return self.issue_session(uid,201)
  if path=='/api/login':
   email=str(data.get('email','')).strip().lower(); password=str(data.get('password',''))
   with conn() as c: u=c.execute('SELECT id,password_hash FROM users WHERE email=?',(email,)).fetchone()
   if not u or not verify_pw(password,u['password_hash']): return self.send_json(401,{'error':'Correo o contraseña incorrectos'})
   return self.issue_session(u['id'],200)
  if path=='/api/link-metadata':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   raw=str(data.get('url','')).strip()[:2000]
   try: parsed=urllib.parse.urlparse(raw)
   except Exception:return self.send_json(400,{'error':'Enlace inválido'})
   host=(parsed.hostname or '').lower();pathpart=parsed.path or ''
   youtube=host in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be') and (host=='youtu.be' or pathpart.startswith(('/watch','/shorts/','/embed/','/live/')))
   spotify=host in ('open.spotify.com','www.open.spotify.com') and re.match(r'^/(track|album|playlist|episode|show)/[A-Za-z0-9]+(?:/|$)',pathpart)
   if parsed.scheme!='https' or not (youtube or spotify):return self.send_json(400,{'error':'Pega un enlace HTTPS directo de una canción de YouTube o Spotify.'})
   endpoint='https://www.youtube.com/oembed?'+urllib.parse.urlencode({'url':raw,'format':'json'}) if youtube else 'https://open.spotify.com/oembed?'+urllib.parse.urlencode({'url':raw})
   try:
    req=urllib.request.Request(endpoint,headers={'User-Agent':'NEUMA/1.0 (music metadata lookup)'})
    with urllib.request.urlopen(req,timeout=8) as response: metadata=json.loads(response.read(512000).decode('utf-8'))
    title=str(metadata.get('title','')).strip()[:300];creator=str(metadata.get('author_name','')).strip()[:200]
    if spotify and not creator:
     item=re.match(r'^/(track|album|playlist|episode|show)/([A-Za-z0-9]+)',pathpart)
     if item:
      try:
       page_req=urllib.request.Request(f'https://open.spotify.com/embed/{item.group(1)}/{item.group(2)}',headers={'User-Agent':'Mozilla/5.0 (compatible; NEUMA metadata lookup)'})
       with urllib.request.urlopen(page_req,timeout=8) as page_response: page=page_response.read(1_000_000).decode('utf-8','ignore')
       embedded=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',page,re.S)
       if embedded:
        page_data=json.loads(embedded.group(1));entity=page_data.get('props',{}).get('pageProps',{}).get('state',{}).get('data',{}).get('entity',{})
        names=[str(a.get('name','')).strip() for a in entity.get('artists',[]) if isinstance(a,dict) and a.get('name')]
        creator=', '.join(names)[:200]
      except Exception:pass
    if not title:return self.send_json(422,{'error':'La plataforma no devolvió un título. Revisa que el enlace sea público y válido.'})
    return self.send_json(200,{'provider':'YouTube' if youtube else 'Spotify','title':title,'artist':creator,'creator_label':'Canal' if youtube else 'Artista'})
   except (urllib.error.URLError,TimeoutError,ValueError,json.JSONDecodeError) as e:return self.send_json(422,{'error':'No se pudo consultar ese enlace. Comprueba que sea público y vuelve a intentarlo.'})
  if path=='/api/push/subscribe':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if not push_ready():return self.send_json(503,{'error':'Falta instalar pywebpush y configurar las claves VAPID del servidor'})
   sub=data.get('subscription') if isinstance(data,dict) else None
   if not isinstance(sub,dict) or not isinstance(sub.get('keys'),dict):return self.send_json(400,{'error':'Suscripción del navegador inválida'})
   endpoint=str(sub.get('endpoint','')).strip()
   if not endpoint.startswith('https://') or len(endpoint)>2000:return self.send_json(400,{'error':'Endpoint de notificaciones inválido'})
   if not sub['keys'].get('p256dh') or not sub['keys'].get('auth'):return self.send_json(400,{'error':'Faltan las claves de la suscripción'})
   with conn() as c:c.execute('INSERT INTO push_subscriptions(endpoint,church_id,user_id,subscription_json,created_at) VALUES(?,?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET church_id=excluded.church_id,user_id=excluded.user_id,subscription_json=excluded.subscription_json',(endpoint,u['church_id'],u['id'],json.dumps(sub),int(time.time())))
   return self.send_json(201,{'ok':True})
  if path=='/api/verse':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role']!='admin':return self.send_json(403,{'error':'Solo la administradora principal puede elegir el versículo del día'})
   text=str(data.get('text','')).strip()[:5000];reference=str(data.get('reference','')).strip()[:120];image=str(data.get('image',''))
   verse_presets={'/projection-soft-slate.jpg','/projection-soft-sand.jpg','/projection-soft-forest.jpg'}
   image_is_data=image.startswith(('data:image/png;base64,','data:image/jpeg;base64,','data:image/webp;base64,'))
   if (image and image not in verse_presets and not image_is_data) or (image_is_data and len(image)>3_900_000):return self.send_json(400,{'error':'Elige uno de los fondos integrados o una imagen PNG, JPG o WebP comprimida debajo de 3 MB.'})
   if not text or not reference:return self.send_json(400,{'error':'Escribe el versículo y su referencia.'})
   with conn() as c:c.execute('INSERT INTO church_settings(church_id,verse_text,verse_reference,verse_image,updated_by,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(church_id) DO UPDATE SET verse_text=excluded.verse_text,verse_reference=excluded.verse_reference,verse_image=excluded.verse_image,updated_by=excluded.updated_by,updated_at=excluded.updated_at',(u['church_id'],text,reference,image,u['id'],int(time.time())))
   return self.send_json(200,{'ok':True})
  if path=='/api/tasks':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite crear tareas'})
   title=str(data.get('title','')).strip()[:180];details=str(data.get('details','')).strip()[:300];due_at=str(data.get('due_at',''))[:80];assigned=data.get('assigned_to')
   if not title:return self.send_json(400,{'error':'Escribe un nombre para la tarea'})
   if assigned not in (None,''):
    with conn() as c:
     if not c.execute('SELECT 1 FROM memberships WHERE church_id=? AND user_id=?',(u['church_id'],assigned)).fetchone():return self.send_json(400,{'error':'La persona asignada no pertenece al equipo'})
   with conn() as c:
    cur=c.execute('INSERT INTO tasks(church_id,title,details,due_at,assigned_to,created_by,created_at) VALUES(?,?,?,?,?,?,?)',(u['church_id'],title,details,due_at,assigned or None,u['id'],int(time.time())));tid=cur.lastrowid
    if assigned:add_notification(c,u['church_id'],int(assigned),'task_assigned','Nueva tarea asignada',title,'inicio',u['id'])
   return self.send_json(201,{'id':tid,'ok':True})
  if path=='/api/projection':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite preparar proyección'})
   item_type=str(data.get('item_type',''))
   if item_type not in ('song','verse'):return self.send_json(400,{'error':'Tipo de elemento inválido'})
   title=str(data.get('title','')).strip()[:200];reference=str(data.get('reference','')).strip()[:120];content=str(data.get('content',''))[:60000];source_id=str(data.get('source_id',''))[:80]
   if not title:return self.send_json(400,{'error':'Agrega un título o referencia'})
   with conn() as c:
    pos=c.execute('SELECT COALESCE(MAX(position),0)+1 n FROM projection_items WHERE church_id=?',(u['church_id'],)).fetchone()['n']
    cur=c.execute('INSERT INTO projection_items(church_id,item_type,title,reference,content,source_id,position,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(u['church_id'],item_type,title,reference,content,source_id,pos,u['id'],int(time.time())))
   return self.send_json(201,{'item':{'id':cur.lastrowid,'item_type':item_type,'title':title,'reference':reference,'content':content,'source_id':source_id,'position':pos}})
  if path.startswith('/api/teams/') and path.endswith('/invites'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Solo administración y editores pueden invitar a un grupo'})
   try:tid=int(path.strip('/').split('/')[2])
   except:return self.send_json(400,{'error':'Grupo inválido'})
   with conn() as c:
    team=c.execute('SELECT id,name FROM teams WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone()
    if not team:return self.send_json(404,{'error':'Grupo no encontrado'})
    c.execute('BEGIN IMMEDIATE')
    count=c.execute('SELECT COUNT(*) n FROM memberships WHERE church_id=?',(u['church_id'],)).fetchone()['n']
    open_inv=c.execute('SELECT COUNT(*) n FROM invites WHERE church_id=? AND revoked=0 AND expires_at>? AND uses<max_uses',(u['church_id'],int(time.time()))).fetchone()['n']
    if count+open_inv>=50:return self.send_json(400,{'error':'No hay espacios disponibles para más invitaciones.'})
    code='NEUMA-'+secrets.token_hex(3).upper();now=int(time.time());expires=now+7*86400
    cur=c.execute('INSERT INTO invites(church_id,code_hash,role,created_by,created_at,expires_at,team_id) VALUES(?,?,?,?,?,?,?)',(u['church_id'],hashlib.sha256(code.encode()).hexdigest(),'viewer',u['id'],now,expires,tid))
   return self.send_json(201,{'id':cur.lastrowid,'code':code,'role':'viewer','team_id':tid,'team_name':team['name'],'expires_at':expires})
  if path.startswith('/api/teams/') and path.endswith('/messages'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   try:tid=int(path.split('/')[3])
   except:return self.send_json(400,{'error':'Grupo inválido'})
   message_type=str(data.get('message_type') or 'text')
   if message_type not in ('text','audio'):return self.send_json(400,{'error':'Tipo de mensaje inválido'})
   message=str(data.get('message','')).strip();media_data='';media_type='';duration=0
   if message_type=='text':
    if not message:return self.send_json(400,{'error':'Escribe un mensaje'})
    if len(message)>2000:return self.send_json(400,{'error':'El mensaje no puede superar 2,000 caracteres'})
   else:
    raw=str(data.get('audio_data') or '')
    media_type=str(data.get('media_type') or '').split(';',1)[0].lower()
    if media_type not in ('audio/webm','audio/ogg','audio/mp4','audio/mpeg','audio/wav'):return self.send_json(400,{'error':'Formato de audio no compatible'})
    try:duration=int(data.get('duration') or 0)
    except:return self.send_json(400,{'error':'Duración de audio inválida'})
    if duration<1 or duration>90:return self.send_json(400,{'error':'El audio debe durar entre 1 y 90 segundos'})
    if len(raw)>2_100_000:return self.send_json(413,{'error':'El audio supera el tamaño permitido'})
    try:decoded=base64.b64decode(raw,validate=True)
    except Exception:return self.send_json(400,{'error':'El archivo de audio no es válido'})
    if not decoded or len(decoded)>1_500_000:return self.send_json(413,{'error':'El audio supera 1.5 MB. Graba un mensaje más corto.'})
    media_data=base64.b64encode(decoded).decode('ascii');message='Audio de voz'
   with conn() as c:
    if not c.execute('SELECT 1 FROM teams WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone():return self.send_json(404,{'error':'Grupo no encontrado'})
    if u['role'] not in ('admin','editor') and not c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,u['id'],u['church_id'])).fetchone():return self.send_json(403,{'error':'Solo los integrantes de este grupo pueden enviar mensajes'})
    cur=c.execute('INSERT INTO group_messages(team_id,church_id,user_id,message,created_at,message_type,media_data,media_type,media_duration) VALUES(?,?,?,?,?,?,?,?,?)',(tid,u['church_id'],u['id'],message,int(time.time()),message_type,media_data,media_type,duration))
    row=c.execute('SELECT m.id,m.message,m.created_at,m.message_type,m.media_type,m.media_duration,u.id user_id,u.display_name FROM group_messages m JOIN users u ON u.id=m.user_id WHERE m.id=?',(cur.lastrowid,)).fetchone()
    notify_team_chat(c,u['church_id'],tid,u['id'],u['display_name'],message,message_type)
   mid=row['id'];return self.send_json(201,{'message':{'id':mid,'message':row['message'],'created_at':row['created_at'],'message_type':row['message_type'],'media_type':row['media_type'],'duration':row['media_duration'],'audio_url':f'/api/teams/{tid}/messages/{mid}/audio' if message_type=='audio' else '','user_id':row['user_id'],'name':row['display_name']}})
  if path=='/api/teams':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite crear grupos'})
   name=str(data.get('name','')).strip()[:80];description=str(data.get('description','')).strip()[:300];category=str(data.get('category','Oración')).strip()
   if category not in ('Oración','Discipulado','Clases','Servicio'):return self.send_json(400,{'error':'Elige una categoría válida'})
   if not name:return self.send_json(400,{'error':'Escribe un nombre para el grupo'})
   call_room='neuma-'+secrets.token_hex(12)
   try:
    with conn() as c:cur=c.execute('INSERT INTO teams(church_id,name,description,category,call_room,created_at) VALUES(?,?,?,?,?,?)',(u['church_id'],name,description,category,call_room,int(time.time())));tid=cur.lastrowid
   except DB_INTEGRITY_ERRORS:return self.send_json(409,{'error':'Ya existe un grupo con ese nombre'})
   return self.send_json(201,{'team':{'id':tid,'name':name,'description':description,'category':category,'call_room':call_room,'member_count':0}})
  if path.startswith('/api/teams/') and path.endswith('/members'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite gestionar equipos'})
   parts=path.strip('/').split('/')
   try:
    if len(parts)!=4 or parts[0]!='api' or parts[1]!='teams' or parts[3]!='members':raise ValueError('ruta')
    tid=int(parts[2])
   except:return self.send_json(400,{'error':'No se pudo identificar el grupo. Cierra y vuelve a abrirlo.'})
   raw_member=data.get('user_id',data.get('member_id',data.get('id')))
   if isinstance(raw_member,dict):raw_member=raw_member.get('id',raw_member.get('user_id'))
   try:member_id=int(str(raw_member).strip())
   except:return self.send_json(400,{'error':'No se pudo identificar a la persona seleccionada. Actualiza la lista de integrantes e inténtalo de nuevo.'})
   if member_id<1:return self.send_json(400,{'error':'Selecciona una persona válida.'})
   role=str(data.get('role','Integrante')).strip()[:80] or 'Integrante'
   with conn() as c:
    if not c.execute('SELECT 1 FROM teams WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone():return self.send_json(404,{'error':'Equipo no encontrado'})
    if not c.execute('SELECT 1 FROM memberships WHERE user_id=? AND church_id=?',(member_id,u['church_id'])).fetchone():return self.send_json(400,{'error':'La persona no pertenece al equipo'})
    team=c.execute('SELECT name FROM teams WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone()
    existed=c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,member_id,u['church_id'])).fetchone()
    c.execute('INSERT INTO team_members(team_id,user_id,church_id,role_on_team,joined_at) VALUES(?,?,?,?,?) ON CONFLICT(team_id,user_id) DO UPDATE SET role_on_team=excluded.role_on_team',(tid,member_id,u['church_id'],role,int(time.time())))
    if not existed:add_notification(c,u['church_id'],member_id,'group_added','Te agregaron a un grupo',f'Ahora formas parte de {team['name']}.',f'team:{tid}',u['id'])
   return self.send_json(200,{'ok':True})
  if path=='/api/events':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite crear eventos'})
   title=str(data.get('title','')).strip()[:180];details=str(data.get('details','')).strip()[:1000];event_type=str(data.get('type','event'))
   if event_type not in ('service','rehearsal','event'):event_type='event'
   event_date=str(data.get('date','')).strip() or datetime.datetime.now().isoformat(timespec='minutes')
   try: datetime.datetime.fromisoformat(event_date)
   except ValueError:return self.send_json(400,{'error':'Fecha u hora inválida'})
   if not title:return self.send_json(400,{'error':'Escribe un nombre para el evento'})
   assignees=data.get('assignees',[]);assignees=assignees if isinstance(assignees,list) else []
   parent_id=data.get('parent_event_id')
   with conn() as c:
    if parent_id and not c.execute('SELECT 1 FROM events WHERE id=? AND church_id=?',(parent_id,u['church_id'])).fetchone():return self.send_json(400,{'error':'El evento principal no existe'})
    cur=c.execute('INSERT INTO events(church_id,title,event_date,details,event_type,created_by,created_at,parent_event_id) VALUES(?,?,?,?,?,?,?,?)',(u['church_id'],title,event_date,details,event_type,u['id'],int(time.time()),parent_id))
    event_id=cur.lastrowid
    for gi,(group,roles) in enumerate(ROLE_GROUPS.items()):
     for ri,role_name in enumerate(roles):c.execute('INSERT INTO event_role_slots(event_id,church_id,group_name,role_name,group_order,role_order) VALUES(?,?,?,?,?,?)',(event_id,u['church_id'],group,role_name,gi,ri))
    for member_id in assignees[:50]:
     row=c.execute('SELECT user_id FROM memberships WHERE church_id=? AND user_id=?',(u['church_id'],member_id)).fetchone()
     if row:c.execute('INSERT OR IGNORE INTO event_assignments(event_id,user_id,church_id,role_on_event) VALUES(?,?,?,?)',(event_id,row['user_id'],u['church_id'],'Participante'))
    row=c.execute('SELECT * FROM events WHERE id=?',(event_id,)).fetchone()
   return self.send_json(201,{'event':event_obj(row)})
  if path.startswith('/api/events/') and path.endswith('/setlist'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite editar setlists'})
   try:eid=int(path.split('/')[-2])
   except:return self.send_json(400,{'error':'Evento inválido'})
   song_id=str(data.get('song_id',''))[:80]
   with conn() as c:
    if not c.execute('SELECT 1 FROM events WHERE id=? AND church_id=?',(eid,u['church_id'])).fetchone():return self.send_json(404,{'error':'Evento no encontrado'})
    if not c.execute('SELECT 1 FROM songs WHERE church_id=? AND id=?',(u['church_id'],song_id)).fetchone():return self.send_json(404,{'error':'Canción no encontrada en el repertorio'})
    pos=c.execute('SELECT COALESCE(MAX(position),0)+1 n FROM event_setlist_items WHERE event_id=? AND church_id=?',(eid,u['church_id'])).fetchone()['n']
    try:cur=c.execute('INSERT INTO event_setlist_items(event_id,church_id,song_id,position,created_by,created_at) VALUES(?,?,?,?,?,?)',(eid,u['church_id'],song_id,pos,u['id'],int(time.time())))
    except DB_INTEGRITY_ERRORS:return self.send_json(409,{'error':'La canción ya está en el setlist'})
   return self.send_json(201,{'ok':True,'id':cur.lastrowid})
  if path.startswith('/api/events/') and path.endswith('/assignments'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite asignar participantes'})
   try:eid=int(path.split('/')[-2])
   except:return self.send_json(400,{'error':'Evento inválido'})
   group=str(data.get('group',''))[:80];role_name=str(data.get('role',''))[:100];member_id=data.get('user_id')
   with conn() as c:
    event=c.execute('SELECT id,title FROM events WHERE id=? AND church_id=?',(eid,u['church_id'])).fetchone()
    slot=c.execute('SELECT id,user_id FROM event_role_slots WHERE event_id=? AND church_id=? AND group_name=? AND role_name=?',(eid,u['church_id'],group,role_name)).fetchone()
    if not event or not slot:return self.send_json(404,{'error':'Puesto de evento no encontrado'})
    old_member=slot['user_id']
    if member_id in (None,''):
     c.execute('UPDATE event_role_slots SET user_id=NULL WHERE id=?',(slot['id'],))
    else:
     member=c.execute('SELECT user_id FROM memberships WHERE church_id=? AND user_id=?',(u['church_id'],member_id)).fetchone()
     if not member:return self.send_json(400,{'error':'La persona no pertenece al equipo'})
     c.execute('UPDATE event_role_slots SET user_id=? WHERE id=?',(member['user_id'],slot['id']))
     if int(member['user_id'])!=int(old_member or 0):add_notification(c,u['church_id'],member['user_id'],'role_assigned','Te asignaron un rol',f'{role_name} · {event['title']}',f'event:{eid}',u['id'])
   return self.send_json(200,{'ok':True})
  if path.startswith('/api/events/') and path.endswith('/role-list'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite editar puestos'})
   try:eid=int(path.split('/')[-2])
   except:return self.send_json(400,{'error':'Evento inválido'})
   group=str(data.get('group',''))[:80];roles=data.get('roles',[])
   if group not in ROLE_GROUPS or not isinstance(roles,list) or len(roles)>20:return self.send_json(400,{'error':'Grupo o lista de puestos inválida'})
   names=[]
   for r in roles:
    name=str(r).strip()[:100]
    if name and name not in names:names.append(name)
   with conn() as c:
    event=c.execute('SELECT id FROM events WHERE id=? AND church_id=?',(eid,u['church_id'])).fetchone()
    if not event:return self.send_json(404,{'error':'Evento no encontrado'})
    for ri,name in enumerate(names):c.execute('INSERT INTO event_role_slots(event_id,church_id,group_name,role_name,group_order,role_order) VALUES(?,?,?,?,?,?) ON CONFLICT(event_id,group_name,role_name) DO UPDATE SET role_order=excluded.role_order',(eid,u['church_id'],group,name,list(ROLE_GROUPS).index(group),ri))
    if names:
     marks=','.join('?' for _ in names);c.execute(f'DELETE FROM event_role_slots WHERE event_id=? AND group_name=? AND role_name NOT IN ({marks})',(eid,group,*names))
    else:c.execute('DELETE FROM event_role_slots WHERE event_id=? AND group_name=?',(eid,group))
   return self.send_json(200,{'ok':True})
  if path=='/api/invites':
   a=self.auth()
   if not a: return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role']!='admin': return self.send_json(403,{'error':'Solo la administradora puede invitar miembros'})
   role=str(data.get('role','viewer'))
   if role not in ('viewer','editor'): return self.send_json(400,{'error':'Rol de invitación inválido'})
   days=max(1,min(30,int(data.get('days',7))))
   with conn() as c:
    c.execute('BEGIN IMMEDIATE')
    count=c.execute('SELECT COUNT(*) n FROM memberships WHERE church_id=?',(u['church_id'],)).fetchone()['n']
    open_inv=c.execute('SELECT COUNT(*) n FROM invites WHERE church_id=? AND revoked=0 AND expires_at>? AND uses<max_uses',(u['church_id'],int(time.time()))).fetchone()['n']
    if count+open_inv>=50:return self.send_json(400,{'error':'No hay espacios disponibles para más invitaciones.'})
    code='NEUMA-'+secrets.token_hex(3).upper();now=int(time.time());expires=now+days*86400
    cur=c.execute('INSERT INTO invites(church_id,code_hash,role,created_by,created_at,expires_at) VALUES(?,?,?,?,?,?)',(u['church_id'],hashlib.sha256(code.encode()).hexdigest(),role,u['id'],now,expires))
    invite_id=cur.lastrowid
   return self.send_json(201,{'id':invite_id,'code':code,'role':role,'expires_at':expires})
  if path.startswith('/api/invites/') and path.endswith('/revoke'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role']!='admin':return self.send_json(403,{'error':'Sin permiso'})
   try: iid=int(path.split('/')[-2])
   except: return self.send_json(400,{'error':'ID inválido'})
   with conn() as c:c.execute('UPDATE invites SET revoked=1 WHERE id=? AND church_id=?',(iid,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path=='/api/logout':
   a=self.auth()
   if a:
    with conn() as c:c.execute('DELETE FROM auth_sessions WHERE token_hash=?',(hashlib.sha256(a[0].encode()).hexdigest(),))
   secure=os.environ.get('COOKIE_SECURE','').lower() in ('1','true','yes','on') or self.headers.get('X-Forwarded-Proto','').lower()=='https'
   return self.send_json(200,{'ok':True},{'Set-Cookie':'neuma_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0'+('; Secure' if secure else '')})
  return self.send_json(404,{'error':'Ruta no encontrada'})
 def do_PUT(self):
  path=urllib.parse.urlparse(self.path).path
  if path.startswith('/api/events/') and path.endswith('/setlist/order'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite reordenar el setlist'})
   try:eid=int(path.split('/')[-3]);data=self.body_json()
   except Exception:return self.send_json(400,{'error':'Solicitud inválida'})
   ids=data.get('ids',[])
   if not isinstance(ids,list):return self.send_json(400,{'error':'Lista inválida'})
   with conn() as c:
    for pos,item_id in enumerate(ids,1):c.execute('UPDATE event_setlist_items SET position=? WHERE id=? AND event_id=? AND church_id=?',(pos,item_id,eid,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path=='/api/projection/order':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite reordenar la proyección'})
   try:data=self.body_json()
   except Exception as e:return self.send_json(400,{'error':str(e)})
   ids=data.get('ids',[])
   if not isinstance(ids,list) or len(ids)>500:return self.send_json(400,{'error':'Lista inválida'})
   with conn() as c:
    for pos,item_id in enumerate(ids,1):c.execute('UPDATE projection_items SET position=? WHERE id=? AND church_id=?',(pos,item_id,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path!='/api/songs': return self.send_json(404,{'error':'Ruta no encontrada'})
  a=self.auth()
  if not a: return self.send_json(401,{'error':'Inicia sesión'})
  _,u=a
  if u['role'] not in ('admin','editor'): return self.send_json(403,{'error':'Tu rol no permite editar canciones'})
  try: data=self.body_json()
  except Exception as e: return self.send_json(400,{'error':str(e)})
  songs=data.get('songs') if isinstance(data,dict) else None
  if not isinstance(songs,list) or len(songs)>2000: return self.send_json(400,{'error':'Formato de repertorio inválido'})
  now=int(time.time()); accepted=[]
  for s in songs:
   if not isinstance(s,dict): continue
   title=str(s.get('title','')).strip()[:180]
   if not title: continue
   sid=str(s.get('id') or secrets.token_hex(8))[:80]
   raw_url=str(s.get('source_url','')).strip()[:1000]
   parsed_url=urllib.parse.urlparse(raw_url)
   source_url=raw_url if parsed_url.scheme in ('http','https') and parsed_url.netloc else ''
   meter=str(s.get('time_signature','')).strip()[:12]
   if not re.fullmatch(r'\d{1,2}/\d{1,2}',meter):meter=''
   accepted.append((u['church_id'],sid,title,str(s.get('artist','Artista desconocido')).strip()[:180],str(s.get('key','C'))[:12],max(1,min(400,int(s.get('bpm') or 72))),str(s.get('structure','Verso · Coro'))[:500],str(s.get('lyrics',''))[:30000],source_url,meter,int(bool(s.get('fav'))),now))
  try:
   with conn() as c:
    c.executemany('INSERT INTO songs(church_id,id,title,artist,key,bpm,structure,lyrics,source_url,time_signature,fav,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(church_id,id) DO UPDATE SET title=excluded.title,artist=excluded.artist,key=excluded.key,bpm=excluded.bpm,time_signature=excluded.time_signature,structure=excluded.structure,lyrics=excluded.lyrics,source_url=excluded.source_url,fav=excluded.fav,updated_at=excluded.updated_at',accepted)
  except Exception as e: return self.send_json(400,{'error':'No se pudo guardar el repertorio: '+str(e)})
  return self.send_json(200,{'ok':True,'saved':len(accepted)})
 def do_PATCH(self):
  path=urllib.parse.urlparse(self.path).path
  try:data=self.body_json()
  except Exception as e:return self.send_json(400,{'error':str(e)})
  if path=='/api/notifications/read':
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   with conn() as c:c.execute('UPDATE notifications SET read_at=? WHERE church_id=? AND user_id=? AND read_at IS NULL',(int(time.time()),u['church_id'],u['id']))
   return self.send_json(200,{'ok':True})
  if path.startswith('/api/songs/') and path.endswith('/setlist-key'):
   a=self.auth()
   if not a:return self.send_json(401,{'error':'Inicia sesión'})
   _,u=a
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Solo una persona editora puede cambiar el tono compartido del setlist'})
   parts=path.strip('/').split('/')
   if len(parts)!=4:return self.send_json(400,{'error':'Canción inválida'})
   song_id=urllib.parse.unquote(parts[2])[:80];key=str(data.get('key','')).strip()
   if not re.fullmatch(r'[A-G](?:#|b)?m?',key):return self.send_json(400,{'error':'Tonalidad inválida'})
   with conn() as c:
    if not c.execute('SELECT 1 FROM songs WHERE church_id=? AND id=?',(u['church_id'],song_id)).fetchone():return self.send_json(404,{'error':'Canción no encontrada'})
    count=c.execute('SELECT COUNT(*) n FROM event_setlist_items WHERE church_id=? AND song_id=?',(u['church_id'],song_id)).fetchone()['n']
    c.execute('UPDATE event_setlist_items SET key_override=? WHERE church_id=? AND song_id=?',(key,u['church_id'],song_id))
   return self.send_json(200,{'ok':True,'key':key,'setlists_updated':count})
  if not path.startswith('/api/tasks/'):return self.send_json(404,{'error':'Ruta no encontrada'})
  a=self.auth()
  if not a:return self.send_json(401,{'error':'Inicia sesión'})
  _,u=a
  try:tid=int(path.rsplit('/',1)[1])
  except:return self.send_json(400,{'error':'Tarea inválida'})
  with conn() as c:
   row=c.execute('SELECT id FROM tasks WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone()
   if not row:return self.send_json(404,{'error':'Tarea no encontrada'})
   c.execute('UPDATE tasks SET completed=? WHERE id=? AND church_id=?',(int(bool(data.get('completed'))),tid,u['church_id']))
  return self.send_json(200,{'ok':True})
 def do_DELETE(self):
  path=urllib.parse.urlparse(self.path).path
  a=self.auth()
  if not a:return self.send_json(401,{'error':'Inicia sesión'})
  _,u=a
  team_message_match=re.fullmatch(r'/api/teams/(\d+)/messages/(\d+)',path)
  if team_message_match:
   tid,mid=map(int,team_message_match.groups())
   media_path=''
   with conn() as c:
    member=u['role'] in ('admin','editor') or c.execute('SELECT 1 FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,u['id'],u['church_id'])).fetchone()
    if not member:return self.send_json(403,{'error':'Solo integrantes del grupo pueden borrar mensajes'})
    row=c.execute('SELECT user_id,media_path FROM group_messages WHERE id=? AND team_id=? AND church_id=?',(mid,tid,u['church_id'])).fetchone()
    if not row:return self.send_json(404,{'error':'Mensaje no encontrado'})
    if u['role'] not in ('admin','editor') and int(row['user_id'])!=int(u['id']):return self.send_json(403,{'error':'Solo puedes borrar tus propios mensajes'})
    media_path=row['media_path'] if 'media_path' in row.keys() else ''
    c.execute('DELETE FROM group_messages WHERE id=? AND team_id=? AND church_id=?',(mid,tid,u['church_id']))
   if media_path:
    try:
     media_file=Path(media_path).resolve()
     if MEDIA_ROOT.resolve() in media_file.parents:media_file.unlink(missing_ok=True)
    except Exception:pass
   return self.send_json(200,{'ok':True,'deleted':mid})
  if path.startswith('/api/songs/'):
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite eliminar canciones'})
   song_id=urllib.parse.unquote(path.rsplit('/',1)[1])[:80]
   if not song_id:return self.send_json(400,{'error':'Canción inválida'})
   with conn() as c:
    found=c.execute('SELECT 1 FROM songs WHERE church_id=? AND id=?',(u['church_id'],song_id)).fetchone()
    if not found:return self.send_json(404,{'error':'Canción no encontrada'})
    c.execute('DELETE FROM event_setlist_items WHERE church_id=? AND song_id=?',(u['church_id'],song_id))
    c.execute("DELETE FROM projection_items WHERE church_id=? AND item_type='song' AND source_id=?",(u['church_id'],song_id))
    c.execute('DELETE FROM songs WHERE church_id=? AND id=?',(u['church_id'],song_id))
   return self.send_json(200,{'ok':True,'deleted':song_id})
  if path.startswith('/api/tasks/'):
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite eliminar tareas'})
   try:tid=int(path.rsplit('/',1)[1])
   except:return self.send_json(400,{'error':'Tarea inválida'})
   with conn() as c:
    if not c.execute('SELECT 1 FROM tasks WHERE id=? AND church_id=?',(tid,u['church_id'])).fetchone():return self.send_json(404,{'error':'Tarea no encontrada'})
    c.execute('DELETE FROM tasks WHERE id=? AND church_id=?',(tid,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path=='/api/push/subscribe':
   try:data=self.body_json();endpoint=str(data.get('endpoint',''))
   except Exception as e:return self.send_json(400,{'error':str(e)})
   with conn() as c:c.execute('DELETE FROM push_subscriptions WHERE endpoint=? AND user_id=? AND church_id=?',(endpoint,u['id'],u['church_id']))
   return self.send_json(200,{'ok':True})
  if path.startswith('/api/events/') and '/setlist/' in path:
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite editar el setlist'})
   parts=path.strip('/').split('/')
   try:eid=int(parts[2]);iid=int(parts[4])
   except:return self.send_json(400,{'error':'Elemento inválido'})
   with conn() as c:c.execute('DELETE FROM event_setlist_items WHERE id=? AND event_id=? AND church_id=?',(iid,eid,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path.startswith('/api/projection/'):
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite quitar elementos'})
   try:iid=int(path.rsplit('/',1)[1])
   except:return self.send_json(400,{'error':'Elemento inválido'})
   with conn() as c:c.execute('DELETE FROM projection_items WHERE id=? AND church_id=?',(iid,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path.startswith('/api/invites/'):
   if u['role']!='admin':return self.send_json(403,{'error':'Sin permiso'})
   try:iid=int(path.rsplit('/',1)[1])
   except:return self.send_json(400,{'error':'ID inválido'})
   with conn() as c:c.execute('UPDATE invites SET revoked=1 WHERE id=? AND church_id=?',(iid,u['church_id']))
   return self.send_json(200,{'ok':True})
  if path.startswith('/api/teams/'):
   if u['role'] not in ('admin','editor'):return self.send_json(403,{'error':'Tu rol no permite modificar equipos'})
   parts=path.strip('/').split('/')
   try:tid=int(parts[2])
   except:return self.send_json(400,{'error':'Equipo inválido'})
   with conn() as c:
    if len(parts)==5 and parts[3]=='members':
     try:mid=int(parts[4])
     except:return self.send_json(400,{'error':'Miembro inválido'})
     c.execute('DELETE FROM team_members WHERE team_id=? AND user_id=? AND church_id=?',(tid,mid,u['church_id']))
    elif len(parts)==3:
     c.execute('DELETE FROM team_members WHERE team_id=? AND church_id=?',(tid,u['church_id']))
     c.execute('DELETE FROM teams WHERE id=? AND church_id=?',(tid,u['church_id']))
    else:return self.send_json(404,{'error':'Ruta no encontrada'})
   return self.send_json(200,{'ok':True})
  return self.send_json(404,{'error':'Ruta no encontrada'})
 def do_HEAD(self):
  path=urllib.parse.urlparse(self.path).path
  if path=='/':self.path='/neuma-music.html';path='/neuma-music.html'
  if path not in ('/neuma-music.html','/sw.js','/manifest.webmanifest','/icon.svg','/icon-192.png','/icon-512.png','/neuma-brand.jpg','/projection-soft-slate.jpg','/projection-soft-sand.jpg','/projection-soft-forest.jpg'):return self.send_error(404,'Not found')
  return super().do_HEAD()

def main():
 init_db(); host='0.0.0.0'; port=int(os.environ.get('PORT','8000'))
 driver='PostgreSQL' if DATABASE_URL else 'SQLite'
 print(f'NEUMA on http://{host}:{port} · database: {driver}')
 if DEMO_MODE:print(f'Demo login: {DEMO_EMAIL} / {DEMO_PASSWORD}')
 else:print('NEUMA production mode: demo credentials hidden; persistent database and sessions enabled.')
 ThreadingHTTPServer((host,port),Handler).serve_forever()
if __name__=='__main__': main()
