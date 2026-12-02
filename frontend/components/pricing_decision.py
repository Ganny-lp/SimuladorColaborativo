"""Compara o preço médio do reparo com o preço médio de compra do portfólio."""
import streamlit as st

from backend.application.dto import SimulationSnapshot
from backend.domain.device_tiers import DEVICE_TIERS, PORTFOLIO_PURCHASE_PRICE, TIER_COUNT
from frontend.compat import keyed_container
from frontend.components.decision_control import decision_number
from frontend.config import PRICE_VARIABLE
from frontend.formatters import currency, decimal_number, percent


def render_pricing_decision(snapshot: SimulationSnapshot, apply_input) -> bool:
    price = snapshot.variable(PRICE_VARIABLE)
    if price is None:
        return False

    with keyed_container("pricing-decision"):
        price_col, tiers_col = st.columns([1, 2], gap="medium")
        with price_col:
            chosen_price = decision_number(
                "Preço médio praticado (R$)", price.value, "mean_repair_price",
                minimum=0.0, step=0.01, number_format="%.2f",
                hint="Valor médio cobrado por reparo no conjunto de equipamentos atendidos.",
            )
        changed = chosen_price != price.value and apply_input(PRICE_VARIABLE, chosen_price)
        if snapshot.variable(PORTFOLIO_PURCHASE_PRICE) is not None:
            with tiers_col:
                changed = _render_tier_checkboxes(snapshot, apply_input) or changed
            if not changed:
                _render_price_comparison(snapshot)
    return changed


def _render_tier_checkboxes(snapshot: SimulationSnapshot, apply_input) -> bool:
    changed = False
    with keyed_container("device-tiers"):
        st.markdown(
            "**Aparelhos atendidos**",
            help="Marque qualquer combinação. Cada faixa selecionada tem o mesmo peso no preço médio de compra.",
        )
        for index, (column, tier) in enumerate(zip(st.columns(len(DEVICE_TIERS)), DEVICE_TIERS), start=1):
            variable = snapshot.variable(tier.selection)
            if variable is None:
                continue
            key = f"device-tier-{index}"
            model_key = f"{key}-model"
            checked = bool(variable.value)
            if key not in st.session_state or st.session_state.get(model_key) != checked:
                st.session_state[key] = checked
                st.session_state[model_key] = checked
            selection = column.checkbox(tier.label, key=key)
            if selection != checked:
                changed = apply_input(tier.selection, float(selection)) or changed
    return changed


def _render_price_comparison(snapshot: SimulationSnapshot) -> None:
    count = snapshot.variable(TIER_COUNT)
    average = snapshot.variable(PORTFOLIO_PURCHASE_PRICE)
    ratio = snapshot.variable("Preco_Percebido")
    if count and count.value and average and ratio:
        purchases = [
            f"{tier.label} {currency(replacement.value, decimals=2)}"
            for tier in DEVICE_TIERS
            if (selection := snapshot.variable(tier.selection))
            and selection.value
            and (replacement := snapshot.variable(tier.adjusted_price))
        ]
        scale = max(1.0, ratio.value)
        marker = 100.0 / scale
        fill = 100.0 * (ratio.value / scale)
        st.markdown(
            '<section class="portfolio-pricing" aria-label="Preço do portfólio selecionado">'
            f'<div><span>Compra média do portfólio</span><strong>{currency(average.value, decimals=2)}</strong></div>'
            f'<div><span>Preço percebido</span><strong>{percent(ratio.value)}</strong></div>'
            '<div class="price-ratio-track" aria-hidden="true">'
            f'<span style="width:{fill:.3f}%"></span>'
            f'<i style="left:{marker:.3f}%"></i></div>'
            '</section>',
            unsafe_allow_html=True,
        )
        st.caption(
            "Preço percebido = reparo ÷ compra média. Referências do ciclo com inflação: "
            + " · ".join(purchases)
        )
    elif count and not count.value:
        st.caption("Selecione as faixas atendidas para calcular a compra média do portfólio.")

    demand = snapshot.variable("Demanda_Captada")
    repairs = snapshot.variable("Qt")
    if demand is not None and repairs is not None:
        st.markdown(
            f"Próximo ciclo · **{decimal_number(demand.value)} novos pedidos** e "
            f"**{decimal_number(repairs.value)} reparos projetados**",
            help="O preço percebido do portfólio afeta a demanda. A capacidade, as peças e a fila também afetam quantos reparos são concluídos.",
        )
