"""Executa o app.py real com o runtime de testes do Streamlit."""
import warnings
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest
from backend.domain.device_tiers import DEVICE_TIERS, PORTFOLIO_PURCHASE_PRICE, TIER_COUNT
from frontend.components.lab_experience import HYPOTHESIS_PRESETS

APP = str(Path(__file__).resolve().parents[2] / "app.py")


@pytest.fixture
def app():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return AppTest.from_file(APP, default_timeout=30).run()


def _button(app, text):
    return next(b for b in app.button if text in b.label)


def test_renders_without_errors(app):
    assert not app.exception
    assert [t.label for t in app.tabs if t.label.startswith(":material/")] == [
        ":material/hub: Diagrama CLD", ":material/monitoring: Simulação", ":material/table_rows: Variáveis",
    ]
    assert len(app.dataframe) == 2


def test_advance_and_restart_flow(app):
    for _ in range(2):
        _button(app, "Avançar").click()
        app.run()
    assert not app.exception
    assert any("Ciclo 2" in m.value for m in app.markdown)

    _button(app, "Reiniciar").click()
    app.run()
    assert any("Ciclo 0" in m.value for m in app.markdown)


def test_changing_a_decision_input_persists_in_session(app):
    next(n for n in app.number_input if n.label == "Marketing").set_value(20000.0).run()
    _button(app, "Avançar").click()
    app.run()
    assert next(n for n in app.number_input if n.label == "Marketing").value == 20000.0
    assert not app.exception


def test_fraction_input_edits_percentage(app):
    app.number_input(key="decision_Taxa_Reinvestimento_number").set_value(20.0).run()
    assert not app.exception
    system = app.session_state["lumina.simulation"].system
    assert system.value_of("Taxa_Reinvestimento") == pytest.approx(.2)


def test_opening_fields_are_opt_in_and_disappear_after_first_cycle(app):
    assert not any(n.label == "Emprestimo" for n in app.number_input)
    app.toggle[0].set_value(True).run()
    assert any(n.label == "Emprestimo" for n in app.number_input)
    _button(app,"Avançar").click().run()
    assert not app.exception
    assert not any(n.label == "Emprestimo" for n in app.number_input)


def test_price_change_updates_model_and_restart_keeps_decision(app):
    next(n for n in app.number_input if n.label == 'Preço médio praticado (R$)').set_value(200).run()
    assert not app.exception
    assert app.session_state['lumina.simulation'].system.value_of('Pt') == 200
    _button(app,'Avançar').click().run()
    _button(app,'Reiniciar').click().run()
    assert next(n for n in app.number_input if n.label == 'Preço médio praticado (R$)').value == 200


def test_equipment_checkboxes_update_independent_portfolio_and_combined_price(app):
    app.checkbox(key="device-tier-1").uncheck().run()
    app.checkbox(key="device-tier-2").check().run()
    assert [app.checkbox(key=f"device-tier-{i}").value for i in range(1, 5)] == [False, True, False, False]

    app.checkbox(key="device-tier-4").check().run()
    assert [app.checkbox(key=f"device-tier-{i}").value for i in range(1, 5)] == [False, True, False, True]
    app.number_input(key="decision_Inflacao_number").set_value(0.0).run()
    app.number_input(key="mean_repair_price_number").set_value(1100.0).run()
    system = app.session_state["lumina.simulation"].system
    assert system.value_of(TIER_COUNT) == 2
    assert system.value_of(PORTFOLIO_PURCHASE_PRICE) == 5500
    comparison = next(m.value for m in app.markdown if '<section class="portfolio-pricing"' in m.value)
    assert "R$ 5.500,00" in comparison and "20,00%" in comparison

    app.checkbox(key="device-tier-2").uncheck().run()
    assert app.checkbox(key="device-tier-4").value
    _button(app, "Avançar").click().run()
    _button(app, "Reiniciar").click().run()
    assert [app.checkbox(key=f"device-tier-{i}").value for i in range(1, 5)] == [False, False, False, True]
    app.checkbox(key="device-tier-4").uncheck().run()
    assert app.session_state["lumina.simulation"].system.value_of("Demanda_Captada") == 0
    assert not app.exception


def test_tier_price_calibration_updates_feedback_and_preserves_completed_month(app):
    app.checkbox(key="device-tier-2").check().run()
    _button(app, "Avançar").click().run()
    before = app.session_state["lumina.simulation"].history[0]
    tier = DEVICE_TIERS[1]
    next(s for s in app.selectbox if s.label == "Parâmetro a configurar").select(tier.purchase_price).run()
    next(n for n in app.number_input if n.label == "Valor (R$)").set_value(3250.0)
    next(t for t in app.text_input if t.label == "Fonte e recorte (opcional)").set_value("Cotações de dezembro, São Paulo")
    _button(app, "Salvar configuração").click().run()
    simulation = app.session_state["lumina.simulation"]
    assert simulation.history[0] == before
    assert simulation.system.value_of(tier.purchase_price) == 3250.0
    inflation = simulation.system.value_of("Inflacao")
    assert simulation.system.value_of(PORTFOLIO_PURCHASE_PRICE) == pytest.approx((1500 + 3250) / 2 * (1 + inflation))
    assert simulation.system.extras["calibration"][tier.purchase_price]["source"] == "Cotações de dezembro, São Paulo"
    assert any("Valor e fonte salvos" in m.value for m in app.success)


