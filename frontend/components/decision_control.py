"""Controles numéricos para as decisões do cenário."""
from __future__ import annotations
import streamlit as st
from backend.application.dto import VariableDTO
from backend.domain.services.input_validation import NONNEGATIVE, POSITIVE
from backend.domain.device_tiers import DEVICE_TIERS, PURCHASE_PRICE_NAMES, TIER_COUNT, TIER_SELECTION_NAMES

LABELS = {
    'budget_training':'Treinamento', 'budget_update':'Tecnologia e P&D',
    'budget_infra':'Infraestrutura mensal', 'budget_promo':'Marketing',
    'Nc':'Concorrentes na região', 'Cp':'Custo por peça', 'Cap':'Limite de serviços/mês',
    'Pt':'Preço médio praticado', 'Alfa':'Taxa de falha', 'Beta_1':'Sensibilidade ao preço',
    **{tier.purchase_price: f"Compra média · {tier.label}" for tier in DEVICE_TIERS},
    'C_Mao_Obra':'Mão de obra por serviço', 'Inflacao':'Inflação do período',
}
DECISION_HELP = {
    "Alfa": "Fração da base de equipamentos que apresenta falhas no mês. Quanto maior, maior a demanda potencial.",
    "Beta_1": "Quanto a captação reage à proporção entre o preço médio do reparo e o preço médio de compra do portfólio.",
    "Cap": "Teto mensal de reparos, mesmo quando há equipe, peças e pedidos para atender mais.",
    "Carga_Tributaria": "Percentual da receita bruta descontado como tributos no ciclo.",
    "Cp": "Custo base por peça em reais, antes da correção pela inflação do ciclo.",
    "C_Mao_Obra": "Custo variável de mão de obra em reais por reparo concluído.",
    "Complexidade_Reparo": "Nível médio de dificuldade dos reparos. Uma complexidade maior aumenta o tempo de serviço e reduz a capacidade mensal.",
    "Emprestimo": "Valor do crédito em reais que entra no caixa no primeiro ciclo quando a abertura está ativada.",
    "Prazo": "Número de parcelas mensais do financiamento contratado na abertura.",
    "budget_update": "Gasto mensal em reais com tecnologia e pesquisa. Melhora as condições de diagnóstico.",
    "budget_training": "Gasto mensal em reais com treinamento. Afeta a qualificação e a motivação dos técnicos.",
    "budget_infra": "Gasto mensal em reais com infraestrutura de operação e diagnóstico.",
    "budget_promo": "Gasto mensal em reais com divulgação. Contribui para a reputação da assistência.",
}
FRACTIONS = {'Carga_Tributaria','Margem_Alvo','Taxa_Reinvestimento','Alfa','Inovacao_Fabricantes','Inflacao','Juros_Base'}
COUNTS = {'Numero_Tecnicos','Nc','Prazo','Estoque_Alvo','Estoque_Inicial','Base_Instalada_Inicial'}
OPENING = {'Simular_Abertura','Estoque_Inicial','Base_Instalada_Inicial','Custos_Legalizacao','Maquinas_Equipamentos','Recursos_Tecnologicos','Infra_Reforma','Marketing_Abertura','Mobiliario','Caixa_Reserva','Emprestimo','Prazo','Juros_Base'}
MARKET = PURCHASE_PRICE_NAMES | TIER_SELECTION_NAMES | {TIER_COUNT,'Inflacao','Nc','Alfa','Beta_1','Carga_Tributaria','Inovacao_Fabricantes','Influencia_Avaliacoes_Online'}

def group_for(name: str) -> str:
    if name in OPENING: return 'Abertura e financiamento'
    if name in MARKET: return 'Mercado e ambiente'
    if name.startswith('budget_') or name in {'Taxa_Reinvestimento','Margem_Alvo'}: return 'Investimentos e estratégia'
    return 'Operação e equipe'


def decision_number(
    label: str, value: float, key: str, *, minimum: float | None = None,
    maximum: float | None = None, step: float = 1.0, hint: str = "",
    number_format: str | None = None,
) -> float:
    number_key, model_key = f"{key}_number", f"{key}_model"
    if st.session_state.get(model_key) != float(value) or number_key not in st.session_state:
        st.session_state[number_key] = float(value)
        st.session_state[model_key] = float(value)
    return float(st.number_input(
        label, min_value=minimum, max_value=maximum, step=step,
        format=number_format, key=number_key, help=hint or None,
    ))


class DecisionControl:
    def render(self, variable: VariableDTO) -> float:
        name = variable.name
        label = LABELS.get(name, name.replace("_", " "))
        hint = DECISION_HELP.get(name, variable.description)
        key = f"decision_{name}"
        if name in FRACTIONS:
            return decision_number(
                f"{label} (%)", variable.value * 100, key, minimum=0.0, maximum=100.0,
                step=0.01, number_format="%.2f", hint=hint,
            ) / 100
        if name in COUNTS:
            minimum = 1.0 if name in POSITIVE else 0.0
            return decision_number(label, variable.value, key, minimum=minimum, hint=hint, number_format="%.0f")
        minimum = 0.01 if name in POSITIVE else (0.0 if name in NONNEGATIVE else None)
        step = 1.0 if variable.value > 10 else 0.01
        return decision_number(label, variable.value, key, minimum=minimum, step=step, hint=hint)
