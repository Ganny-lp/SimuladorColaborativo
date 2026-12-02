from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests
import streamlit as st

from backend.application.dto import PersistenceOutcome
from backend.application.use_cases.calibrate_input import ALLOWED, OFFICIAL_SERIES_METHOD
from backend.domain.device_tiers import PURCHASE_PRICE_NAMES
from backend.domain.exceptions import DomainError
from frontend.compat import STRETCH
from frontend.components.decision_control import COUNTS, FRACTIONS, LABELS, decision_number
from frontend.components.source_tools import render_source_tools
from frontend.formatters import currency, decimal_number, percent

IPCA_SOURCE = "https://www3.bcb.gov.br/sgspub/consultarValoresSeries.do?method=consultarSeries&series=433"
SOURCE_HINTS = {
    **dict.fromkeys(PURCHASE_PRICE_NAMES, "Cotações datadas de aparelhos novos comparáveis na faixa"),
    "Carga_Tributaria": "Resolução CGSN 140 / Anexo III e RBT12 do cenário",
    "Nc": "Estabelecimentos da Receita Federal por município e CNAE",
    "Alfa": "Histórico local de falhas e exposição em equipamento-mês",
    "Beta_1": "Histórico local de captação por portfólio, preços médios e concorrentes",
    "Influencia_Avaliacoes_Online": "Histórico local de reputação, satisfação e marketing",
    "Inovacao_Fabricantes": "Estoque, demanda e disponibilidade de peças",
    "Inflacao": "BCB / SGS 433",
}
METHODS = ("Observação local declarada", "Estimativa empírica declarada")


def _render_inflation(snapshot, apply_input, query, calibration) -> bool:
    inflation = snapshot.variable("Inflacao")
    if inflation is None:
        return False
    input_col, query_col = st.columns(2, vertical_alignment="bottom")
    with input_col:
        chosen = decision_number(
            "Inflação do próximo ciclo (%)", inflation.value * 100, "decision_Inflacao",
            minimum=-99.0, maximum=100.0, step=0.01, number_format="%.2f",
            hint="Use um valor negativo para simular deflação.",
        )
    with query_col:
        if query and st.button("Consultar IPCA oficial"):
            try:
                with st.spinner("Consultando o Banco Central…"):
                    st.session_state["market_ipca"] = query.execute()
                st.session_state["market_ipca_query_ok"] = True
            except (requests.RequestException, ValueError, KeyError, TypeError):
                st.session_state["market_ipca_query_ok"] = False
    if chosen != inflation.value * 100 and apply_input("Inflacao", chosen / 100):
        return True

    observation = st.session_state.get("market_ipca")
    persisted = snapshot.model_payload.get("calibration", {}).get("Inflacao", {})
    official = persisted.get("method") == OFFICIAL_SERIES_METHOD
    query_ok = st.session_state.get("market_ipca_query_ok")
    if observation is None and official:
        observation = {**persisted, "retrieved_at": persisted.get("registered_at", "")}

    if query_ok is False:
        message = "A consulta ao Banco Central falhou. A inflação do cenário foi mantida."
        if observation:
            message += " O resultado abaixo é da última consulta disponível."
        st.warning(message)
    if observation:
        reference = observation["reference"]
        already_applied = (
            observation["value"] == inflation.value
            and official
            and persisted.get("value") == observation["value"]
            and persisted.get("reference") == reference
            and persisted.get("source") == observation["source"]
        )
        month = date.fromisoformat(reference).strftime("%m/%Y")
        consulted_at = datetime.fromisoformat(observation["retrieved_at"])
        if consulted_at.tzinfo is not None:
            consulted_at = consulted_at.astimezone(ZoneInfo("America/Sao_Paulo"))
        consulted = consulted_at.strftime("%d/%m/%Y")
        result, action = st.columns(2, vertical_alignment="center")
        with result:
            st.metric(f"IPCA oficial · {month}", percent(observation["value"]))
            st.caption(f"IBGE / SGS 433 · Consulta em {consulted}")
        with action:
            if already_applied:
                st.success(f"IPCA de {month} aplicado ao próximo ciclo.")
            elif st.button("Usar IPCA no próximo ciclo"):
                if not calibration:
                    return apply_input("Inflacao", observation["value"])
                try:
                    outcome = calibration.execute(
                        "Inflacao", observation["value"], observation["source"], reference, OFFICIAL_SERIES_METHOD,
                    )
                except (DomainError, ValueError) as exc:
                    st.error(str(exc))
                else:
                    if outcome is PersistenceOutcome.FAILED:
                        st.toast("IPCA aplicado nesta sessão. Falhou o salvamento na nuvem.", icon=":material/warning:")
                    return True
    st.markdown(f"[Fonte do IPCA mensal no Banco Central]({IPCA_SOURCE})")
    return False


