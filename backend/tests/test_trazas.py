import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from conftest import NUMERO
from pydantic import ValidationError

from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio
from app.modules.trazas import application as trazas
from app.modules.trazas.domain import indice
from app.modules.trazas.infrastructure import repo_firestore, repo_local

TIENDA = "a1b2c3d4e5f6"
OTRA = "f6e5d4c3b2a1"


def inicio(id_="ej-1", tienda=TIENDA):
    return trazas.PayloadInicio(id=id_, tienda=tienda, resumen="Mensaje recibido", ts=1_700_000_000_000, agente=None, modelo=None, ms=0, tokens=None, estado="en_curso", paso=0, herramientas=None)


def paso(id_="ej-1", tienda=TIENDA, **cambios):
    base = dict(
        id=id_, tienda=tienda, resumen="Percepción lista", ts=1_700_000_000_100, agente="percepcion", modelo="m", ms=10,
        tokens={"entrada": 1, "salida": 1}, estado="ok", paso=1, herramientas=None,
    )
    return trazas.PayloadPaso(**{**base, **cambios})


def fin(id_="ej-1", tienda=TIENDA):
    return trazas.PayloadFin(id=id_, tienda=tienda, resumen="Listo", ts=1_700_000_000_200, agente=None, modelo=None, ms=30, tokens={"entrada": 1, "salida": 1}, estado="ok", paso=0, herramientas=None)


def ejecucion(id_, tienda=TIENDA):
    return [trazas.iniciar(inicio(id_, tienda)), trazas.paso(paso(id_, tienda)), trazas.finalizar(fin(id_, tienda))]


def test_seq_es_monotonico_y_los_eventos_se_leen_en_orden_con_su_tipo():
    assert ejecucion("ej-1") == [1, 2, 3]
    eventos = trazas.leer_eventos(TIENDA, 0, 100)
    assert [e.id for e in eventos] == [1, 2, 3]
    assert [e.event for e in eventos] == ["ejecucion.inicio", "ejecucion.paso", "ejecucion.fin"]
    assert isinstance(eventos[1], trazas.EjecucionPaso) and eventos[1].data.agente == "percepcion"


def test_leer_eventos_respeta_desde_id_y_limite():
    ejecucion("ej-1")
    ejecucion("ej-2")
    assert [e.id for e in trazas.leer_eventos(TIENDA, 2, 100)] == [3, 4, 5, 6]
    assert [e.id for e in trazas.leer_eventos(TIENDA, 2, 2)] == [3, 4]
    assert trazas.leer_eventos(TIENDA, 6, 10) == [] and trazas.leer_eventos(TIENDA, 0, 0) == [] and trazas.leer_eventos(TIENDA, 0, -1) == []


def test_cada_tienda_tiene_su_propia_secuencia():
    ejecucion("ej-1")
    assert ejecucion("ej-9", OTRA) == [1, 2, 3]
    assert {e.data.tienda for e in trazas.leer_eventos(OTRA, 0, 100)} == {OTRA}
    assert trazas.leer_eventos("0123456789ab", 0, 100) == []


def test_la_secuencia_continua_tras_reiniciar_el_proceso(monkeypatch):
    ejecucion("ej-1")
    monkeypatch.setattr(trazas, "_local", repo_local.RepoTrazasLocal())
    assert trazas.iniciar(inicio("ej-2")) == 4


def test_un_inicio_repetido_con_el_mismo_id_no_cuenta_como_otra_ejecucion():
    trazas.iniciar(inicio("ej-1"))
    trazas.iniciar(inicio("ej-1"))
    todo = json.loads(repo_local.RUTA.read_text(encoding="utf-8"))
    assert [e["id"] for e in todo[TIENDA]["indice"]["ejecuciones"]] == ["ej-1"] and todo[TIENDA]["indice"]["seq"] == 2


def test_conserva_solo_las_ultimas_50_ejecuciones_por_tienda():
    for i in range(55):
        ejecucion(f"ej-{i}")
    ejecucion("ej-otra", OTRA)
    eventos = trazas.leer_eventos(TIENDA, 0, 1000)
    ids = {e.data.id for e in eventos}
    assert len(eventos) == 150 and ids == {f"ej-{i}" for i in range(5, 55)}
    assert eventos[0].id == 16 and eventos[-1].id == 165
    assert len(trazas.leer_eventos(OTRA, 0, 100)) == 3
    assert trazas.iniciar(inicio("ej-55")) == 166


