import base64, hashlib, json, os, secrets, time
from urllib.parse import urlencode

import requests, urllib3
from flask import Flask, jsonify, redirect, request
from wakeonlan import send_magic_packet

urllib3.disable_warnings()

# ---------- CONFIGURAÇÃO ----------
PVE = ""
TOKEN = "monitor@pve!painel="
NODE = "pve"
MAC = "AA:BB:CC:DD:EE:FF"
BROADCAST = "192.168.0.255"
SPOTIFY_CLIENT_ID = "SEU-CLIENT-ID"
PORTA = 8080
# ----------------------------------

REDIRECT = f""
ARQ = os.path.expanduser("")
SP = "https://api.spotify.com/v1/me/player"
TOKEN_URL = "https://accounts.spotify.com/api/token"
app = Flask(__name__)
_pkce = {}


# ---------- Spotify: login e tokens ----------
def ler_tokens():
    try:
        with open(ARQ) as f:
            return json.load(f)
    except Exception:
        return None


def salvar_tokens(d, antigo=None):
    t = {"access": d["access_token"],
         "refresh": d.get("refresh_token") or (antigo or {}).get("refresh"),
         "expira": time.time() + d["expires_in"] - 30}
    with open(ARQ, "w") as f:
        json.dump(t, f)
    return t


def token_valido():
    t = ler_tokens()
    if not t:
        return None
    if time.time() < t["expira"]:
        return t["access"]
    try:
        r = requests.post(TOKEN_URL, data={
            "grant_type": "refresh_token", "refresh_token": t["refresh"],
            "client_id": SPOTIFY_CLIENT_ID}, timeout=8)
        return salvar_tokens(r.json(), t)["access"] if r.status_code == 200 else None
    except Exception:
        return None


@app.route("/spotify/login")
def sp_login():
    verifier = secrets.token_urlsafe(64)
    estado = secrets.token_urlsafe(8)
    _pkce[estado] = verifier
    desafio = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return redirect("https://accounts.spotify.com/authorize?" + urlencode({
        "client_id": SPOTIFY_CLIENT_ID, "response_type": "code",
        "redirect_uri": REDIRECT, "code_challenge_method": "S256",
        "code_challenge": desafio, "state": estado,
        "scope": "user-read-playback-state user-modify-playback-state"}))


@app.route("/spotify/callback")
def sp_callback():
    verifier = _pkce.pop(request.args.get("state"), None)
    if not verifier or "code" not in request.args:
        return "Login cancelado ou inválido. <a href='/'>Voltar</a>", 400
    r = requests.post(TOKEN_URL, data={
        "grant_type": "authorization_code", "code": request.args["code"],
        "redirect_uri": REDIRECT, "client_id": SPOTIFY_CLIENT_ID,
        "code_verifier": verifier}, timeout=8)
    if r.status_code != 200:
        return f"Erro {r.status_code}: {r.text}", 400
    salvar_tokens(r.json())
    return redirect("/")


# ---------- Spotify: estado e controles ----------
@app.route("/spotify/agora")
def sp_agora():
    tk = token_valido()
    if not tk:
        return jsonify(estado="login")
    try:
        r = requests.get(SP, headers={"Authorization": f"Bearer {tk}"}, timeout=5)
    except Exception:
        return jsonify(estado="erro")
    if r.status_code == 204 or not r.content:
        return jsonify(estado="inativo")
    if r.status_code != 200:
        return jsonify(estado="erro", codigo=r.status_code)
    d = r.json()
    it = d.get("item") or {}
    imgs = (it.get("album") or {}).get("images") or []
    return jsonify(estado="ok", tocando=d.get("is_playing"),
                   titulo=it.get("name", ""),
                   artista=", ".join(a["name"] for a in it.get("artists", [])),
                   capa=imgs[0]["url"] if imgs else "",
                   prog=d.get("progress_ms", 0), dur=it.get("duration_ms", 0))


