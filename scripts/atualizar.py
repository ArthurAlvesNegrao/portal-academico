"""
Portal Acadêmico — verificador de notas (SUAP) e tarefas (Moodle).
Roda no GitHub Actions a cada 30 min. Nada roda no seu notebook.

Secrets necessários (Settings > Secrets and variables > Actions):
  SUAP_USUARIO      prontuário (ex.: CP303111X)
  SUAP_SENHA        senha do SUAP
  PORTAL_SENHA      senha que você vai digitar no site para ver as notas
  TELEGRAM_TOKEN    token do bot (BotFather)
  TELEGRAM_CHAT_ID  seu chat id
Opcionais:
  MOODLE_USUARIO / MOODLE_SENHA   (se diferente do SUAP, senão usa o do SUAP)
  SUAP_ANO / SUAP_PERIODO         força o período (ex.: 2026 / 2)
"""
import base64, hashlib, json, os, sys, time
from datetime import datetime, timezone, timedelta

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

SUAP = "https://suap.ifsp.edu.br"
MOODLE = "https://moodle.cmp.ifsp.edu.br"
ARQ = os.path.join(os.path.dirname(__file__), "..", "data", "academico.enc.json")
ITER = 200_000
BRT = timezone(timedelta(hours=-3))
S = requests.Session()
S.headers["User-Agent"] = "portal-academico-pessoal/1.0"


def env(k, default=None):
    v = os.environ.get(k, "").strip()
    return v or default


# ---------------- criptografia (compatível com WebCrypto do site) ----------------
def _chave(senha, salt):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(senha.encode())


def cifrar(obj, senha):
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_chave(senha, salt)).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "iter": ITER, "salt": b(salt), "iv": b(iv), "data": b(ct)}


def decifrar(enc, senha):
    d = lambda x: base64.b64decode(x)
    pt = AESGCM(_chave(senha, d(enc["salt"]))).decrypt(d(enc["iv"]), d(enc["data"]), None)
    return json.loads(pt)


# ---------------- SUAP ----------------
def suap_token(user, pwd):
    r = S.post(f"{SUAP}/api/v2/autenticacao/token/", json={"username": user, "password": pwd}, timeout=30)
    r.raise_for_status()
    j = r.json()
    return j.get("access") or j.get("token")


def suap_get(path, tok):
    for prefixo in ("Bearer", "JWT"):
        r = S.get(f"{SUAP}{path}", headers={"Authorization": f"{prefixo} {tok}"}, timeout=30)
        if r.status_code != 401:
            r.raise_for_status()
            return r.json()
    r.raise_for_status()


def _num(x):
    if isinstance(x, dict):
        x = x.get("nota")
    try:
        return None if x in (None, "", "-") else float(str(x).replace(",", "."))
    except ValueError:
        return None


def _norm(x):
    return str(x or "").strip().lower()


def _lista(x):
    if isinstance(x, dict):
        return x.get("results") or x.get("data") or []
    return x or []


def suap_diarios(tok, ano, per):
    """Professores, local, aulas lançadas e materiais de cada disciplina (turmas virtuais)."""
    out = {}
    try:
        turmas = _lista(suap_get(f"/api/v2/minhas-informacoes/turmas-virtuais/{ano}/{per}/", tok))
    except Exception as e:
        print("Turmas virtuais indisponíveis:", e)
        return out
    for t in turmas:
        tid = t.get("id")
        try:
            det = suap_get(f"/api/v2/minhas-informacoes/turma-virtual/{tid}/", tok)
        except Exception as e:
            print("Turma", tid, e)
            continue
        profs = []
        for p in _lista(det.get("professores")):
            profs.append(p.get("nome") if isinstance(p, dict) else str(p))
        locais = []
        for l in _lista(det.get("locais_de_aula")):
            locais.append(l if isinstance(l, str) else (l.get("descricao") or l.get("nome") or str(l)))
        aulas = []
        for a in _lista(det.get("aulas")):
            aulas.append({"data": a.get("data"), "qtd": a.get("quantidade"), "faltas": a.get("faltas"),
                          "conteudo": a.get("conteudo"), "etapa": a.get("etapa")})
        aulas.sort(key=lambda a: str(a.get("data") or ""), reverse=True)
        mats = []
        for m in _lista(det.get("materiais_de_aula")):
            url = m.get("url") or ""
            if url.startswith("/"):
                url = SUAP + url
            mats.append({"descricao": m.get("descricao"), "url": url, "data": m.get("data_vinculacao")})
        info = {"professores": profs, "locais": locais, "aulas": aulas[:60], "materiais": mats,
                "ultima_aula": aulas[0]["data"] if aulas else None}
        out[str(det.get("codigo") or t.get("codigo") or tid)] = info
        out[_norm(det.get("componente_curricular") or t.get("descricao") or t.get("sigla"))] = info
    return out


