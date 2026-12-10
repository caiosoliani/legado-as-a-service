"""Páginas de login, convite, primeiro acesso e equipe.

Não existem no croqui. Usam as mesmas cores, fontes e o tema claro ou escuro
escolhido na tela principal, para não parecerem outro produto. Todo texto
variável passa por `escape`.
"""

from __future__ import annotations

from html import escape

from legacyaas.domain.acesso import TAMANHO_MINIMO_DA_SENHA, Usuario

_ESTILO = """
:root{--bg:#f0ece4;--panel:#fdfcf9;--sunk:#e6e2d9;--ink:#1f2329;--muted:#555a63;--line:#c6c1b6;
--accent:#24569f;--good:#3a8a41;--danger:#cf3426;--danger-soft:rgba(207,52,38,.12);
--f-ui:"IBM Plex Sans",system-ui,sans-serif;--f-mono:"JetBrains Mono",ui-monospace,Consolas,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#16181c;--panel:#1e2126;--sunk:#30343b;
--ink:#f0eade;--muted:#b9b2a8;--line:#56525c;--accent:#6d9df5;--good:#5fb866;--danger:#ff7a68;--danger-soft:rgba(255,122,104,.16)}}
:root[data-theme="dark"]{--bg:#16181c;--panel:#1e2126;--sunk:#30343b;--ink:#f0eade;--muted:#b9b2a8;--line:#56525c;
--accent:#6d9df5;--good:#5fb866;--danger:#ff7a68;--danger-soft:rgba(255,122,104,.16)}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg);color:var(--ink);
font-family:var(--f-ui);font-size:15px;line-height:1.45;padding:24px}
main{width:min(100%,440px);background:var(--panel);border:2px solid var(--ink);border-radius:14px;padding:28px;
box-shadow:4px 4px 0 var(--ink)}
main.largo{width:min(100%,820px)}
.marca{font-family:var(--f-mono);font-weight:700;font-size:15px;margin-bottom:18px}
h1{font-family:var(--f-mono);font-size:21px;margin:0 0 6px}
p{color:var(--muted);margin:0 0 18px}
label{display:block;font-weight:600;font-size:13px;margin:14px 0 5px}
input,select{width:100%;font:inherit;color:var(--ink);background:var(--bg);border:1.5px solid var(--line);
border-radius:8px;padding:10px 12px}
input:focus,select:focus{outline:2px solid var(--accent);outline-offset:1px}
button{font:inherit;font-weight:600;cursor:pointer;border-radius:8px;padding:10px 16px;border:2px solid var(--ink);
background:var(--accent);color:#fff;margin-top:20px}
button.fraco{background:transparent;color:var(--ink);margin:0;padding:5px 10px;font-size:13px}
.erro{background:var(--danger-soft);color:var(--danger);border-radius:8px;padding:10px 12px;margin-bottom:10px}
.ok{border:1.5px dashed var(--good);border-radius:8px;padding:12px;margin:12px 0;word-break:break-all;
font-family:var(--f-mono);font-size:13px}
.dica{font-size:12.5px;color:var(--muted);margin-top:6px}
table{width:100%;border-collapse:collapse;margin:10px 0 24px;font-size:14px}
th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}
th{font-size:12px;color:var(--muted)}
.inativo{color:var(--muted);text-decoration:line-through}
.grade{display:grid;grid-template-columns:1fr 1fr;gap:0 14px}
@media (max-width:600px){.grade{grid-template-columns:1fr}main{padding:20px}}
form.linha{display:inline}
nav{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}
nav a{color:var(--accent)}
"""

# Aplica o tema salvo pela tela principal antes de desenhar, sem piscar.
_TEMA = (
    "<script>try{var t=localStorage.getItem('sf-theme');"
    "if(t)document.documentElement.setAttribute('data-theme',t)}catch(e){}</script>"
)


