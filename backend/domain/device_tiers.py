"""Faixas de equipamento, na ordem em que entram no portfólio."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DeviceTier:
    label: str
    purchase_price: str
    adjusted_price: str
    perceived_price: str


TIER_COUNT = "Faixas_Atendidas"
DEVICE_TIERS = (
    DeviceTier("Entrada", "Preco_Equipamento_Novo", "Preco_Novo_Corrigido", "Preco_Percebido_Entrada"),
    DeviceTier("Intermediário", "Preco_Novo_Intermediario", "Preco_Corrigido_Intermediario", "Preco_Percebido_Intermediario"),
    DeviceTier("Avançado", "Preco_Novo_Avancado", "Preco_Corrigido_Avancado", "Preco_Percebido_Avancado"),
    DeviceTier("Corporativo", "Preco_Novo_Corporativo", "Preco_Corrigido_Corporativo", "Preco_Percebido_Corporativo"),
)
PURCHASE_PRICE_NAMES = frozenset(tier.purchase_price for tier in DEVICE_TIERS)
