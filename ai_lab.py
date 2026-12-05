"""A local, separate browser workspace for datasets, training and explanations."""
import argparse,json,threading,webbrowser,sys,socket,os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'vendor'))
PORT=8768
STATE={'running':False,'message':'Ready','error':None}
VERSION='floor-combo-flow2-20261205'
LOCK=threading.Lock()

def status():
    from records import summary
    result={'version':VERSION,'job':dict(STATE),'player':summary(ROOT/'player_data'),'reports':{}}
    for source,folder in [('simulation','sim_models'),('player','player_models')]:
        p=ROOT/folder/'report.json'
        if p.exists():result['reports'][source]=json.loads(p.read_text(encoding='utf-8'))
    result['fighters']=[{'name':r['name'],'style':r['style'],'weapon':r['weapon']} for r in __import__('roster').ROSTER]
    from ml_explain import human_evidence
    result['human_evidence']=human_evidence()
    return result

def start_training(source):
    with LOCK:
        if STATE['running']:return False
        STATE.update(running=True,message='Starting '+source+' training',error=None)
    def worker():
        try:
            from ml_models import train_models
            train_models(progress=lambda msg:STATE.update(message=msg),source=source)
        except Exception as exc:STATE.update(error=str(exc),message='Training stopped')
        finally:STATE['running']=False
    threading.Thread(target=worker,daemon=True).start();return True

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,code,value,kind='application/json'):
        body=value.encode('utf-8') if isinstance(value,str) else json.dumps(value).encode('utf-8')
        self.send_response(code);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(body)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/status':return self.reply(200,status())
        if path=='/api/example':
            try:
                from ml_explain import example
                index=int(parse_qs(urlparse(self.path).query).get('index',['0'])[0])
                return self.reply(200,example(index%1000000))
            except (ValueError,OSError) as exc:return self.reply(400,{'error':str(exc)})
        if path in ['/','/index.html']:return self.reply(200,(ROOT/'ai_lab.html').read_text(encoding='utf-8'),'text/html')
        if path=='/ai_lab.js':return self.reply(200,(ROOT/'ai_lab.js').read_text(encoding='utf-8'),'application/javascript')
        downloads={'/download/simulation-curves.csv':'sim_models/learning_curves.csv','/download/player-curves.csv':'player_models/learning_curves.csv','/download/coverage.csv':'sim_data/matchup_coverage.csv','/download/simulation-report.json':'sim_models/report.json','/download/player-report.json':'player_models/report.json'}
        downloads.update({'/download/simulation-data.csv':'sim_data/simulated_dataset.csv','/download/player-data.csv':'player_data/user_dataset.csv'})
        if path in downloads:
            p=ROOT/downloads[path]
            if p.exists():return self.reply(200,p.read_text(encoding='utf-8'),'text/plain')
        self.reply(404,{'error':'Not found'})
    def do_POST(self):
        # Only the local Lab page can start a job; reject cross-site browser requests.
        if self.headers.get('Origin') not in [f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}']:return self.reply(403,{'error':'Open the local AI Lab first.'})
        if self.path=='/api/stop':
            if STATE['running']:return self.reply(409,{'error':'Wait for training to finish before closing the Lab.'})
            self.reply(200,{'stopped':True});threading.Thread(target=self.server.shutdown,daemon=True).start();return
        if self.path!='/api/train':return self.reply(404,{'error':'Not found'})
        try:
            n=int(self.headers.get('Content-Length',0))
            if n>1024:raise ValueError('Request too large')
            source=json.loads(self.rfile.read(n)).get('source')
            if source not in ['simulation','player']:raise ValueError('Unknown source')
            started=start_training(source);self.reply(202 if started else 409,{'started':started})
        except (ValueError,json.JSONDecodeError) as exc:self.reply(400,{'error':str(exc)})

class LabServer(ThreadingHTTPServer):
    # Windows SO_REUSEADDR can leave two versions on the same port. Own it exclusively.
    allow_reuse_address=False
    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--open',action='store_true');args=parser.parse_args()
    try:server=LabServer(('127.0.0.1',PORT),Handler)
    except OSError:
        if args.open:webbrowser.open(f'http://127.0.0.1:{PORT}')
        return
    if args.open:webbrowser.open(f'http://127.0.0.1:{PORT}')
    print(f'AI Lab: http://127.0.0.1:{PORT} | {VERSION} | PID {os.getpid()}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