def _pagina(titulo: str, corpo: str, largo: bool = False) -> str:
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(titulo)} · Scionforge</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=JetBrains+Mono:wght@700&display=swap">
{_TEMA}<style>{_ESTILO}</style></head>
<body><main class="{'largo' if largo else ''}"><div class="marca">Scionforge</div>{corpo}</main></body></html>"""


def _erro(mensagem: str | None) -> str:
    return f'<div class="erro" role="alert">{escape(mensagem)}</div>' if mensagem else ""


def _campo(nome: str, rotulo: str, tipo: str = "text", valor: str = "", extra: str = "") -> str:
    return (
        f'<label for="{nome}">{rotulo}</label>'
        f'<input id="{nome}" name="{nome}" type="{tipo}" value="{escape(valor)}" required {extra}>'
    )


def _senha_nova() -> str:
    return _campo("senha", "Crie uma senha", "password", extra=f'minlength="{TAMANHO_MINIMO_DA_SENHA}" autocomplete="new-password"') + (
        f'<div class="dica">Pelo menos {TAMANHO_MINIMO_DA_SENHA} caracteres. Uma frase longa vale mais que símbolos.</div>'
    )


def entrar(erro: str | None = None, email: str = "") -> str:
    corpo = (
        "<h1>Entrar</h1><p>Use o e-mail e a senha do seu convite.</p>"
        + _erro(erro)
        + '<form method="post" action="/entrar">'
        + _campo("email", "E-mail", "email", email, 'autocomplete="username" autofocus')
        + _campo("senha", "Senha", "password", extra='autocomplete="current-password"')
        + "<button>Entrar</button></form>"
        + '<p class="dica" style="margin-top:18px">Esqueceu a senha? Peça um convite novo a quem administra a equipe.</p>'
    )
    return _pagina("Entrar", corpo)


def primeiro_acesso(erro: str | None = None, nome: str = "", email: str = "", cargo: str = "") -> str:
    corpo = (
        "<h1>Primeiro acesso</h1><p>Crie a conta de quem vai administrar a equipe. "
        "Esta página só existe enquanto não há nenhuma conta.</p>"
        + _erro(erro)
        + '<form method="post" action="/primeiro-acesso">'
        + _campo("segredo", "Senha de primeiro acesso", "password", extra='autocomplete="off"')
        + '<div class="dica">É a ACESSO_SENHA cadastrada no Render.</div>'
        + _campo("nome", "Seu nome", valor=nome)
        + _campo("cargo", "Cargo", valor=cargo)
        + _campo("email", "E-mail", "email", email, 'autocomplete="username"')
        + _senha_nova()
        + "<button>Criar conta e entrar</button></form>"
    )
    return _pagina("Primeiro acesso", corpo)


def convite(nome: str, email: str, cargo: str, erro: str | None = None) -> str:
    corpo = (
        f"<h1>Olá, {escape(nome)}</h1><p>Você foi convidado como <b>{escape(cargo)}</b>. "
        f"Crie uma senha para entrar com <b>{escape(email)}</b>.</p>"
        + _erro(erro)
        + '<form method="post">'
        + _senha_nova()
        + "<button>Criar senha e entrar</button></form>"
    )
    return _pagina("Convite", corpo)


def convite_invalido() -> str:
    return _pagina(
        "Convite inválido",
        "<h1>Convite inválido</h1><p>Este link já foi usado ou passou das 72 horas. "
        'Peça um convite novo a quem administra a equipe.</p><p><a href="/entrar">Ir para o login</a></p>',
    )


def proibido() -> str:
    return _pagina("Sem permissão", '<h1>Sem permissão</h1><p>Só a administração da equipe abre esta página.</p><p><a href="/">Voltar</a></p>')


def equipe(admin: Usuario, pessoas: list[Usuario], link: str | None = None, erro: str | None = None) -> str:
    linhas = "".join(
        f'<tr class="{"" if p.ativo else "inativo"}"><td>{escape(p.nome)}</td><td>{escape(p.email)}</td>'
        f"<td>{escape(p.cargo)}</td><td>{escape(p.papel.value)}</td><td>"
        + (
            f'<form class="linha" method="post" action="/equipe/{p.id}/desativar"><button class="fraco">Desativar</button></form>'
            if p.ativo and p.id != admin.id
            else ("você" if p.id == admin.id else "inativo")
        )
        + "</td></tr>"
        for p in pessoas
    )
    aviso = (
        f'<div class="ok">Convite criado. Envie este link à pessoa; ele vale uma vez, por 72 horas, '
        f"e não aparece de novo:<br>{escape(link)}</div>"
        if link
        else ""
    )
    corpo = (
        '<nav><h1>Equipe</h1><a href="/">Voltar à jornada</a></nav>'
        + aviso
        + _erro(erro)
        + "<table><thead><tr><th>Nome</th><th>E-mail</th><th>Cargo</th><th>Papel</th><th></th></tr></thead>"
        + f"<tbody>{linhas}</tbody></table>"
        + "<h1>Convidar</h1><p>O app não envia e-mail: você recebe o link e manda por onde preferir.</p>"
        + '<form method="post" action="/equipe/convites"><div class="grade">'
        + f'<div>{_campo("nome", "Nome")}</div>'
        + f'<div>{_campo("cargo", "Cargo")}</div>'
        + f'<div>{_campo("email", "E-mail", "email")}</div>'
        + '<div><label for="papel">Papel</label><select id="papel" name="papel">'
        + '<option value="analista">Analista: percorre a jornada</option>'
        + '<option value="admin">Admin: também convida e desativa</option></select></div>'
        + "</div><button>Gerar convite</button></form>"
    )
    return _pagina("Equipe", corpo, largo=True)
