"""Narrow Codex app-server v2 stdio adapter. No HTTP or API-key fallback."""
import contextlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import tempfile
import threading
import time
from common import need

INSTRUCTIONS = 'Use only the question and previous turns in this thread. Do not use tools, files, other conversations or outside information. Return one JSON object as requested.'


def start_params(cwd):
    return {"modelProvider":"openai","cwd":str(cwd),"ephemeral":True,"sandbox":"read-only",
            "config":{"project_doc_max_bytes":0},"approvalPolicy":"never","developerInstructions":INSTRUCTIONS}


def turn_params(thread_id, prompt):
    return {"threadId":thread_id,"input":[{"type":"text","text":prompt}],"effort":"medium"}


def check_thread(r):
    th=r["thread"]
    need(r.get("modelProvider")=="openai" and th.get("modelProvider","openai")=="openai", 'Only the built-in OpenAI provider is supported')
    need(r["sandbox"]["type"]=="readOnly" and not r["sandbox"].get("networkAccess") and r["approvalPolicy"]=="never",
         'Codex did not confirm read-only operation')
    need(th.get("id") and th.get("ephemeral",True) and not th.get("turns") and not th.get("parentThreadId") and
         not th.get("forkedFromId") and r.get("model"), 'A new independent thread is required')
    return th["id"],r["model"]


def cmd():
    path = shutil.which("codex.exe") if os.name=="nt" else None
    path = path or shutil.which("codex")
    need(path, 'Codex CLI not found. Offline scoring is still available.')
    return [path,"app-server","--listen","stdio://"]


def safe_env(isolated, work):
    env = dict(os.environ)
    for k in ("OPENAI_API_KEY","CODEX_API_KEY","OPENAI_BASE_URL","OPENAI_API_BASE","OPENAI_API_KEY_PATH"):
        env.pop(k,None)
    if isolated:
        env={k:v for k,v in env.items() if not any(x in k.upper() for x in ("TOKEN","OPENAI","CODEX","PROXY","SECRET","API_KEY"))}
        env["CODEX_HOME"]=str(work/"empty-home")
        Path(env["CODEX_HOME"]).mkdir()
    return env


class Reply:
    """Only terminal messages from the bound thread and turn may become an answer."""
    def __init__(self, thread, turn):
        self.thread=thread
        self.turn=turn
        self.messages={}
        self.usage=None
        self.done=False

    def add(self,item):
        kind=item["type"]
        need(kind in ("userMessage","agentMessage","reasoning"),'Unexpected tool or event type. Batch stopped.')
        if kind!="agentMessage" or item.get("phase") in ("commentary","partial_answer"):
            return
        need(item.get("phase") in (None,"final_answer") and item.get("id") and isinstance(item.get("text"),str), 'Invalid answer fields')
        key=item["id"]
        need(key not in self.messages or self.messages[key]==item["text"],'Conflicting answer events')
        self.messages[key]=item["text"]

    def consume(self,event):
        m=event.get("method")
        p=event.get("params") or {}
        if p.get("threadId")!=self.thread:
            return
        tid=(p.get("turn") or {}).get("id") or p.get("turnId")
        if tid and tid!=self.turn:
            return
        if m in ("model/rerouted","thread/modelRerouted"):
            raise ValueError('Model changed during the run')
        if m=="error" and not p.get("willRetry"):
            raise ValueError('Codex returned a terminal error')
        if tid!=self.turn:
            return
        if m=="thread/tokenUsage/updated":
            usage=(p.get("tokenUsage") or {}).get("last") or {}
            self.usage={k:n for k,n in usage.items() if type(n) is int}
        if m=="item/started":
            need(p["item"]["type"] in ("agentMessage","userMessage","reasoning"),'Unexpected tool request. Batch stopped.')
        if m=="item/completed":
            self.add(p["item"])
        if m=="turn/completed":
            turn=p["turn"]
            need(turn["status"]=="completed" and not turn.get("error"),'Turn did not complete successfully')
            for item in turn.get("items",[]):
                self.add(item)
            need(len(self.messages)==1 and next(iter(self.messages.values())).strip(),'Expected a single final response')
            self.done=True

    def result(self):
        need(self.done,'Missing completion receipt')
        return {"thread_id":self.thread,"turn_id":self.turn,"answer":next(iter(self.messages.values())),
                "status":"completed","usage":self.usage}