def test_ipca_reference_and_cycle_inflation_are_independent(app, monkeypatch):
    observation = {
        "value": 0.0082, "reference": "2025-09-01", "retrieved_at": "2025-10-10",
        "source": "https://api.bcb.gov.br/serie/433",
    }
    monkeypatch.setattr("backend.infrastructure.market_data.fetch_ipca", lambda: observation)
    app.number_input(key="decision_Inflacao_number").set_value(-0.2).run()
    app.multiselect(key="lab.presets").select(HYPOTHESIS_PRESETS[3]).run()
    _button(app, "Avançar").click().run()
    first = app.session_state["lumina.simulation"].history[0]
    assert first.inflation == pytest.approx(-0.002)
    assert first.profit == pytest.approx(first.net_revenue - first.costs)
    assert app.session_state["lab.completed_notes"]["1"]["hypothesis"] == HYPOTHESIS_PRESETS[3]

    _button(app, "Consultar IPCA oficial").click().run()
    assert app.number_input(key="decision_Inflacao_number").value == -0.2
    assert any(m.label == "IPCA oficial · 09/2025" for m in app.metric)
    _button(app, "Usar IPCA").click().run()
    assert app.number_input(key="decision_Inflacao_number").value == pytest.approx(0.82)
    assert any("IPCA de 09/2025 aplicado" in m.value for m in app.success)
    _button(app, "Avançar").click().run()
    simulation = app.session_state["lumina.simulation"]
    assert not app.exception
    assert simulation.system.value_of("Mes_Operacao") == 2
    assert [r.inflation for r in simulation.history] == pytest.approx([-0.002, 0.0082])
    table = next(df.value for df in app.dataframe if "Reparos (Qt)" in df.value)
    assert table.iloc[1]["Receita bruta"] == pytest.approx(first.price * first.served_quantity)
    assert table.iloc[1]["Fluxo de caixa"] == pytest.approx(first.cash_flow)


def test_ipca_failure_keeps_inflation_and_labels_previous_result(app, monkeypatch):
    observation = {
        "value": 0.0082, "reference": "2025-09-01", "retrieved_at": "2025-10-10",
        "source": "https://api.bcb.gov.br/serie/433",
    }
    monkeypatch.setattr("backend.infrastructure.market_data.fetch_ipca", lambda: observation)
    initial_inflation = app.number_input(key="decision_Inflacao_number").value
    _button(app, "Consultar IPCA oficial").click().run()

    def unavailable():
        raise requests.Timeout()

    monkeypatch.setattr("backend.infrastructure.market_data.fetch_ipca", unavailable)
    _button(app, "Consultar IPCA oficial").click().run()
    assert app.number_input(key="decision_Inflacao_number").value == initial_inflation
    assert any("última consulta disponível" in warning.value for warning in app.warning)
    assert any(m.label == "IPCA oficial · 09/2025" for m in app.metric)


def test_locate_variable_connects_focus_to_diagram(app):
    app.selectbox(key='lumina.variable_picker').select('Pt').run()
    assert not app.exception
    assert app.session_state['lumina.focus_request']['name'] == 'Pt'
    # The same UI state is injected in both tabs, so a focus nonce reaches the iframe.
    assert any('"name": "Pt"' in frame.proto.srcdoc for frame in app.get('iframe'))


def test_tax_calculator_applies_value_and_normative_provenance(app):
    app.selectbox(key='source-kind').select('Carga_Tributaria').run()
    next(c for c in app.checkbox if c.label.startswith('Confirmo enquadramento')).set_value(True).run()
    next(b for b in app.button if b.label=='Aplicar valor calculado com fonte').click().run()
    assert not app.exception
    system=app.session_state['lumina.simulation'].system
    assert system.value_of('Carga_Tributaria')==.06
    assert system.extras['calibration']['Carga_Tributaria']['method']=='Cálculo normativo condicionado'


def test_experiment_notebook_records_completed_cycle_and_clears_on_restart(app):
    app.text_area(key='lab.hypothesis').set_value('Observar a fila após mudar o preço').run()
    _button(app,'Avançar').click().run()
    assert not app.exception
    assert app.session_state['lab.completed_notes']['1']['hypothesis']=='Observar a fila após mudar o preço'
    app.text_area(key='lab.hypothesis').set_value('Segunda hipótese').run()
    assert app.session_state['lab.completed_notes']['1']['hypothesis']=='Observar a fila após mudar o preço'
    _button(app,'Reiniciar').click().run()
    assert not app.exception
    assert 'lab.completed_notes' not in app.session_state