def test_los_pasos_de_una_ejecucion_se_conservan_juntos_al_recortar():
    for i in range(50):
        trazas.iniciar(inicio(f"ej-{i}"))
    trazas.paso(paso("ej-49"))
    trazas.iniciar(inicio("ej-50"))
    ids = [e.data.id for e in trazas.leer_eventos(TIENDA, 0, 1000)]
    assert "ej-0" not in ids and ids.count("ej-49") == 2 and len(ids) == 51


def test_un_payload_invalido_no_llega_a_escribirse():
    with pytest.raises(ValidationError):
        paso(agente="validador", modelo="m")
    assert not repo_local.RUTA.exists()


def test_escrituras_concurrentes_asignan_seq_sin_repetir():
    with ThreadPoolExecutor(8) as pool:
        seqs = list(pool.map(lambda i: trazas.iniciar(inicio(f"ej-{i % 40}")), range(120)))
    assert sorted(seqs) == list(range(1, 121))


def test_el_estado_vive_fuera_del_negocio_y_sobrevive_a_reiniciar():
    tienda = acceso.id_publico(NUMERO)
    negocio.transaccion(NUMERO, lambda e: negocio.aplicar_rubro(e, "cafeteria"))
    ejecucion("ej-1", tienda)
    antes = trazas.leer_eventos(tienda, 0, 100)
    negocio.transaccion(NUMERO, negocio.reiniciar)
    assert trazas.leer_eventos(tienda, 0, 100) == antes and trazas.iniciar(inicio("ej-2", tienda)) == 4
    documento = json.dumps(negocio.leer(NUMERO))
    assert "ejecucion" not in documento and "trazas" not in documento


def test_los_eventos_guardados_no_contienen_telefonos():
    ejecucion("ej-1", acceso.id_publico(NUMERO))
    assert NUMERO not in repo_local.RUTA.read_text(encoding="utf-8")


class SnapFalso:
    def __init__(self, datos):
        self.exists, self._datos = datos is not None, datos

    def to_dict(self):
        return copy.deepcopy(self._datos)


class ColeccionFalsa:
    def __init__(self, nombre):
        self.nombre = nombre

    def document(self, id_):
        return (self.nombre, id_)


class RefFalsa:
    def __init__(self, almacen):
        self.almacen = almacen

    def get(self, transaction=None):
        assert transaction is None or not transaction.escrituras, "lectura después de escribir dentro de la transacción"
        return SnapFalso(self.almacen.get("indice"))

    def collection(self, nombre):
        return ColeccionFalsa(nombre)


class TxFalsa:
    def __init__(self, almacen):
        self.almacen = almacen
        self.escrituras = 0

    def set(self, destino, datos):
        self.escrituras += 1
        self.almacen["indice" if isinstance(destino, RefFalsa) else destino] = copy.deepcopy(datos)

    def delete(self, destino):
        self.escrituras += 1
        self.almacen.pop(destino, None)


def test_la_transaccion_de_firestore_incrementa_seq_escribe_el_evento_y_recorta():
    almacen = {}
    ref = RefFalsa(almacen)
    for i in range(51):
        assert repo_firestore.escribir_evento(TxFalsa(almacen), ref, "ejecucion.inicio", inicio(f"ej-{i}")) == i + 1
    assert almacen["indice"]["seq"] == 51 and len(almacen["indice"]["ejecuciones"]) == indice.RETENCION_EJECUCIONES
    eventos = {clave for clave in almacen if clave != "indice"}
    assert ("eventos", "1") not in eventos and ("eventos", "51") in eventos and len(eventos) == 50
    assert almacen[("eventos", "51")]["event"] == "ejecucion.inicio" and almacen[("eventos", "51")]["data"]["tienda"] == TIENDA


@pytest.mark.parametrize("valor,esperado", [("", "trazas.json"), ("estado.json", "trazas.json"), ("/tmp/datos/estado.json", "/tmp/datos/trazas.json")])
def test_la_ruta_de_trazas_se_deriva_del_directorio_de_datos_aunque_este_vacio(monkeypatch, valor, esperado):
    monkeypatch.setenv("GEMMYPE_DATA", valor)
    assert repo_local.ruta_por_defecto() == Path(esperado)