class Client:
    def __init__(self, proc, work):
        self.proc=proc
        self.work=work
        self.q=queue.Queue()
        self.seq=0
        self.worker=threading.Thread(target=self._reader,daemon=True)
        self.worker.start()

    def _reader(self):
        try:
            for line in self.proc.stdout:
                self.q.put(json.loads(line))
        except (OSError,ValueError):
            pass
        finally:
            self.q.put(None)

    def recv(self,deadline):
        try:
            msg=self.q.get(timeout=max(0,deadline-time.monotonic()))
        except queue.Empty:
            raise TimeoutError('Codex timed out. No retry was made.') from None
        need(msg is not None,'Lost connection. Check your CLI version and local settings.')
        if "method" in msg and "id" in msg:
            raise ValueError('Unexpected permission or tool request')
        return msg

    def send(self,obj):
        self.proc.stdin.write((json.dumps(obj,ensure_ascii=False)+"\n").encode("utf-8"))
        self.proc.stdin.flush()

    def rpc(self,method,params,early=None,timeout=40):
        self.seq+=1
        deadline=time.monotonic()+timeout
        self.send({"id":self.seq,"method":method,"params":params})
        while True:
            msg=self.recv(deadline)
            if msg.get("id")==self.seq:
                need("result" in msg and not msg.get("error"),'Codex protocol failure '+method+" "+str((msg.get("error") or {}).get("code","")))
                return msg["result"]
            if early is not None and "method" in msg:
                early.append(msg)

    def init(self):
        r=self.rpc("initialize",{"clientInfo":{"name":"codex_probe","version":"1.0.0-rc4"}})
        self.send({"method":"initialized","params":{}})
        need(isinstance(r.get("userAgent"),str),'Invalid Codex initialization response')
        return r.get("platformOs","unknown")

    def auth(self):
        account=self.rpc("account/read",{"refreshToken":False}).get("account") or {}
        need(account.get("type")=="chatgpt",'Sign in to Codex with ChatGPT. No API fallback was attempted.')

    def new_thread(self):
        return check_thread(self.rpc("thread/start",start_params(self.work)))

    def ask(self, thread, prompt):
        early=[]
        deadline=time.monotonic()+240
        t=self.rpc("turn/start",turn_params(thread,prompt),early=early)["turn"]
        need(t.get("id") and t.get("status") in ("inProgress","completed"),'Could not start turn')
        answer=Reply(thread,t["id"])
        for msg in early:
            answer.consume(msg)
            if answer.done:break
        while not answer.done:
            answer.consume(self.recv(deadline))
        return answer.result()


@contextlib.contextmanager
def connect(isolated=False):
    with tempfile.TemporaryDirectory(prefix="codex-probe-") as d:
        path=Path(d)
        env=safe_env(isolated,path)
        work=path/"task"
        work.mkdir()
        proc=subprocess.Popen(cmd(),cwd=work,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL)
        client=Client(proc,work)
        try:
            yield client
        finally:
            with contextlib.suppress(OSError):
                proc.stdin.close()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            client.worker.join(timeout=2)
            if not client.worker.is_alive():
                proc.stdout.close()


def doctor():
    """Offline protocol smoke test. No user credentials and no turn/start."""
    with connect(isolated=True) as c:
        system=c.init()
        print('Codex app server connected', system, flush=True)
        c.new_thread()
        print('Read-only thread opened. No test prompt submitted.')