def _render_premises(snapshot, apply_input, calibration) -> bool:
    variables = {v.name: v for v in snapshot.variables if v.name in ALLOWED and v.category == "Input"}
    if not variables:
        return False
    evidence = snapshot.model_payload.get("calibration", {})
    names = sorted(variables, key=lambda name: LABELS.get(name, name))
    rows = []
    for name in names:
        variable = variables[name]
        item = evidence.get(name, {})
        if item.get("value") != variable.value:
            item = {}
        if name in PURCHASE_PRICE_NAMES:
            display_value = currency(variable.value, decimals=2)
        elif name in FRACTIONS:
            display_value = percent(variable.value)
        else:
            display_value = decimal_number(variable.value)
        rows.append({
            "Parâmetro": LABELS.get(name, name.replace("_", " ")),
            "Valor": display_value,
            "Origem": item.get("method", "Premissa do cenário"),
            "Referência": item.get("reference", ""),
            "Fonte": item.get("source", SOURCE_HINTS[name]),
        })
    st.dataframe(rows, hide_index=True, **STRETCH)
    st.caption("As referências de compra partem de premissas didáticas. Use cotações representativas do seu mercado para ajustá-las.")

    name = st.selectbox(
        "Parâmetro a configurar", names, format_func=lambda key: LABELS.get(key, key.replace("_", " ")),
    )
    variable = variables[name]
    item = evidence.get(name, {})
    if item.get("value") != variable.value:
        item = {}
    with st.form(f"calibration-{name}"):
        value_col, date_col = st.columns(2)
        with value_col:
            unit = " (%)" if name in FRACTIONS else (" (R$)" if name in PURCHASE_PRICE_NAMES else "")
            step = 1.0 if name in COUNTS else 0.01
            value = st.number_input(
                f"Valor{unit}", value=variable.value * (100 if name in FRACTIONS else 1),
                step=step, help=variable.description,
            )
        with date_col:
            reference = st.date_input("Data de referência", value=date.fromisoformat(item["reference"]) if item.get("reference") else date.today(), max_value=date.today())
        source = st.text_input(
            "Fonte e recorte (opcional)", value=item.get("source", ""),
            placeholder="URL ou relatório, região, período e amostra",
        )
        method = st.selectbox("Método da evidência", METHODS, index=int(item.get("method") == METHODS[1]))
        submitted = st.form_submit_button("Salvar configuração")
    if not submitted:
        notice = st.session_state.pop("market_premise_saved", None)
        if notice:
            st.success(notice)
        return False

    if name in FRACTIONS:
        value = value / 100
    if source.strip() and calibration:
        try:
            outcome = calibration.execute(name, value, source, reference.isoformat(), method)
        except (DomainError, ValueError) as exc:
            st.error(str(exc))
            return False
        if outcome is PersistenceOutcome.FAILED:
            st.toast("Configuração aplicada nesta sessão. Falhou o salvamento na nuvem.", icon=":material/warning:")
        st.session_state["market_premise_saved"] = "Valor e fonte salvos para o próximo ciclo."
        return True
    if apply_input(name, value):
        st.session_state["market_premise_saved"] = "Premissa atualizada para o próximo ciclo."
        return True
    return False


def render_market_context(snapshot, apply_input, query, calibration=None):
    ipca, premises, calculations = st.tabs(["IPCA", "Premissas e fontes", "Calcular com dados"])
    with ipca:
        if _render_inflation(snapshot, apply_input, query, calibration):
            return True
    with premises:
        if _render_premises(snapshot, apply_input, calibration):
            return True
    with calculations:
        return render_source_tools(snapshot, calibration)