@pytest.mark.parametrize("tienda", ["51900000001", "A1B2C3D4E5F6", "a1b2c3d4e5f", "a1b2c3d4e5f6a", "a1b2c3d4e5fg", ""])
def test_la_tienda_debe_tener_el_formato_de_id_publico(tienda):
    with pytest.raises(ValueError, match="tienda"):
        trazas.leer_eventos(tienda, 0, 10)
    if tienda:
        with pytest.raises(ValueError, match="tienda"):
            trazas.iniciar(inicio("ej-1", tienda))
    assert not repo_local.RUTA.exists()


def test_cada_metodo_exige_su_tipo_de_payload():
    with pytest.raises(TypeError, match="PayloadInicio"):
        trazas.iniciar(paso())
    with pytest.raises(TypeError, match="PayloadPaso"):
        trazas.paso(fin())
    with pytest.raises(TypeError, match="PayloadFin"):
        trazas.finalizar(inicio())
    assert not repo_local.RUTA.exists()


def test_limite_se_acota_y_desde_id_negativo_equivale_a_cero():
    for _ in range(520):
        trazas.iniciar(inicio("ej-1"))
    assert len(trazas.leer_eventos(TIENDA, 0, 100_000)) == 500
    assert [e.id for e in trazas.leer_eventos(TIENDA, -5, 2)] == [1, 2]


def test_la_transaccion_falsa_rechaza_leer_despues_de_escribir():
    almacen = {}
    tx = TxFalsa(almacen)
    tx.set(("eventos", "1"), {})
    with pytest.raises(AssertionError, match="lectura"):
        RefFalsa(almacen).get(transaction=tx)


class RepoFirestoreFalso(repo_firestore.RepoTrazasFirestore):
    def __init__(self, almacen):
        super().__init__()
        self._falso = RefFalsa(almacen)

    def _ref(self, tienda):
        return self._falso


def test_desde_ultimas_es_cero_si_hay_menos_ejecuciones_que_las_pedidas():
    assert trazas.desde_ultimas(TIENDA, 20) == 0
    for i in range(19):
        ejecucion(f"ej-{i}")
    assert trazas.desde_ultimas(TIENDA, 20) == 0


def test_desde_ultimas_devuelve_el_seq_anterior_al_primer_evento_de_las_ultimas_n():
    for i in range(25):
        ejecucion(f"ej-{i}")
    ejecucion("ej-otra", OTRA)
    desde = trazas.desde_ultimas(TIENDA, 20)
    assert desde == 15
    eventos = trazas.leer_eventos(TIENDA, desde, 1000)
    assert len(eventos) == 60 and eventos[0].id == 16 and {e.data.id for e in eventos} == {f"ej-{i}" for i in range(5, 25)}
    assert trazas.desde_ultimas(TIENDA, 25) == 0 and trazas.desde_ultimas(TIENDA, 1) == 72
    assert trazas.desde_ultimas(OTRA, 1) == 0


def test_desde_ultimas_con_n_no_positivo_no_reproduce_nada():
    ejecucion("ej-1")
    assert trazas.desde_ultimas(TIENDA, 0) == 3 and trazas.leer_eventos(TIENDA, trazas.desde_ultimas(TIENDA, 0), 10) == []


def test_desde_ultimas_respeta_la_retencion():
    for i in range(60):
        ejecucion(f"ej-{i}")
    assert trazas.desde_ultimas(TIENDA, 20) == 120
    assert trazas.desde_ultimas(TIENDA, 50) == 30 and trazas.desde_ultimas(TIENDA, 51) == 0


def test_desde_ultimas_exige_el_formato_de_tienda():
    with pytest.raises(ValueError, match="tienda"):
        trazas.desde_ultimas("51900000001", 20)


def test_desde_ultimas_en_firestore_usa_el_indice_de_la_tienda():
    almacen = {}
    ref = RefFalsa(almacen)
    for i in range(25):
        for evento in ("ejecucion.inicio", "ejecucion.fin"):
            repo_firestore.escribir_evento(TxFalsa(almacen), ref, evento, inicio(f"ej-{i}"))
    repo = RepoFirestoreFalso(almacen)
    assert repo.desde_ultimas(TIENDA, 20) == 10 and repo.desde_ultimas(TIENDA, 26) == 0 and repo.desde_ultimas(TIENDA, 0) == 50
    assert RepoFirestoreFalso({}).desde_ultimas(TIENDA, 5) == 0
