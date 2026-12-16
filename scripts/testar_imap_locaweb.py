"""Teste interativo e independente de acesso IMAP à Locaweb."""

import getpass
import imaplib
import re
import sys
from email import policy
from email.parser import BytesParser


HOST = "email-ssl.com.br"
PORT = 993
MAX_RESULTADOS = 50


def listar_pastas(mailbox):
    """Retorna as pastas selecionáveis anunciadas pelo servidor IMAP."""
    status, linhas = mailbox.list()
    if status != "OK":
        raise RuntimeError("Não foi possível listar as pastas da caixa postal.")

    pastas = []
    for linha in linhas or []:
        if not linha:
            continue

        # O nome da pasta é o último elemento da resposta LIST. Pode vir
        # entre aspas (incluindo espaços) ou sem aspas.
        match = re.search(rb'(?:"((?:\\.|[^"])*)"|(\S+))\s*$', linha)
        if not match:
            continue

        flags = linha[:match.start()].lower()
        if b"\\noselect" in flags:
            continue

        nome = match.group(1) or match.group(2)
        if match.group(1):
            nome = re.sub(rb"\\(.)", rb"\1", nome)

        # Nomes IMAP recebidos em LIST usam modified UTF-7, portanto são
        # ASCII e podem ser devolvidos ao imaplib sem conversão adicional.
        pastas.append(nome.decode("ascii"))

    return list(dict.fromkeys(pastas))


def buscar_por_assunto(mailbox, assunto, pastas):
    """Busca nas pastas selecionáveis e confirma o assunto localmente."""
    resultados = []

    for pasta in pastas:
        status, _ = mailbox.select(pasta, readonly=True)
        if status != "OK":
            continue

        status, dados = mailbox.search("UTF-8", "SUBJECT", f'"{assunto}"')
        if status != "OK":
            continue

        ids = dados[0].split() if dados and dados[0] else []
        for mensagem_id in reversed(ids):
            status, partes = mailbox.fetch(mensagem_id, "(BODY.PEEK[HEADER])")
            if status != "OK":
                continue

            cabecalho = next(
                (parte[1] for parte in partes if isinstance(parte, tuple)), None
            )
            if not cabecalho:
                continue

            mensagem = BytesParser(policy=policy.default).parsebytes(cabecalho)
            assunto_mensagem = str(mensagem.get("Subject", "(sem assunto)"))
            if assunto.casefold() not in assunto_mensagem.casefold():
                continue

            resultados.append(
                {
                    "pasta": pasta,
                    "data": str(mensagem.get("Date", "(sem data)")),
                    "de": str(mensagem.get("From", "(remetente desconhecido)")),
                    "assunto": assunto_mensagem,
                    "message_id": mensagem_id.decode("ascii", errors="replace"),
                }
            )
            if len(resultados) >= MAX_RESULTADOS:
                return resultados

    return resultados


def main():
    print("Teste de conexão IMAP — Locaweb")
    email_usuario = input("E-mail: ").strip()
    senha = getpass.getpass("Senha: ")

    if not email_usuario or not senha:
        print("Informe o e-mail e a senha.")
        return 1

    mailbox = None
    try:
        mailbox = imaplib.IMAP4_SSL(HOST, PORT)
        mailbox.login(email_usuario, senha)
        print(f"Conexão IMAP autenticada com sucesso em {HOST}:{PORT}.")

        pastas = listar_pastas(mailbox)
        if not pastas:
            print("A conexão funcionou, mas nenhuma pasta selecionável foi encontrada.")
            return 1
        print(f"Pastas localizadas: {len(pastas)}.")

        assunto = input("\nDigite um trecho do assunto para pesquisar: ").strip()
        if not assunto:
            print("Nenhum assunto informado; busca cancelada.")
            return 0

        resultados = buscar_por_assunto(mailbox, assunto, pastas)
        if not resultados:
            print("Nenhuma mensagem correspondente encontrada nas pastas da conta.")
            return 0

        print(f"\nMensagens encontradas: {len(resultados)}")
        for numero, resultado in enumerate(resultados, start=1):
            print(f"\n{numero}. {resultado['assunto']}")
            print(f"   Pasta: {resultado['pasta']}")
            print(f"   De: {resultado['de']}")
            print(f"   Data: {resultado['data']}")
            print(f"   ID IMAP: {resultado['message_id']}")

        if len(resultados) == MAX_RESULTADOS:
            print(f"\nExibindo no máximo {MAX_RESULTADOS} resultados.")
        return 0

    except imaplib.IMAP4.error as erro:
        print(f"Falha na autenticação ou operação IMAP: {erro}")
        return 1
    except OSError as erro:
        print(f"Não foi possível conectar ao servidor IMAP: {erro}")
        return 1
    except Exception as erro:
        print(f"Erro durante o teste: {erro}")
        return 1
    finally:
        if mailbox is not None:
            try:
                mailbox.logout()
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main())