ACOES = {"play": ("PUT", "/play"), "pause": ("PUT", "/pause"),
         "next": ("POST", "/next"), "prev": ("POST", "/previous")}


@app.route("/spotify/ctl/<acao>", methods=["POST"])
def sp_ctl(acao):
    tk = token_valido()
    if acao not in ACOES or not tk:
        return jsonify(ok=False), 400
    metodo, caminho = ACOES[acao]
    r = requests.request(metodo, SP + caminho,
                         headers={"Authorization": f"Bearer {tk}"}, timeout=5)
    return jsonify(ok=r.status_code in (200, 202, 204), codigo=r.status_code)


# ---------- Proxmox e Wake-on-LAN ----------
@app.route("/ligar", methods=["POST"])
def ligar():
    send_magic_packet(MAC, ip_address=BROADCAST)
    return jsonify(msg="Sinal enviado. Aguarde 1 a 2 minutos.")


@app.route("/status")
def status():
    try:
        r = requests.get(f"{PVE}/nodes/{NODE}/status",
                         headers={"Authorization": f"PVEAPIToken={TOKEN}"},
                         verify=False, timeout=3).json()["data"]
        s = int(r["uptime"])
        return jsonify(online=True, cpu=round(r["cpu"] * 100),
                       ram=round(r["memory"]["used"] / r["memory"]["total"] * 100),
                       uptime=f"{s // 3600}h {(s % 3600) // 60}min")
    except Exception:
        return jsonify(online=False)


