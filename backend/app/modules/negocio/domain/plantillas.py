from typing import Any


def armar_producto(nombre: str, unidad: str, precio: float, costo: float, stock: int, minimo: int) -> dict[str, Any]:
    return {"nombre": nombre, "unidad": unidad, "precio": precio, "costo": costo, "stock": stock, "minimo": minimo}


# Catálogos iniciales por rubro. El dueño elige uno al empezar; luego se ajusta con sus mensajes.
PLANTILLAS: dict[str, dict[str, dict[str, Any]]] = {
    "bodega": {
        "arroz": armar_producto("Arroz", "saco 5 kg", 22.0, 18.5, 14, 5),
        "leche": armar_producto("Leche evaporada", "caja", 4.8, 3.9, 30, 10),
        "aceite": armar_producto("Aceite vegetal", "botella 1 L", 9.5, 8.2, 8, 6),
        "azucar": armar_producto("Azúcar rubia", "bolsa 1 kg", 4.2, 3.5, 12, 8),
        "huevos": armar_producto("Huevos", "jaba x30", 15.0, 12.5, 5, 3),
        "fideos": armar_producto("Fideos", "paquete 500 g", 3.2, 2.4, 25, 10),
        "gaseosa": armar_producto("Gaseosa", "botella 3 L", 10.5, 8.6, 9, 6),
    },
    "cafeteria": {
        "cafe": armar_producto("Café americano", "taza", 6.0, 1.8, 60, 15),
        "capuchino": armar_producto("Capuchino", "taza", 9.0, 2.6, 50, 15),
        "latte": armar_producto("Latte", "taza", 10.0, 3.0, 40, 12),
        "tostada_salmon": armar_producto("Tostada de salmón", "porción", 18.0, 8.5, 12, 4),
        "sandwich": armar_producto("Sándwich de pollo", "unidad", 12.0, 5.5, 20, 6),
        "torta": armar_producto("Porción de torta", "porción", 10.0, 4.0, 14, 4),
        "jugo": armar_producto("Jugo natural", "vaso", 8.0, 2.5, 30, 10),
        "agua": armar_producto("Agua mineral", "botella", 4.0, 1.5, 40, 12),
    },
    "ferreteria": {
        "cemento": armar_producto("Cemento", "bolsa 42.5 kg", 32.0, 27.0, 40, 10),
        "clavos": armar_producto("Clavos 3\"", "kg", 7.5, 5.5, 25, 8),
        "pintura": armar_producto("Pintura látex", "galón", 48.0, 36.0, 10, 4),
        "tubo_pvc": armar_producto("Tubo PVC 1/2\"", "unidad", 9.0, 6.5, 30, 10),
        "cable": armar_producto("Cable eléctrico 2.5 mm", "metro", 2.8, 1.9, 150, 40),
        "foco_led": armar_producto("Foco LED 9 W", "unidad", 6.0, 3.8, 35, 10),
        "brocha": armar_producto("Brocha 3\"", "unidad", 8.0, 5.0, 12, 4),
    },
    "botica": {
        "paracetamol": armar_producto("Paracetamol 500 mg", "blíster x10", 2.5, 1.4, 80, 20),
        "ibuprofeno": armar_producto("Ibuprofeno 400 mg", "blíster x10", 4.0, 2.4, 60, 15),
        "alcohol": armar_producto("Alcohol 70°", "frasco 250 ml", 5.0, 3.2, 30, 8),
        "vitamina_c": armar_producto("Vitamina C", "tubo x10", 9.0, 6.0, 25, 8),
        "suero_oral": armar_producto("Suero oral", "sobre", 3.0, 1.8, 40, 12),
        "curitas": armar_producto("Curitas", "caja x20", 5.5, 3.5, 20, 6),
        "mascarilla": armar_producto("Mascarilla", "caja x50", 18.0, 12.0, 10, 3),
    },
    "ropa": {
        "polo": armar_producto("Polo de algodón", "unidad", 35.0, 18.0, 40, 10),
        "jean": armar_producto("Jean", "unidad", 89.0, 52.0, 20, 6),
        "casaca": armar_producto("Casaca", "unidad", 129.0, 78.0, 10, 3),
        "vestido": armar_producto("Vestido", "unidad", 99.0, 55.0, 12, 4),
        "medias": armar_producto("Medias", "par", 8.0, 3.5, 60, 15),
        "zapatillas": armar_producto("Zapatillas", "par", 149.0, 95.0, 8, 3),
        "gorra": armar_producto("Gorra", "unidad", 25.0, 11.0, 15, 5),
    },
    "otro": {},
}
RUBROS: list[tuple[str, str]] = [
    ("bodega", "Bodega / minimarket"), ("cafeteria", "Cafetería / restaurante"), ("ferreteria", "Ferretería"),
    ("botica", "Botica / farmacia"), ("ropa", "Ropa / boutique"), ("otro", "Otro rubro"),
]
NOMBRE_RUBRO = dict(RUBROS)
