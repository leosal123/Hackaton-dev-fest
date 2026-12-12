"""
GemMype · Tiendas SIMULADAS para mostrar la vista multi-tienda a los jurados.

Crea cuatro tiendas de ejemplo (ids «demo-…») marcadas con `demo: true`: el panel las rotula como
«simulada» y no se mezclan con tiendas reales. No toca ningún otro documento.

  py seed_demo.py                 → muestra qué haría y no escribe nada
  py seed_demo.py --confirmar     → crea / actualiza las tiendas simuladas
  py seed_demo.py --borrar        → las elimina

Usa el mismo almacén que el backend: archivo local por defecto, Firestore con GEMMYPE_STORE=firestore
(requiere `gcloud auth application-default login` y GOOGLE_CLOUD_PROJECT=<proyecto>).
"""

from __future__ import annotations

import os
import sys
import time

import negocio

DEMO_ID = "demo-"

# (id, rubro, nombre, [(mensaje del dueño, [operaciones])])
TIENDAS = [
    ("demo-bodega", "bodega", "Bodega Doña Rosa", [
        ("Vendí 6 cajas de leche y 2 sacos de arroz", [{"tipo": "venta", "producto": "leche", "cantidad": 6}, {"tipo": "venta", "producto": "arroz", "cantidad": 2}]),
        ("Le fié 2 aceites a la señora Carmen", [{"tipo": "fiado", "producto": "aceite", "cantidad": 2, "cliente": "Sra. Carmen"}]),
        ("Pagué la luz, 85 soles", [{"tipo": "gasto", "concepto": "Recibo de luz", "monto": 85.0}]),
        ("Vendí 3 gaseosas", [{"tipo": "venta", "producto": "gaseosa", "cantidad": 3}]),
    ]),
    ("demo-ferreteria", "ferreteria", "Ferretería El Constructor", [
        ("Vendí 8 bolsas de cemento", [{"tipo": "venta", "producto": "cemento", "cantidad": 8}]),
        ("2 galones de pintura al contado", [{"tipo": "venta", "producto": "pintura", "cantidad": 2}]),
        ("Al maestro Luis le fié 5 kilos de clavos", [{"tipo": "fiado", "producto": "clavos", "cantidad": 5, "cliente": "Maestro Luis"}]),
        ("Pagué el flete, 120 soles", [{"tipo": "gasto", "concepto": "Flete de mercadería", "monto": 120.0}]),
    ]),
    ("demo-botica", "botica", "Botica Salud Total", [
        ("Vendí 12 paracetamol y 4 alcohol", [{"tipo": "venta", "producto": "paracetamol", "cantidad": 12}, {"tipo": "venta", "producto": "alcohol", "cantidad": 4}]),
        ("3 ibuprofeno", [{"tipo": "venta", "producto": "ibuprofeno", "cantidad": 3}]),
        ("Compré mascarillas a Droguería Perú", [{"tipo": "compra", "proveedor": "Droguería Perú", "items": [{"producto": "mascarilla", "cantidad": 5, "costo_unit": 12.0}], "total": 60.0}]),
    ]),
    ("demo-ropa", "ropa", "Moda Lucía", [
        ("Vendí 5 polos y 2 jeans", [{"tipo": "venta", "producto": "polo", "cantidad": 5}, {"tipo": "venta", "producto": "jean", "cantidad": 2}]),
        ("A Karla le fié una casaca", [{"tipo": "fiado", "producto": "casaca", "cantidad": 1, "cliente": "Karla"}]),
        ("Pagué publicidad, 40 soles", [{"tipo": "gasto", "concepto": "Publicidad en redes", "monto": 40.0}]),
    ]),
]


def armar(est: dict, rubro: str, nombre: str, mensajes: list) -> None:
    negocio.aplicar_rubro(est, rubro)
    est["perfil"].update(nombre=nombre, etapa="listo")
    est["demo"] = True
    for texto, ops in mensajes:
        negocio.log_chat(est, "dueno", texto)
        lineas, _ = negocio.aplicar_ops(est, ops, "texto")
        negocio.log_chat(est, "bot", "✅ Listo, ya lo anoté:\n" + "\n".join(lineas))
        negocio.log_traza(est, {"modelo": "gemini-3.5-flash-lite", "ms": 900, "intencion": ops[0]["tipo"],
                                "llamadas": [{"nombre": f"registrar_{o['tipo']}", "args": {k: v for k, v in o.items() if k != "tipo"}} for o in ops]}, "texto")
    # Reparte las marcas de tiempo en las últimas horas para que el panel se vea como un día de trabajo
    ahora = int(time.time() * 1000)
    for i, m in enumerate(est["movimientos"]):
        m["ts"] = ahora - (7 + i * 41) * 60_000
    for i, c in enumerate(est["chat"]):
        c["ts"] = ahora - (6 + i * 21) * 60_000
    for i, t in enumerate(est["traza"]):
        t["ts"] = ahora - (6 + i * 42) * 60_000


def main() -> None:
    destino = "Firestore" if negocio.USAR_FIRESTORE else f"archivo local {negocio.RUTA}"
    if "--borrar" in sys.argv:
        print(f"Se eliminarán las tiendas «{DEMO_ID}…» en {destino}.")
        if "--confirmar" not in sys.argv:
            print("Agrega --confirmar para ejecutar.")
            return
        for id_, *_ in TIENDAS:
            if negocio.USAR_FIRESTORE:
                negocio._ref_firestore(id_).delete()  # noqa: SLF001
            else:
                todo = negocio._leer()  # noqa: SLF001
                todo.pop(id_, None)
                negocio._escribir(todo)  # noqa: SLF001
        print("Listo.")
        return
    print(f"Tiendas simuladas a crear en {destino}:")
    for id_, rubro, nombre, msgs in TIENDAS:
        print(f"  · {id_:16} {nombre} ({rubro}), {len(msgs)} mensajes de ejemplo")
    if "--confirmar" not in sys.argv:
        print("\nNo se escribió nada. Agrega --confirmar para crearlas.")
        return
    for id_, rubro, nombre, msgs in TIENDAS:
        negocio.transaccion(id_, lambda e, r=rubro, n=nombre, m=msgs: armar(e, r, n, m))
    print("Listo: tiendas simuladas creadas (marcadas como «simulada» en el panel).")


if __name__ == "__main__":
    if not os.getenv("GEMMYPE_DATA") and not negocio.USAR_FIRESTORE:
        print("Aviso: se usará el archivo local por defecto.")
    main()
