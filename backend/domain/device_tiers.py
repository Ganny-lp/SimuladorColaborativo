"""Faixas de equipamento que podem compor o portfólio."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DeviceTier:
    label: str
    selection: str
    purchase_price: str
    adjusted_price: str
    perceived_price: str


TIER_COUNT = "Faixas_Atendidas"
PORTFOLIO_PURCHASE_PRICE = "Preco_Medio_Compra"
DEVICE_TIERS = (
    DeviceTier("Entrada", "Atende_Entrada", "Preco_Equipamento_Novo", "Preco_Novo_Corrigido", "Preco_Percebido_Entrada"),
    DeviceTier("Intermediário", "Atende_Intermediario", "Preco_Novo_Intermediario", "Preco_Corrigido_Intermediario", "Preco_Percebido_Intermediario"),
    DeviceTier("Avançado", "Atende_Avancado", "Preco_Novo_Avancado", "Preco_Corrigido_Avancado", "Preco_Percebido_Avancado"),
    DeviceTier("Corporativo", "Atende_Corporativo", "Preco_Novo_Corporativo", "Preco_Corrigido_Corporativo", "Preco_Percebido_Corporativo"),
)
PURCHASE_PRICE_NAMES = frozenset(tier.purchase_price for tier in DEVICE_TIERS)
TIER_SELECTION_NAMES = frozenset(tier.selection for tier in DEVICE_TIERS)
