from datetime import UTC, datetime

import pytest
from conftest import CABECERA_ADMIN, NUMERO

from app.modules.negocio import application as negocio
from app.modules.negocio.domain import operaciones, resumen_diario
from app.modules.panel import application as panel

VENTA = {"tipo": "ingreso", "monto": 1.0}


@pytest.fixture
def hora_peru(monkeypatch):
    hora = [int(datetime(2026, 12, 12, 4, 59, tzinfo=UTC).timestamp() * 1000)]
    for modulo in (operaciones, resumen_diario, panel):
        monkeypatch.setattr(modulo, "ahora_ms", lambda: hora[0])
    return hora


def _registrar(ops):
    def aplicar(est):
        negocio.aplicar_rubro(est, "cafeteria")
        est["perfil"].update(nombre="Café de prueba", etapa="listo")
        negocio.aplicar_ops(est, ops, "texto")

    negocio.transaccion(NUMERO, aplicar)
    return negocio.leer(NUMERO)


@pytest.mark.parametrize("ventas", (81, 120, 200, 201))
def test_panel_y_whatsapp_comparten_total_fuera_de_la_ventana(ventas, hora_peru, cliente_webhook, chat, gemini, enviados):
    est = _registrar([VENTA] * ventas)
    assert len(est["movimientos"]) == min(ventas, 200)

    gemini.respuestas.append({"intencion": "consulta", "respuesta": "", "operaciones": [], "llamadas": []})
    chat.texto("Cuánto vendí hoy")
    assert f"Vendiste S/ {ventas:.2f}" in enviados[-1][1]

    vista = cliente_webhook.get("/api/panel", headers=CABECERA_ADMIN).json()
    assert len(vista["movimientos"]) == 80
    assert vista["kpis"] == {
        "ventas": ventas, "credito": 0, "gastos": 0, "margen": 0, "por_cobrar": 0,
        "movimientos": ventas, "parcial": False,
    }
    tiendas = cliente_webhook.get("/api/tiendas", headers=CABECERA_ADMIN).json()
    assert tiendas["tiendas"][0]["kpis"] == vista["kpis"]
    assert tiendas["totales"]["ventas_hoy"] == ventas
    assert tiendas["totales"]["ventas_hoy_parciales"] is False


def test_acumula_fiado_gastos_y_margen_aunque_sus_filas_salgan_del_historial(hora_peru):
    est = _registrar([
        {"tipo": "fiado", "producto": "cafe", "cantidad": 3, "cliente": "Persona de prueba"},
        {"tipo": "gasto", "concepto": "Luz", "monto": 2.03},
        {"tipo": "compra", "items": [], "total": 3.04},
        {"tipo": "abono", "cliente": "Persona de prueba", "monto": 2},
        *[{"tipo": "ingreso", "monto": 1.01}] * 201,
    ])
    assert all(m["tipo"] == "venta" for m in est["movimientos"])
    assert negocio.kpis_hoy(est) == {
        "ventas": 221.01, "credito": 18.0, "gastos": 5.07, "margen": 12.60, "por_cobrar": 16.0,
        "movimientos": 205, "parcial": False,
    }
    texto = negocio.resumen(est)
    assert "Vendiste S/ 221.01 (S/ 203.01 al contado y S/ 18.00 fiado)" in texto
    assert "Gastaste S/ 5.07 · ganancia estimada S/ 12.60" in texto
    assert "Lo más vendido: Café americano (3)" in texto


def test_cambio_de_dia_de_lima_descarta_sumarios_y_conserva_historial(hora_peru, cliente_webhook):
    _registrar([VENTA] * 201)
    vista_ayer = cliente_webhook.get("/api/panel", headers=CABECERA_ADMIN).json()
    assert vista_ayer["kpis"]["ventas"] == 201

    hora_peru[0] += 60_000
    vista_hoy = cliente_webhook.get("/api/panel", headers=CABECERA_ADMIN).json()
    assert vista_hoy["kpis"]["ventas"] == vista_hoy["kpis"]["movimientos"] == 0
    assert vista_hoy["movimientos"] == vista_ayer["movimientos"]

    negocio.transaccion(NUMERO, lambda est: negocio.aplicar_ops(est, [VENTA] * 201, "texto"))
    est = negocio.leer(NUMERO)
    assert negocio.kpis_hoy(est)["ventas"] == 201
    assert est["movimientos_descartados"]["movimientos"] == 1


@pytest.mark.parametrize("nuevo", (negocio.reiniciar, lambda est: negocio.aplicar_rubro(est, "bodega")))
def test_reiniciar_y_cambiar_rubro_borran_el_acumulado(hora_peru, nuevo):
    _registrar([VENTA] * 201)
    negocio.transaccion(NUMERO, nuevo)
    negocio.transaccion(NUMERO, lambda est: negocio.aplicar_ops(est, [VENTA], "texto"))
    assert negocio.kpis_hoy(negocio.leer(NUMERO))["ventas"] == 1


def test_historial_heredado_al_limite_marca_solo_el_dia_afectado(hora_peru, cliente_webhook):
    _registrar([VENTA] * 201)
    negocio.transaccion(NUMERO, lambda est: est.pop("movimientos_descartados"))
    assert negocio.leer(NUMERO)["movimientos_descartados"]["parcial"] is True

    negocio.transaccion(NUMERO, lambda est: negocio.aplicar_ops(est, [VENTA], "texto"))
    vista = cliente_webhook.get("/api/panel", headers=CABECERA_ADMIN).json()
    assert vista["kpis"]["ventas"] == 201
    assert vista["kpis"]["parcial"] is True
    assert "Resumen parcial de hoy" in negocio.resumen(negocio.leer(NUMERO))
    tiendas = cliente_webhook.get("/api/tiendas", headers=CABECERA_ADMIN).json()
    assert tiendas["totales"]["ventas_hoy_parciales"] is True

    hora_peru[0] += 60_000
    vista = cliente_webhook.get("/api/panel", headers=CABECERA_ADMIN).json()
    assert vista["kpis"]["ventas"] == 0
    assert vista["kpis"]["parcial"] is False
    assert "Resumen de hoy" in negocio.resumen(negocio.leer(NUMERO))
