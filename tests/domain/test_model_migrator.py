from backend.domain.entities.causal_system import CausalSystem
from backend.domain.entities.node import Node, NodeCategory
from backend.domain.services.model_migrator import _PREVIOUS_TEAM_EXPRESSIONS


def _legacy_system(expression: str) -> CausalSystem:
    return CausalSystem(nodes={"St": Node("St", NodeCategory.EQUATION, expression=expression)})


def test_user_edited_equation_is_preserved(migrator):
    assert migrator.migrate(_legacy_system("0.5")).nodes["St"].expression == "0.5"


def test_migration_is_idempotent(migrator, default_system):
    first = migrator.migrate(default_system).values()
    assert migrator.migrate(default_system).values() == first


def test_current_schema_updates_shipped_team_formula_but_keeps_custom_edits(migrator, default_system):
    system = default_system.clone()
    experience = "Experiencia_Acumulada"
    qualification = "Nivel_Qualificacao_Tecnica"
    system.node(experience).expression = _PREVIOUS_TEAM_EXPRESSIONS[experience]
    system.node(qualification).expression = "0.02"
    system.set_value("Pt", 3000)
    updated = migrator.migrate(system)
    assert updated.node(experience).expression == default_system.node(experience).expression
    assert updated.node(qualification).expression == "0.02"
    assert updated.value_of("Pt") == 3000


def test_previous_schema_preserves_purchase_reference_and_calibration(default_system, migrator):
    from backend.domain.device_tiers import DEVICE_TIERS, PORTFOLIO_PURCHASE_PRICE, TIER_COUNT, TIER_SELECTION_NAMES
    from backend.domain.services.model_migrator import _PREVIOUS_PRICE_EXPRESSIONS

    entry = DEVICE_TIERS[0]
    old = default_system.clone()
    new_names = {TIER_COUNT, PORTFOLIO_PURCHASE_PRICE, entry.perceived_price, *TIER_SELECTION_NAMES}
    for tier in DEVICE_TIERS[1:]:
        new_names.update((tier.purchase_price, tier.adjusted_price, tier.perceived_price))
    for name in new_names:
        del old.nodes[name]
    old.links = [link for link in old.links if {link.source, link.target}.isdisjoint(new_names)]
    for name, expr in _PREVIOUS_PRICE_EXPRESSIONS.items():
        old.node(name).expression = expr
    old.set_value(entry.purchase_price, 1700)
    old.set_value("Pt", 230)
    old.extras["calibration"] = {entry.purchase_price: {"value": 1700, "source": "Cotação local"}}
    edited = old.clone()
    edited.node("St").expression = "0.5"

    updated = migrator.migrate(old)
    assert updated.value_of(TIER_COUNT) == 1
    assert updated.value_of("Pt") == 230
    assert updated.value_of(entry.purchase_price) == 1700
    assert updated.extras["calibration"][entry.purchase_price]["source"] == "Cotação local"
    assert updated.value_of("St") < 0.5
    assert migrator.migrate(edited).node("St").expression == "0.5"


def test_legacy_cumulative_portfolio_preserves_initial_selection(default_system, migrator):
    from backend.domain.device_tiers import DEVICE_TIERS, PORTFOLIO_PURCHASE_PRICE, TIER_COUNT, TIER_SELECTION_NAMES
    from backend.domain.services.model_migrator import _cumulative_pricing_expressions

    old = default_system.clone()
    new_names = {PORTFOLIO_PURCHASE_PRICE, *TIER_SELECTION_NAMES}
    for name in new_names:
        del old.nodes[name]
    old.links = [link for link in old.links if {link.source, link.target}.isdisjoint(new_names)]
    count = old.node(TIER_COUNT)
    count.category, count.expression, count.value = NodeCategory.INPUT, "", 3
    for name, expression in _cumulative_pricing_expressions().items():
        old.node(name).expression = expression
    old.set_value("Inflacao", 0)
    old.set_value(DEVICE_TIERS[2].purchase_price, 6000)

    updated = migrator.migrate(old)
    assert [updated.value_of(tier.selection) for tier in DEVICE_TIERS] == [1, 1, 1, 0]
    assert updated.value_of(PORTFOLIO_PURCHASE_PRICE) == 3500
    assert updated.node("St").expression == default_system.node("St").expression
    assert updated.node("Preco_Percebido").expression == default_system.node("Preco_Percebido").expression