# ---------- Página ----------
PAGINA = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel</title>
<style>
:root{--bg:#0f1620;--card:#172230;--txt:#f2ede3;--suave:#8b97a7;--ok:#6fcf97;--off:#ef6f5e;--ac:#f2b441}
*{box-sizing:border-box}
html,body{height:100%;margin:0;overflow:hidden}
body{background:var(--bg);color:var(--txt);font-family:system-ui,Roboto,sans-serif;padding:3vmin}
#app{height:100%;display:grid;gap:3vmin}
#app.p{grid-template-areas:"srv" "mus";grid-template-rows:auto 1fr}
#app.l{grid-template-areas:"mus srv";grid-template-columns:1.3fr 1fr}
section{background:var(--card);border-radius:2.4vmin;padding:3vmin;min-height:0;display:flex;flex-direction:column;gap:2vmin}
#mus{grid-area:mus}#srv{grid-area:srv;justify-content:center}
#capa{flex:1;min-height:0;background:center/contain no-repeat}
#titulo{font-size:clamp(20px,4.6vmin,44px);font-weight:700;line-height:1.15}
#titulo a{color:var(--ac)}
#artista{font-size:clamp(14px,3vmin,28px);color:var(--suave)}
.barra{background:#2a3848;border-radius:6px;height:1.2vmin;min-height:6px}
.barra div{background:var(--ac);height:100%;border-radius:6px;width:0}
.linha{display:flex;gap:2vmin}
button{font:inherit;font-size:clamp(14px,3vmin,26px);padding:2vmin;border:0;border-radius:1.6vmin;background:#2a3848;color:var(--txt);flex:1}
button.forte{background:var(--ac);color:#1b1405;font-weight:700}
#modo{flex:none;font-size:clamp(11px,2vmin,16px);background:none;color:var(--suave);padding:1vmin}
h2{margin:0;font-size:clamp(18px,3.6vmin,34px)}
.on{color:var(--ok)}.off{color:var(--off)}
.met{font-size:clamp(13px,2.6vmin,24px);color:var(--suave)}
#msg{margin:0;font-size:clamp(12px,2.2vmin,20px);color:var(--suave);min-height:1.2em}
</style>
<main id="app">
 <section id="srv">
  <h2>Servidor <span id="st" class="off">...</span></h2>
  <button class="forte" onclick="ligar()">Ligar PC</button>
  <p id="msg"></p>
  <div id="met" style="display:none">
   <div class="met">CPU <span id="cpu"></span></div><div class="barra"><div id="cpub"></div></div>
   <div class="met">RAM <span id="ram"></span></div><div class="barra"><div id="ramb"></div></div>
   <div class="met">Ligado há <span id="up"></span></div>
  </div>
  <button id="modo" onclick="girar()"></button>
 </section>
 <section id="mus">
  <div id="capa"></div>
  <div><div id="titulo">Spotify</div><div id="artista"></div></div>
  <div class="barra"><div id="prog"></div></div>
  <div class="linha">
   <button onclick="ctl('prev')">Anterior</button>
   <button class="forte" id="pp" onclick="pp()">Tocar</button>
   <button onclick="ctl('next')">Próxima</button>
  </div>
 </section>
</main>
<script>
const $=id=>document.getElementById(id);
let modo='auto',tocando=false,ref={p:0,d:0,t:0};
try{modo=localStorage.getItem('modo')||'auto'}catch(e){}

function layout(){
  const l=modo==='auto'?innerWidth>innerHeight:modo==='paisagem';
  $('app').className=l?'l':'p';
  $('modo').textContent='Layout: '+modo+' (toque para trocar)';
}
function girar(){
  modo={auto:'paisagem',paisagem:'retrato',retrato:'auto'}[modo];
  try{localStorage.setItem('modo',modo)}catch(e){}
  layout();
}
addEventListener('resize',layout);layout();

async function ligar(){
  const r=await fetch('/ligar',{method:'POST'});
  $('msg').textContent=(await r.json()).msg;
}
async function servidor(){
  try{
    const d=await (await fetch('/status')).json();
    $('st').textContent=d.online?'online':'offline';
    $('st').className=d.online?'on':'off';
    $('met').style.display=d.online?'block':'none';
    if(d.online){
      $('cpu').textContent=d.cpu+'%';$('cpub').style.width=d.cpu+'%';
      $('ram').textContent=d.ram+'%';$('ramb').style.width=d.ram+'%';
      $('up').textContent=d.uptime;
    }
  }catch(e){}
}

async function musica(){
  try{
    const d=await (await fetch('/spotify/agora')).json();
    if(d.estado==='login'){
      $('titulo').innerHTML='<a href="/spotify/login">Conectar ao Spotify</a>';
      $('artista').textContent='Toque no link para entrar na sua conta.';
      return;
    }
    if(d.estado!=='ok'){
      $('titulo').textContent=d.estado==='inativo'?'Nada tocando':'Spotify indisponível';
      $('artista').textContent=d.estado==='inativo'?'Abra o Spotify em um aparelho e dê play.':'Tentando de novo em instantes.';
      tocando=false;$('pp').textContent='Tocar';return;
    }
    $('titulo').textContent=d.titulo;$('artista').textContent=d.artista;
    $('capa').style.backgroundImage=d.capa?'url('+d.capa+')':'none';
    tocando=d.tocando;$('pp').textContent=tocando?'Pausar':'Tocar';
    ref={p:d.prog,d:d.dur,t:Date.now()};
  }catch(e){}
}
function tick(){
  if(!ref.d)return;
  const p=Math.min(ref.p+(tocando?Date.now()-ref.t:0),ref.d);
  $('prog').style.width=(p/ref.d*100)+'%';
}
async function ctl(a){
  const r=await (await fetch('/spotify/ctl/'+a,{method:'POST'})).json();
  if(!r.ok&&r.codigo===404)$('artista').textContent='Nenhum aparelho ativo. Abra o Spotify e dê play.';
  setTimeout(musica,600);
}
function pp(){ctl(tocando?'pause':'play')}

servidor();musica();
setInterval(servidor,5000);setInterval(musica,4000);setInterval(tick,500);
</script>
</html>"""


@app.route("/")
def index():
    return PAGINA


app.run(host="0.0.0.0", port=PORTA)
