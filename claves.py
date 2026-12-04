"""Proteccion de contraseñas: hash con sal (scrypt) y politica de complejidad."""
import re

from werkzeug.security import check_password_hash, generate_password_hash

LONGITUD_MINIMA = 10
LONGITUD_MAXIMA = 128


def hash_clave(clave):
    # scrypt con sal aleatoria por usuario; el resultado incluye algoritmo, parametros y sal
    return generate_password_hash(clave, method="scrypt")


def verificar_clave(hash_guardado, clave):
    return check_password_hash(hash_guardado, clave)


def errores_de_politica(clave):
    errores = []
    if not LONGITUD_MINIMA <= len(clave) <= LONGITUD_MAXIMA:
        errores.append(f"La contraseña debe tener entre {LONGITUD_MINIMA} y {LONGITUD_MAXIMA} caracteres.")
    if not (re.search(r"[a-z]", clave) and re.search(r"[A-Z]", clave)
            and re.search(r"\d", clave) and re.search(r"[^A-Za-z0-9]", clave)):
        errores.append("La contraseña debe incluir mayúsculas, minúsculas, números y un símbolo.")
    return errores
