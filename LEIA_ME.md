# Portal Acadêmico — como colocar no ar

Site com **Notas & Simulador**, **Tarefas** (suas + Moodle), **Projetos**, **Agenda** e **Arquivos**.
Um robô no GitHub confere o SUAP e o Moodle **a cada 30 min** e te avisa no **Telegram** quando muda nota, falta ou aparece tarefa nova.
Nada roda no seu notebook.

> 🔒 As notas ficam **criptografadas** no repositório (o site é público). Só abre com a sua `PORTAL_SENHA`.
> Tarefas, projetos e links (`data/*.json`) ficam **abertos** — não coloque nada sensível neles.

---

## 1. Criar o repositório (2 min)
1. Entre em https://github.com/new (logado com sua conta Google).
2. Nome: **portal-academico** · **Public** · *não* marque README. Clique **Create repository**.
3. Dê dois cliques em **PUBLICAR.bat** (nesta pasta) e digite seu usuário do GitHub.
   Se abrir uma janela de login do GitHub, autorize.

## 2. Ligar o site (GitHub Pages)
Repositório → **Settings → Pages** → *Source*: **Deploy from a branch** → Branch **main** / **(root)** → Save.
Em ~1 min o site fica em `https://SEU-USUARIO.github.io/portal-academico/`.

## 3. Criar o bot do Telegram (aviso no celular)
1. No Telegram, fale com **@BotFather** → `/newbot` → escolha um nome. Ele te dá um **token**.
2. Mande qualquer mensagem pro seu bot novo.
3. Abra no navegador: `https://api.telegram.org/botSEU_TOKEN/getUpdates` e copie o número em `"chat":{"id": ...}`.

## 4. Guardar os segredos (no GitHub, nunca no código)
Repositório → **Settings → Secrets and variables → Actions → New repository secret**:

| Nome | Valor |
|---|---|
| `SUAP_USUARIO` | seu prontuário (CP303111X) |
| `SUAP_SENHA` | senha do SUAP |
| `PORTAL_SENHA` | uma senha nova, só pra abrir as notas no site |
| `TELEGRAM_TOKEN` | token do BotFather |
| `TELEGRAM_CHAT_ID` | o número do passo 3 |
| `MOODLE_USUARIO` / `MOODLE_SENHA` | *(opcional)* só se o login do Moodle for diferente do SUAP |

## 5. Primeira rodada
Repositório → **Actions** → *Atualizar notas e tarefas* → **Run workflow**.
Se der certo, chega no Telegram: “✅ Portal acadêmico ligado!”.
Se o SUAP ou o Moodle recusarem o login automático, o aviso aparece no Telegram e no topo do site.

---

## Dia a dia
- **Simulador:** aba *Notas* → mude as notas/pesos; ele mostra quanto falta pra média 6. *Voltar às notas reais* desfaz.
- **Tarefas:** as do Moodle entram sozinhas. As fixas ficam em `data/tarefas.json` (dá pra pedir pro Claude editar).
  As que você cria no site ficam salvas só naquele navegador.
- **Agenda:** aba *Agenda* → coloque seu e-mail do Google uma vez.
- O GitHub pode atrasar a checagem alguns minutos. Se ela parar (repositório parado muito tempo), vá em **Actions** e reative.
