"""Compara o preço médio do reparo com a reposição por faixa de equipamento."""
import streamlit as st

from backend.application.dto import SimulationSnapshot
from backend.domain.device_tiers import DEVICE_TIERS, TIER_COUNT
from frontend.compat import keyed_container
from frontend.components.decision_control import decision_number
from frontend.config import PRICE_VARIABLE
from frontend.formatters import currency, decimal_number, percent


def render_pricing_decision(snapshot: SimulationSnapshot, apply_input) -> bool:
    price = snapshot.variable(PRICE_VARIABLE)
    if price is None:
        return False
    tier_count = snapshot.variable(TIER_COUNT)
    with keyed_container("pricing-decision"):
        price_col, tiers_col = st.columns([1, 2], gap="medium")
        with price_col:
            chosen_price = decision_number(
                "Preço médio praticado (R$)", price.value, "mean_repair_price",
                minimum=0.0, step=0.01, number_format="%.2f",
                hint="Valor médio cobrado por reparo no conjunto de equipamentos atendidos.",
            )
        if tier_count is not None:
            with tiers_col:
                count = _render_tier_checkboxes(int(tier_count.value))
            if count != tier_count.value:
                return apply_input(TIER_COUNT, count)
        if chosen_price != price.value:
            return apply_input(PRICE_VARIABLE, chosen_price)
        if tier_count is not None:
            _render_price_comparison(snapshot, count)
    return False


def _render_tier_checkboxes(current_count: int) -> int:
    count = st.session_state.pop("device-tier-selection", current_count)

    def select_tier(index: int, key: str) -> None:
        st.session_state["device-tier-selection"] = index if st.session_state[key] else index - 1

    with keyed_container("device-tiers"):
        st.markdown("**Aparelhos atendidos**", help="Marcar uma faixa inclui as anteriores. Desmarcar uma faixa também remove as seguintes.")
        for index, (column, tier) in enumerate(zip(st.columns(len(DEVICE_TIERS)), DEVICE_TIERS), start=1):
            key = f"device-tier-{index}"
            checked = index <= count
            if st.session_state.get(key) != checked:
                st.session_state[key] = checked
            column.checkbox(tier.label, key=key, on_change=select_tier, args=(index, key))
    return count


def _render_price_comparison(snapshot: SimulationSnapshot, count: int) -> None:
    rows = []
    for tier in DEVICE_TIERS[:count]:
        replacement = snapshot.variable(tier.adjusted_price)
        ratio = snapshot.variable(tier.perceived_price)
        if replacement is not None and ratio is not None:
            rows.append((tier.label, replacement.value, ratio.value))
    if rows:
        scale = max(1.0, *(ratio for _, _, ratio in rows))
        body = "".join(
            f'<tr><th scope="row">{label}</th><td>{currency(replacement, decimals=2)}</td>'
            f'<td><span class="price-ratio-value">{percent(ratio)}</span>'
            f'<span aria-hidden="true" class="price-ratio-track">'
            f'<span style="width:{min(100.0, max(0.0, ratio / scale * 100)):.3f}%"></span></span></td></tr>'
            for label, replacement, ratio in rows
        )
        st.markdown(
            '<table class="price-comparison"><thead><tr><th scope="col">Faixa</th>'
            '<th scope="col">Compra média</th><th scope="col">Preço percebido</th></tr></thead>'
            f'<tbody>{body}</tbody></table>',
            unsafe_allow_html=True,
        )
        st.caption(
            "Preço percebido = reparo ÷ preço de compra com a inflação do ciclo. "
            "Edite os preços de referência em Premissas e fontes."
        )
    demand = snapshot.variable("Demanda_Captada")
    repairs = snapshot.variable("Qt")
    if demand is not None and repairs is not None:
        st.markdown(
            f"Próximo ciclo · **{decimal_number(demand.value)} novos pedidos** e "
            f"**{decimal_number(repairs.value)} reparos projetados**",
            help="O simulador pondera igualmente as faixas selecionadas. A capacidade, as peças e a fila também afetam quantos reparos são concluídos.",
        )
