"""Modelo de usuarios y roles con persistencia en src/data/usuarios.json."""

import hashlib
import json
import os
from rutas import DATA_DIR

USUARIOS_FILE = DATA_DIR / "usuarios.json"

PERFILES = (
    ("Administrador del Sistema", "administrador", "Zonexis Global"),
    ("Gerente del Bar (Supervisor)", "gerente", "El Bar de Moe"),
    ("Analista Municipal (Ayuntamiento)", "analista", "Ayuntamiento"),
    ("Emergencias (Comisaría)", "emergencias", "Comisaría"),
    ("Emergencias (Hospital)", "emergencias", "Hospital"),
)


def _cargar_datos():
    """Carga la lista de usuarios desde data/usuarios.json soportando {'usuarios': [...]}."""
    if not USUARIOS_FILE.exists():
        guardar_usuarios([])
        return []
    try:
        with open(USUARIOS_FILE, "r", encoding="utf-8") as f:
            datos = json.load(f)
    except Exception:
        return []

    if isinstance(datos, dict):
        lista = datos.get("usuarios", [])
        return lista if isinstance(lista, list) else []
    if isinstance(datos, list):
        return datos
    return []


def cargar_usuarios():
    """Devuelve la lista de usuarios registrados."""
    return _cargar_datos()


def guardar_usuarios(usuarios):
    """Guarda la lista de usuarios en el JSON bajo la clave 'usuarios'."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(USUARIOS_FILE, "w", encoding="utf-8") as f:
        json.dump({"usuarios": usuarios}, f, indent=4, ensure_ascii=False)


def hash_password(password, salt):
    """Genera un hash seguro utilizando PBKDF2."""
    if isinstance(salt, str):
        salt_bytes = bytes.fromhex(salt)
    else:
        salt_bytes = salt
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 100000)
    return h.hex()


def buscar(dni):
    """Busca un usuario por su DNI en el fichero JSON persistente."""
    usuarios = _cargar_datos()
    dni_limpio = dni.strip().upper()
    for u in usuarios:
        if u.get("dni", "").strip().upper() == dni_limpio:
            return u
    return None


def crear_usuario(dni, nombre, apellidos, telefono, password, rol, organizacion):
    """Crea un nuevo usuario y lo persiste en data/usuarios.json formateado."""
    dni_limpio = dni.strip().upper()
    nombre_limpio = nombre.strip()
    apellidos_limpio = apellidos.strip()
    telefono_limpio = telefono.strip()

    if not dni_limpio or len(dni_limpio) < 8:
        raise ValueError("Introduce un DNI válido.")
    if not nombre_limpio:
        raise ValueError("El nombre es obligatorio.")
    if not telefono_limpio:
        raise ValueError("El teléfono es obligatorio.")
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")

    usuarios = _cargar_datos()
    for u in usuarios:
        if u.get("dni", "").strip().upper() == dni_limpio:
            raise ValueError("El DNI ya está registrado en el sistema.")

    siguiente_id = max((u.get("id", 0) for u in usuarios), default=0) + 1
    salt = os.urandom(16).hex()
    password_hash = hash_password(password, salt)

    nuevo_usuario = {
        "id": siguiente_id,
        "dni": dni_limpio,
        "nombre": nombre_limpio,
        "apellidos": apellidos_limpio,
        "telefono": telefono_limpio,
        "rol": rol,
        "organizacion": organizacion.strip() if organizacion else "",
        "salt": salt,
        "password_hash": password_hash,
        "activo": True,
    }

    usuarios.append(nuevo_usuario)
    guardar_usuarios(usuarios)
    return nuevo_usuario


def eliminar_usuario(dni):
    """Elimina un usuario por DNI. Lanza ValueError si no existe."""
    dni_limpio = dni.strip().upper()
    usuarios = _cargar_datos()
    nuevos = [u for u in usuarios if u.get("dni", "").strip().upper() != dni_limpio]
    if len(nuevos) == len(usuarios):
        raise ValueError(f"No se encontró ningún usuario con DNI {dni_limpio}.")
    guardar_usuarios(nuevos)


def cambiar_rol(dni, rol, organizacion):
    """Actualiza el rol y la organización de un usuario existente."""
    dni_limpio = dni.strip().upper()
    usuarios = _cargar_datos()
    for u in usuarios:
        if u.get("dni", "").strip().upper() == dni_limpio:
            u["rol"] = rol
            u["organizacion"] = organizacion.strip() if organizacion else ""
            guardar_usuarios(usuarios)
            return u
    raise ValueError(f"No se encontró ningún usuario con DNI {dni_limpio}.")