def suap_boletim():
    user, pwd = env("SUAP_USUARIO"), env("SUAP_SENHA")
    if not (user and pwd):
        return None, "SUAP sem usuário/senha configurados"
    tok = suap_token(user, pwd)
    ano, per = env("SUAP_ANO"), env("SUAP_PERIODO")
    if not (ano and per):
        periodos = suap_get("/api/v2/minhas-informacoes/meus-periodos-letivos/", tok)
        if isinstance(periodos, dict):
            periodos = periodos.get("results", [])
        ult = periodos[-1]
        ano, per = ult.get("ano_letivo"), ult.get("periodo_letivo")
    bol = suap_get(f"/api/v2/minhas-informacoes/boletim/{ano}/{per}/", tok)
    diarios = suap_diarios(tok, ano, per)
    if isinstance(bol, dict):
        bol = bol.get("results", bol.get("boletim", []))
    disc = []
    for d in bol:
        etapas = []
        for k in sorted(d):
            if k.startswith("nota_etapa_"):
                etapas.append({"etapa": k.replace("nota_etapa_", "N"), "valor": _num(d[k])})
        final = d.get("nota_avaliacao_final")
        sit = str(d.get("situacao") or "").lower()
        if sit and "cursando" not in sit and len(bol) > 1 and any("cursando" in str(x.get("situacao","")).lower() for x in bol):
            continue  # só as matérias que você está cursando agora
        cod = d.get("codigo_diario") or d.get("codigo")
        diario = diarios.get(str(cod)) or diarios.get(_norm(d.get("disciplina"))) or {}
        disc.append({
            "codigo": cod,
            "carga_horaria_cumprida": d.get("carga_horaria_cumprida"),
            "diario": diario,
            "nome": d.get("disciplina") or d.get("descricao") or "Disciplina",
            "notas": etapas,
            "nota_final": _num(final),
            "media": _num(d.get("media_final_disciplina") or d.get("media_disciplina")),
            "faltas": d.get("numero_faltas"),
            "frequencia": d.get("percentual_carga_horaria_frequentada"),
            "carga_horaria": d.get("carga_horaria"),
            "situacao": d.get("situacao"),
        })
    return {"ano": ano, "periodo": per, "disciplinas": disc}, None


# ---------------- Moodle ----------------
def moodle():
    user = env("MOODLE_USUARIO", env("SUAP_USUARIO"))
    pwd = env("MOODLE_SENHA", env("SUAP_SENHA"))
    if not (user and pwd):
        return None, "Moodle sem usuário/senha"
    r = S.post(f"{MOODLE}/login/token.php",
               data={"username": user, "password": pwd, "service": "moodle_mobile_app"}, timeout=30).json()
    if "token" not in r:
        return None, f"Moodle recusou o login automático: {r.get('error', r)}"
    tok = r["token"]

    def ws(fn, **params):
        p = {"wstoken": tok, "wsfunction": fn, "moodlewsrestformat": "json", **params}
        return S.post(f"{MOODLE}/webservice/rest/server.php", data=p, timeout=60).json()

    uid = ws("core_webservice_get_site_info")["userid"]
    cursos = ws("core_enrol_get_users_courses", userid=uid)
    lista = [{"id": c["id"], "nome": c.get("fullname"), "url": f"{MOODLE}/course/view.php?id={c['id']}"} for c in cursos]
    tarefas = []
    if lista:
        params = {f"courseids[{i}]": c["id"] for i, c in enumerate(lista)}
        a = ws("mod_assign_get_assignments", **params)
        nomes = {c["id"]: c["nome"] for c in lista}
        for c in a.get("courses", []):
            for t in c.get("assignments", []):
                if t.get("duedate"):
                    tarefas.append({
                        "id": t["id"], "curso": nomes.get(c["id"], ""), "nome": t["name"],
                        "prazo": t["duedate"], "url": f"{MOODLE}/mod/assign/view.php?id={t['cmid']}",
                    })
    tarefas.sort(key=lambda t: t["prazo"])
    return {"cursos": lista, "tarefas": tarefas}, None


