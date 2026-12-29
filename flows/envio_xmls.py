import streamlit as st

from services.email_config import configurar_email, validar_config_email
from services.email_lookup import carregar_emails
from services.email_sender import enviar_emails
from utils.email_form import render_email_config


XMLS_POR_EMAIL = 50


def run(uploaded, email_user, senha):
    clientes = carregar_emails("bases/emails_xml.json")

    st.subheader("Envio de XMLs")
    if not clientes:
        st.warning("Nenhum cliente cadastrado para envio de XMLs.")
        return

    cliente = st.selectbox("Cliente", list(clientes))
    emails_to = clientes[cliente]["emails"]
    if isinstance(emails_to, str):
        emails_to = [email.strip() for email in emails_to.split(",") if email.strip()]

    config = render_email_config()
    quantidade = (len(uploaded) + XMLS_POR_EMAIL - 1) // XMLS_POR_EMAIL
    st.write(f"{len(uploaded)} XML(s) em {quantidade} e-mail(s), com até {XMLS_POR_EMAIL} anexos por envio.")

    if st.button("🚀 Enviar e-mails"):
        config = configurar_email(
            config.get("cc_input"), config.get("assunto"), config.get("texto_base")
        )
        erros = validar_config_email(config)
        if not emails_to:
            erros.append("Cliente sem e-mail cadastrado.")
        if erros:
            for erro in erros:
                st.warning(erro)
            return

        from html import escape

        corpo_html = escape(config["corpo"]).replace("\n", "<br>\n")
        lista_envios = [
            {
                "unidade": cliente,
                "to": emails_to,
                "cc": config["cc"],
                "subject": config["assunto"],
                "html": corpo_html,
                "anexos": uploaded[inicio:inicio + XMLS_POR_EMAIL],
                "qtd_pedidos": len(uploaded[inicio:inicio + XMLS_POR_EMAIL]),
            }
            for inicio in range(0, len(uploaded), XMLS_POR_EMAIL)
        ]

        try:
            enviar_emails(lista_envios, email_user, senha)
        except ValueError as erro:
            st.error(str(erro))
