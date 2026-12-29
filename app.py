import streamlit as st
import pandas as pd
import sys
import os
import streamlit.components.v1 as components

components.html(
    """
    <script>
        window.parent.addEventListener("beforeunload", function (event) {
            event.preventDefault();
            event.returnValue = "";
        });
    </script>
    """,
    height=0,
)

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flows import (
    pre_alertas_unidades,
    custodias_clientes,
    coletas_tramontina,
    coletas_arcos_malotes,
    coletas_arcos_equipamentos,
    envio_xmls,
)

st.set_page_config(
    page_title="AutoMailer Evelog",
    page_icon="images/evelog-favicon.svg",
    layout="wide"
)

st.title("Automailer Evelog")

col_form, _ = st.columns([1, 2])

with col_form:
    email_user = st.text_input(
        "E-mail remetente",
        placeholder="atendimento@evelog.com.br",
        key="email_user"
    )

    senha = st.text_input(
        "Senha",
        type="password",
        key="email_smtp"
    )

    uploaded = st.file_uploader(
        "Importar arquivos",
        type=["xlsx", "xls", "csv", "txt", "xml"],
        accept_multiple_files=True
    )

if uploaded and any(file.name.lower().endswith(".xml") for file in uploaded):
    if not all(file.name.lower().endswith(".xml") for file in uploaded):
        st.warning("Importe apenas arquivos XML para o fluxo de envio de XMLs.")
    else:
        envio_xmls.run(uploaded, email_user, senha)

elif uploaded:

    tipo_fluxo = None
    precisa_escolher_fluxo = False

    for file in uploaded:
        nome = file.name.lower()

        if nome.endswith(".txt"):
            tipo_fluxo = "coletas_arcos_equipamentos"

        elif nome.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file, header=None)

            a1 = str(df.iloc[0, 0]).strip()
            a2 = str(df.iloc[1, 0]).strip()

            file.seek(0)

            if a2 == "Ordem":
                tipo_fluxo = "coletas_tramontina"

            elif a2 in ["Codigo", "Código"]:
                precisa_escolher_fluxo = True

            elif a1 == "SIGLA":
                tipo_fluxo = "coletas_arcos_malotes"

    if precisa_escolher_fluxo:

        fluxo_selecionado = st.radio(
            "Selecione:",
            ["Pré-alerta de Unidades", "Custódias Clientes"],
            horizontal=True,
            label_visibility="collapsed",
        )

        if fluxo_selecionado == "Pré-alerta de Unidades":
            pre_alertas_unidades.run(uploaded, email_user, senha)

        elif fluxo_selecionado == "Custódias Clientes":
            custodias_clientes.run(uploaded, email_user, senha)

    elif tipo_fluxo == "coletas_arcos_equipamentos":
        coletas_arcos_equipamentos.run(uploaded, email_user, senha)

    elif tipo_fluxo == "coletas_tramontina":
        coletas_tramontina.run(uploaded, email_user, senha)

    elif tipo_fluxo == "coletas_arcos_malotes":
        coletas_arcos_malotes.run(uploaded, email_user, senha)

    else:
        st.warning("Não foi possível identificar o tipo de fluxo")