# ---------------- Telegram ----------------
def telegram(msg):
    tok, chat = env("TELEGRAM_TOKEN"), env("TELEGRAM_CHAT_ID")
    if not (tok and chat):
        print("Telegram não configurado:\n" + msg)
        return
    S.post(f"https://api.telegram.org/bot{tok}/sendMessage",
           data={"chat_id": chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": "true"}, timeout=30)


def fmt(v):
    return "-" if v is None else f"{v:.1f}".replace(".", ",")


def diferencas(antigo, novo):
    msgs = []
    a_disc = {d["nome"]: d for d in (antigo or {}).get("suap", {}).get("disciplinas", [])}
    for d in (novo.get("suap") or {}).get("disciplinas", []):
        o = a_disc.get(d["nome"])
        if not o:
            continue
        for n_new, n_old in zip(d["notas"], o.get("notas", [])):
            if n_new["valor"] != n_old["valor"]:
                msgs.append(f"📝 <b>{d['nome']}</b> — {n_new['etapa']}: {fmt(n_new['valor'])}")
        if d["media"] != o.get("media"):
            msgs.append(f"📊 <b>{d['nome']}</b> — média: {fmt(d['media'])}")
        if d["faltas"] != o.get("faltas"):
            msgs.append(f"🚫 <b>{d['nome']}</b> — faltas: {d['faltas']}")
    a_ids = {t["id"]: t for t in (antigo or {}).get("moodle", {}).get("tarefas", [])}
    for t in (novo.get("moodle") or {}).get("tarefas", []):
        if t["prazo"] < time.time():
            continue
        prazo = datetime.fromtimestamp(t["prazo"], BRT).strftime("%d/%m %H:%M")
        if t["id"] not in a_ids:
            msgs.append(f"📌 Nova tarefa — <b>{t['curso']}</b>: {t['nome']} (prazo {prazo})")
        elif a_ids[t["id"]]["prazo"] != t["prazo"]:
            msgs.append(f"⏰ Prazo mudou — {t['nome']}: {prazo}")
    return msgs


def main():
    senha = env("PORTAL_SENHA")
    if not senha:
        sys.exit("Configure o secret PORTAL_SENHA")
    antigo = None
    if os.path.exists(ARQ):
        try:
            antigo = decifrar(json.load(open(ARQ, encoding="utf-8")), senha)
        except Exception as e:
            print("Não consegui abrir o arquivo anterior (senha mudou?):", e)

    novo = {"avisos": []}
    for nome, fn in (("suap", suap_boletim), ("moodle", moodle)):
        try:
            dados, erro = fn()
        except Exception as e:
            dados, erro = None, f"{nome}: {e}"
        if erro:
            novo["avisos"].append(erro)
            print("AVISO:", erro)
        # se falhou, mantém os dados anteriores em vez de apagar
        novo[nome] = dados if dados is not None else (antigo or {}).get(nome)

    # status público (sem notas): só pra diagnosticar se o SUAP/Moodle responderam
    STATUS = os.path.join(os.path.dirname(ARQ), "status.json")
    json.dump({
        "verificado_em": datetime.now(BRT).strftime("%d/%m/%Y %H:%M"),
        "suap_ok": bool((novo.get("suap") or {}).get("disciplinas")),
        "moodle_ok": bool(novo.get("moodle")),
        "avisos": novo["avisos"],
    }, open(STATUS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    comparar = lambda o: hashlib.sha256(json.dumps({k: o.get(k) for k in ("suap", "moodle")}, sort_keys=True).encode()).hexdigest()
    if antigo and comparar(antigo) == comparar(novo) and antigo.get("avisos") == novo["avisos"]:
        print("Nada mudou.")
        return

    novo["atualizado_em"] = datetime.now(BRT).strftime("%d/%m/%Y %H:%M")
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    json.dump(cifrar(novo, senha), open(ARQ, "w", encoding="utf-8"))

    if antigo is None:
        n = len((novo.get("suap") or {}).get("disciplinas", []))
        telegram(f"✅ Portal acadêmico ligado! {n} disciplinas encontradas no SUAP."
                 + ("\n⚠️ " + "\n⚠️ ".join(novo["avisos"]) if novo["avisos"] else ""))
    else:
        msgs = diferencas(antigo, novo)
        if msgs:
            telegram("🔔 <b>Atualização no IFSP</b>\n" + "\n".join(msgs))
    print("Atualizado.")


if __name__ == "__main__":
    main()
