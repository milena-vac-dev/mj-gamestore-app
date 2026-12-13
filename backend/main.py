import hashlib
import json
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional, Union

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from database import get_connection
from ml.modelo_apriori import entrenar_y_evaluar_apriori
from ml.modelo_kmeans import ejecutar_segmentacion

ORIGENES = ["http://localhost:5173", "http://127.0.0.1:5173"]
PATRON_FECHA = r"^\d{4}-\d{2}-\d{2}$"
PATRON_CORREO = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
RUTA_APRIORI_JSON = Path(__file__).resolve().parent / "ml" / "salida" / "resultados_apriori.json"

app = FastAPI(title="MJ GameStore API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENES,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def hash_password(raw_password: str) -> str:
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


def extraer_id(valor: Union[int, str]) -> int:
    if isinstance(valor, int):
        return valor
    texto = str(valor).strip()
    if " - " in texto:
        return int(texto.split(" - ")[0])
    return int(texto)


def traducir_error_mysql(err: Exception) -> str:
    msg = str(err)
    bajo = msg.lower()
    if "Duplicate entry" in msg:
        if "nombre_usuario" in msg:
            return "Ese nombre de usuario ya está registrado. Elige otro."
        if "email" in msg:
            return "Ese correo electrónico ya está registrado. Usa otro."
        if "nombre_genero" in msg:
            return "Ese género ya existe en la base de datos."
        if "titulo" in msg:
            return "Ya existe un videojuego con ese título."
        return "Ya existe un registro con esos mismos datos."
    if "foreign key constraint fails" in msg or "1452" in msg:
        if "id_usuario" in msg:
            return "El ID de usuario ingresado no existe en la base de datos."
        if "id_juego" in msg:
            return "El ID de videojuego ingresado no existe en la base de datos."
        return "No se puede completar la operación porque está vinculado a otros registros."
    if "1451" in msg:
        return "No se puede eliminar este registro porque tiene datos asociados."
    if "check constraint" in bajo or ("constraint" in bajo and ("violated" in bajo or "failed" in bajo)):
        return "Algún valor está fuera del rango permitido por la base de datos."
    if "out of range" in bajo:
        return "Algún número es demasiado grande."
    if "data too long" in bajo:
        return "Algún texto es demasiado largo."
    if "incorrect date" in bajo:
        return "La fecha ingresada no es válida."
    if "invalid literal for int()" in msg:
        return "Selecciona un usuario y un videojuego válidos de la lista."
    return f"Error en la base de datos: {msg}"


@contextmanager
def conexion(transaccion: bool = False):
    """Abre la conexión, la cierra siempre y traduce los errores de MySQL.
    Con transaccion=True todo se guarda junto o no se guarda nada."""
    try:
        conn = get_connection()
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="No se pudo conectar con la base de datos. Verifica que MySQL esté encendido.",
        )
    try:
        if transaccion:
            conn.autocommit(False)
        yield conn
        if transaccion:
            conn.commit()
    except HTTPException:
        if transaccion:
            conn.rollback()
        raise
    except Exception as e:
        if transaccion:
            conn.rollback()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    finally:
        conn.close()


ETIQUETAS = {
    "title": "Título", "genre": "Género", "developer": "Desarrollador", "price": "Precio",
    "discount": "Descuento", "rating": "Calificación", "game_mode": "Modo de juego",
    "release_date": "Fecha de lanzamiento", "name": "Nombre", "email": "Correo",
    "password": "Contraseña", "country": "País", "age": "Edad",
    "favorite_genre": "Género preferido", "created_at": "Fecha de registro",
    "user_id": "Usuario", "game_id": "Videojuego", "payment_method": "Método de pago",
    "date": "Fecha", "description": "Descripción",
}


def mensaje_validacion(err: dict) -> str:
    campo = ETIQUETAS.get(str(err["loc"][-1]), str(err["loc"][-1]))
    tipo = err["type"]
    ctx = err.get("ctx") or {}
    if tipo == "missing":
        txt = "es obligatorio"
    elif tipo == "greater_than_equal":
        txt = f"debe ser mayor o igual a {ctx.get('ge')}"
    elif tipo == "less_than_equal":
        txt = f"debe ser menor o igual a {ctx.get('le')}"
    elif tipo == "string_too_short":
        txt = "no puede estar vacío"
    elif tipo == "string_too_long":
        txt = f"admite máximo {ctx.get('max_length')} caracteres"
    elif tipo == "string_pattern_mismatch":
        txt = "no tiene un formato válido"
    else:
        txt = "no es válido"
    return f"{campo} {txt}"


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    mensajes = list(dict.fromkeys(mensaje_validacion(e) for e in exc.errors()))
    return JSONResponse(status_code=400, content={"detail": ". ".join(mensajes) + "."})


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Error inesperado: se responde 500 con CORS para que el navegador muestre el mensaje.
    respuesta = JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor. Revisa la terminal del backend."},
    )
    origen = request.headers.get("origin")
    if origen in ORIGENES:
        respuesta.headers["Access-Control-Allow-Origin"] = origen
        respuesta.headers["Access-Control-Allow-Credentials"] = "true"
    return respuesta


# -------------------- MODELOS PYDANTIC --------------------
class Base(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class GameIn(Base):
    title: str = Field(min_length=1, max_length=100)
    genre: str = Field(min_length=1, max_length=40)
    developer: str = Field(min_length=1, max_length=80)
    price: float = Field(ge=0, le=9999.99)
    discount: int = Field(default=0, ge=0, le=90)
    rating: float = Field(default=0.0, ge=0, le=5)
    game_mode: Literal["Un jugador", "Multijugador", "Cooperativo"] = "Un jugador"
    release_date: Optional[str] = Field(default=None, pattern=PATRON_FECHA)


class UserIn(Base):
    name: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=1, max_length=100, pattern=PATRON_CORREO)
    password: str = Field(min_length=1, max_length=100)
    country: str = Field(default="Ecuador", min_length=1, max_length=50)
    age: int = Field(ge=13, le=99)
    favorite_genre: str = Field(min_length=1, max_length=40)
    created_at: Optional[str] = Field(default=None, pattern=PATRON_FECHA)


class PurchaseIn(Base):
    user_id: Union[int, str]
    game_id: Union[int, str]
    payment_method: Literal["Tarjeta Crédito", "Tarjeta Débito", "PayPal", "Saldo Cartera"] = "Tarjeta Crédito"
    price: float = Field(default=0, ge=0, le=9999.99)  # se ignora: el servidor calcula el precio
    date: Optional[str] = Field(default=None, pattern=PATRON_FECHA)


class GenreIn(Base):
    name: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=150)


def no_existe(texto: str):
    return HTTPException(status_code=404, detail=texto)


# -------------------- CRUD: VIDEOJUEGOS (/api/games) --------------------
def buscar_genero(cur, nombre: str) -> int:
    cur.execute("SELECT id_genero FROM generos WHERE nombre_genero = %s", (nombre,))
    gen = cur.fetchone()
    if not gen:
        raise HTTPException(status_code=400, detail=f"El género '{nombre}' no existe. Elige uno de la lista.")
    return gen["id_genero"]


@app.get("/api/games")
def list_games():
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    v.id_juego AS id,
                    v.titulo AS title,
                    g.nombre_genero AS genre,
                    v.desarrollador AS developer,
                    CAST(v.precio AS DOUBLE) AS price,
                    v.descuento_porcentaje AS discount,
                    CAST(v.calificacion_promedio AS DOUBLE) AS rating,
                    v.modo_juego AS game_mode,
                    DATE_FORMAT(v.fecha_lanzamiento, '%Y-%m-%d') AS release_date
                FROM videojuegos v
                INNER JOIN generos g ON v.id_genero = g.id_genero
                ORDER BY v.id_juego ASC
            """)
            return cur.fetchall()


@app.post("/api/games", status_code=201)
def create_game(payload: GameIn):
    fecha_actual = payload.release_date or datetime.now().strftime("%Y-%m-%d")
    with conexion() as conn:
        with conn.cursor() as cur:
            id_genero = buscar_genero(cur, payload.genre)
            cur.execute("""
                INSERT INTO videojuegos (
                    titulo, id_genero, desarrollador, precio,
                    descuento_porcentaje, calificacion_promedio, modo_juego, fecha_lanzamiento
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                payload.title,
                id_genero,
                payload.developer,
                payload.price,
                payload.discount,
                payload.rating,
                payload.game_mode,
                fecha_actual,
            ))
            new_id = cur.lastrowid
    data = payload.model_dump()
    data["release_date"] = fecha_actual
    return {"id": new_id, **data}


@app.put("/api/games/{game_id}")
def update_game(game_id: int, payload: GameIn):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT fecha_lanzamiento AS f FROM videojuegos WHERE id_juego = %s", (game_id,))
            actual = cur.fetchone()
            if not actual:
                raise no_existe("El videojuego no existe.")
            id_genero = buscar_genero(cur, payload.genre)
            fecha = payload.release_date or str(actual["f"])[:10]
            cur.execute("""
                UPDATE videojuegos
                SET titulo = %s, id_genero = %s, desarrollador = %s, precio = %s,
                    descuento_porcentaje = %s, calificacion_promedio = %s, modo_juego = %s,
                    fecha_lanzamiento = %s
                WHERE id_juego = %s
            """, (
                payload.title, id_genero, payload.developer, payload.price,
                payload.discount, payload.rating, payload.game_mode, fecha, game_id,
            ))
    data = payload.model_dump()
    data["release_date"] = fecha
    return {"id": game_id, **data}


@app.delete("/api/games/{game_id}", status_code=204)
def delete_game(game_id: int):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT (SELECT COUNT(*) FROM detalle_compras WHERE id_juego = %s)
                     + (SELECT COUNT(*) FROM interacciones_navegacion WHERE id_juego = %s) AS n
            """, (game_id, game_id))
            if cur.fetchone()["n"] > 0:
                raise HTTPException(status_code=400, detail="No se puede eliminar: el videojuego tiene compras o interacciones asociadas.")
            cur.execute("DELETE FROM videojuegos WHERE id_juego = %s", (game_id,))
            if cur.rowcount == 0:
                raise no_existe("El videojuego no existe.")
    return None


# -------------------- CRUD: USUARIOS (/api/users) --------------------
@app.get("/api/users")
def list_users():
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    id_usuario AS id,
                    nombre_usuario AS name,
                    email,
                    '••••••••' AS password,
                    pais AS country,
                    edad AS age,
                    genero_preferido AS favorite_genre,
                    DATE_FORMAT(fecha_registro, '%Y-%m-%d') AS created_at
                FROM usuarios
                ORDER BY id_usuario ASC
            """)
            return cur.fetchall()


@app.post("/api/users", status_code=201)
def create_user(payload: UserIn):
    ahora = datetime.now()
    fecha_db = f"{payload.created_at} 12:00:00" if payload.created_at else ahora.strftime("%Y-%m-%d %H:%M:%S")
    fecha_vista = payload.created_at or ahora.strftime("%Y-%m-%d")
    hashed_pw = hash_password(payload.password)

    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO usuarios (
                    nombre_usuario, email, password_hash, pais, edad, genero_preferido, fecha_registro
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                payload.name,
                payload.email,
                hashed_pw,
                payload.country,
                payload.age,
                payload.favorite_genre,
                fecha_db,
            ))
            new_id = cur.lastrowid
    data = payload.model_dump()
    data["created_at"] = fecha_vista
    return {"id": new_id, **data}


@app.put("/api/users/{user_id}")
def update_user(user_id: int, payload: UserIn):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT fecha_registro AS f FROM usuarios WHERE id_usuario = %s", (user_id,))
            actual = cur.fetchone()
            if not actual:
                raise no_existe("El usuario no existe.")
            if payload.password and payload.password != "••••••••":
                cur.execute("""
                    UPDATE usuarios
                    SET nombre_usuario = %s,
                        email = %s,
                        password_hash = %s,
                        pais = %s,
                        edad = %s,
                        genero_preferido = %s
                    WHERE id_usuario = %s
                """, (
                    payload.name,
                    payload.email,
                    hash_password(payload.password),
                    payload.country,
                    payload.age,
                    payload.favorite_genre,
                    user_id,
                ))
            else:
                cur.execute("""
                    UPDATE usuarios
                    SET nombre_usuario = %s,
                        email = %s,
                        pais = %s,
                        edad = %s,
                        genero_preferido = %s
                    WHERE id_usuario = %s
                """, (
                    payload.name,
                    payload.email,
                    payload.country,
                    payload.age,
                    payload.favorite_genre,
                    user_id,
                ))
    data = payload.model_dump()
    data["created_at"] = str(actual["f"])[:10]
    return {"id": user_id, **data}


@app.delete("/api/users/{user_id}", status_code=204)
def delete_user(user_id: int):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT (SELECT COUNT(*) FROM compras WHERE id_usuario = %s)
                     + (SELECT COUNT(*) FROM interacciones_navegacion WHERE id_usuario = %s) AS n
            """, (user_id, user_id))
            if cur.fetchone()["n"] > 0:
                raise HTTPException(status_code=400, detail="No se puede eliminar: el usuario tiene compras o interacciones registradas.")
            cur.execute("DELETE FROM usuarios WHERE id_usuario = %s", (user_id,))
            if cur.rowcount == 0:
                raise no_existe("El usuario no existe.")
    return None


# -------------------- CRUD: COMPRAS (/api/purchases) --------------------
def nombre_usuario(cur, uid: int) -> str:
    cur.execute("SELECT nombre_usuario FROM usuarios WHERE id_usuario = %s", (uid,))
    fila = cur.fetchone()
    if not fila:
        raise HTTPException(status_code=400, detail="El usuario seleccionado no existe.")
    return fila["nombre_usuario"]


def datos_juego(cur, gid: int):
    """Devuelve (título, precio final con descuento). El precio lo calcula el servidor."""
    cur.execute("SELECT titulo, precio, descuento_porcentaje FROM videojuegos WHERE id_juego = %s", (gid,))
    fila = cur.fetchone()
    if not fila:
        raise HTTPException(status_code=400, detail="El videojuego seleccionado no existe.")
    precio = round(float(fila["precio"]) * (1 - fila["descuento_porcentaje"] / 100), 2)
    return fila["titulo"], precio


def ya_compro(cur, uid: int, gid: int, excluir_detalle: Optional[int] = None) -> bool:
    sql = """
        SELECT 1 FROM detalle_compras dc
        INNER JOIN compras c ON c.id_compra = dc.id_compra
        WHERE c.id_usuario = %s AND dc.id_juego = %s
    """
    args = [uid, gid]
    if excluir_detalle is not None:
        sql += " AND dc.id_detalle <> %s"
        args.append(excluir_detalle)
    cur.execute(sql, args)
    return cur.fetchone() is not None


def recalcular_total(cur, id_compra: int):
    cur.execute("""
        UPDATE compras
        SET total_pagado = (SELECT COALESCE(SUM(precio_unitario), 0) FROM detalle_compras WHERE id_compra = %s)
        WHERE id_compra = %s
    """, (id_compra, id_compra))


@app.get("/api/purchases")
def list_purchases():
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    dc.id_detalle AS id,
                    CONCAT(u.id_usuario, ' - ', u.nombre_usuario) AS user_id,
                    CONCAT(v.id_juego, ' - ', v.titulo) AS game_id,
                    c.metodo_pago AS payment_method,
                    CAST(dc.precio_unitario AS DOUBLE) AS price,
                    DATE_FORMAT(c.fecha_compra, '%Y-%m-%d') AS date
                FROM detalle_compras dc
                INNER JOIN compras c ON dc.id_compra = c.id_compra
                INNER JOIN usuarios u ON c.id_usuario = u.id_usuario
                INNER JOIN videojuegos v ON dc.id_juego = v.id_juego
                ORDER BY dc.id_detalle DESC
            """)
            return cur.fetchall()


@app.post("/api/purchases", status_code=201)
def create_purchase(payload: PurchaseIn):
    ahora = datetime.now()
    fecha_db = f"{payload.date} 12:00:00" if payload.date else ahora.strftime("%Y-%m-%d %H:%M:%S")
    fecha_vista = payload.date or ahora.strftime("%Y-%m-%d")
    with conexion(transaccion=True) as conn:
        uid = extraer_id(payload.user_id)
        gid = extraer_id(payload.game_id)
        with conn.cursor() as cur:
            usuario = nombre_usuario(cur, uid)
            titulo, precio = datos_juego(cur, gid)
            if ya_compro(cur, uid, gid):
                raise HTTPException(status_code=400, detail="Este usuario ya compró ese videojuego.")
            cur.execute("""
                INSERT INTO compras (id_usuario, fecha_compra, metodo_pago, total_pagado)
                VALUES (%s, %s, %s, %s)
            """, (uid, fecha_db, payload.payment_method, precio))
            id_compra = cur.lastrowid
            cur.execute("""
                INSERT INTO detalle_compras (id_compra, id_juego, precio_unitario)
                VALUES (%s, %s, %s)
            """, (id_compra, gid, precio))
            new_id = cur.lastrowid
    data = payload.model_dump()
    data["user_id"] = f"{uid} - {usuario}"
    data["game_id"] = f"{gid} - {titulo}"
    data["price"] = precio
    data["date"] = fecha_vista
    return {"id": new_id, **data}


@app.put("/api/purchases/{detail_id}")
def update_purchase(detail_id: int, payload: PurchaseIn):
    with conexion(transaccion=True) as conn:
        uid = extraer_id(payload.user_id)
        gid = extraer_id(payload.game_id)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT dc.id_compra, c.id_usuario, c.fecha_compra
                FROM detalle_compras dc
                INNER JOIN compras c ON c.id_compra = dc.id_compra
                WHERE dc.id_detalle = %s
            """, (detail_id,))
            actual = cur.fetchone()
            if not actual:
                raise no_existe("La compra no existe.")
            id_compra = actual["id_compra"]

            usuario = nombre_usuario(cur, uid)
            titulo, precio = datos_juego(cur, gid)
            if ya_compro(cur, uid, gid, excluir_detalle=detail_id):
                raise HTTPException(status_code=400, detail="Este usuario ya compró ese videojuego.")
            if uid != actual["id_usuario"]:
                cur.execute("SELECT COUNT(*) AS n FROM detalle_compras WHERE id_compra = %s", (id_compra,))
                if cur.fetchone()["n"] > 1:
                    raise HTTPException(status_code=400, detail="Esta compra incluye varios videojuegos: no se puede cambiar el usuario.")

            cur.execute(
                "UPDATE detalle_compras SET id_juego = %s, precio_unitario = %s WHERE id_detalle = %s",
                (gid, precio, detail_id),
            )
            cur.execute(
                "UPDATE compras SET id_usuario = %s, metodo_pago = %s WHERE id_compra = %s",
                (uid, payload.payment_method, id_compra),
            )
            recalcular_total(cur, id_compra)
    data = payload.model_dump()
    data["user_id"] = f"{uid} - {usuario}"
    data["game_id"] = f"{gid} - {titulo}"
    data["price"] = precio
    data["date"] = str(actual["fecha_compra"])[:10]
    return {"id": detail_id, **data}


@app.delete("/api/purchases/{detail_id}", status_code=204)
def delete_purchase(detail_id: int):
    with conexion(transaccion=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_compra FROM detalle_compras WHERE id_detalle = %s", (detail_id,))
            fila = cur.fetchone()
            if not fila:
                raise no_existe("La compra no existe.")
            id_compra = fila["id_compra"]
            cur.execute("DELETE FROM detalle_compras WHERE id_detalle = %s", (detail_id,))
            cur.execute("SELECT COUNT(*) AS n FROM detalle_compras WHERE id_compra = %s", (id_compra,))
            if cur.fetchone()["n"] == 0:
                cur.execute("DELETE FROM compras WHERE id_compra = %s", (id_compra,))
            else:
                recalcular_total(cur, id_compra)
    return None


# -------------------- CRUD: GÉNEROS (/api/genres) --------------------
@app.get("/api/genres")
def list_genres():
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id_genero AS id, nombre_genero AS name, descripcion AS description
                FROM generos
                ORDER BY id_genero ASC
            """)
            return cur.fetchall()


@app.post("/api/genres", status_code=201)
def create_genre(payload: GenreIn):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO generos (nombre_genero, descripcion) VALUES (%s, %s)",
                (payload.name, payload.description),
            )
            new_id = cur.lastrowid
    return {"id": new_id, **payload.model_dump()}


@app.put("/api/genres/{genre_id}")
def update_genre(genre_id: int, payload: GenreIn):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM generos WHERE id_genero = %s", (genre_id,))
            if not cur.fetchone():
                raise no_existe("El género no existe.")
            cur.execute(
                "UPDATE generos SET nombre_genero = %s, descripcion = %s WHERE id_genero = %s",
                (payload.name, payload.description, genre_id),
            )
    return {"id": genre_id, **payload.model_dump()}


@app.delete("/api/genres/{genre_id}", status_code=204)
def delete_genre(genre_id: int):
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM videojuegos WHERE id_genero = %s", (genre_id,))
            if cur.fetchone()["n"] > 0:
                raise HTTPException(status_code=400, detail="No se puede eliminar un género con videojuegos asignados.")
            cur.execute("DELETE FROM generos WHERE id_genero = %s", (genre_id,))
            if cur.rowcount == 0:
                raise no_existe("El género no existe.")
    return None


# -------------------- OPCIONES AUTOCOMPLETADO --------------------
@app.get("/api/options/users")
def get_user_options():
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_usuario AS id, nombre_usuario AS name, email FROM usuarios ORDER BY nombre_usuario ASC")
            return cur.fetchall()


@app.get("/api/options/games")
def get_game_options():
    # El precio mostrado es el precio final (con descuento), el mismo que guarda la compra.
    with conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id_juego AS id, titulo AS title,
                       CAST(ROUND(precio * (1 - descuento_porcentaje / 100.0), 2) AS DOUBLE) AS price
                FROM videojuegos ORDER BY titulo ASC
            """)
            return cur.fetchall()


# -------------------- MINERÍA DE DATOS: K-MEANS --------------------
@app.get("/api/ml/segmentacion-usuarios")
def get_segmentacion_usuarios(k: Optional[int] = None):
    return ejecutar_segmentacion(k_fijo=k)


# -------------------- MINERÍA DE DATOS: APRIORI --------------------
@app.get("/api/ml/apriori")
def get_resultados_apriori():
    """Devuelve los resultados del modelo Apriori (o lo entrena si aún no existe el archivo)."""
    if not RUTA_APRIORI_JSON.exists():
        return entrenar_y_evaluar_apriori()
    with open(RUTA_APRIORI_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/ml/apriori/reentrenar")
def reentrenar_apriori():
    """Re-ejecuta el entrenamiento y validación Train/Test de Apriori con los datos actuales de MySQL."""
    try:
        return entrenar_y_evaluar_apriori()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"No se pudo re-entrenar Apriori: {str(e)}")


# -------------------- TIENDA Y DASHBOARD --------------------
@app.get("/api/recommendations")
def get_recommendations():
    """Alimenta la sección 'Para ti' de la tienda usando las reglas descubiertas por Apriori."""
    if not RUTA_APRIORI_JSON.exists():
        datos_apriori = entrenar_y_evaluar_apriori()
    else:
        with open(RUTA_APRIORI_JSON, "r", encoding="utf-8") as f:
            datos_apriori = json.load(f)

    reglas = datos_apriori.get("reglas", [])
    match_por_juego = {}
    razones = []

    for r in reglas:
        razones.append(
            f"{' + '.join(r['antecedentes'])} → {' + '.join(r['consecuentes'])} (Lift {r['lift_train']}x)"
        )
        prob_pct = round(r["confianza_train"] * 100)
        for gid in r["consecuentes_ids"]:
            if gid not in match_por_juego or prob_pct > match_por_juego[gid]:
                match_por_juego[gid] = prob_pct

    ids_apriori = list(match_por_juego.keys())
    items = []

    with conexion() as conn:
        with conn.cursor() as cur:
            if ids_apriori:
                placeholders = ", ".join(["%s"] * len(ids_apriori))
                cur.execute(
                    f"""
                    SELECT
                        v.id_juego AS id,
                        v.titulo AS title,
                        g.nombre_genero AS genre,
                        CAST(ROUND(v.precio * (1 - v.descuento_porcentaje / 100.0), 2) AS DOUBLE) AS price
                    FROM videojuegos v
                    INNER JOIN generos g ON v.id_genero = g.id_genero
                    WHERE v.id_juego IN ({placeholders})
                    """,
                    ids_apriori,
                )
                filas_por_id = {fila["id"]: fila for fila in cur.fetchall()}
                for gid in ids_apriori:
                    if gid in filas_por_id:
                        juego = filas_por_id[gid]
                        juego["match"] = match_por_juego[gid]
                        items.append(juego)

            # Completa hasta 6 tarjetas con los mejor calificados si hay menos de 6 consecuentes únicos
            faltantes = 6 - len(items)
            if faltantes > 0:
                if ids_apriori:
                    placeholders = ", ".join(["%s"] * len(ids_apriori))
                    cur.execute(
                        f"""
                        SELECT
                            v.id_juego AS id,
                            v.titulo AS title,
                            g.nombre_genero AS genre,
                            CAST(ROUND(v.precio * (1 - v.descuento_porcentaje / 100.0), 2) AS DOUBLE) AS price,
                            v.calificacion_promedio
                        FROM videojuegos v
                        INNER JOIN generos g ON v.id_genero = g.id_genero
                        WHERE v.id_juego NOT IN ({placeholders})
                        ORDER BY v.calificacion_promedio DESC
                        LIMIT %s
                        """,
                        (*ids_apriori, faltantes),
                    )
                else:
                    cur.execute(
                        """
                        SELECT
                            v.id_juego AS id,
                            v.titulo AS title,
                            g.nombre_genero AS genre,
                            CAST(ROUND(v.precio * (1 - v.descuento_porcentaje / 100.0), 2) AS DOUBLE) AS price,
                            v.calificacion_promedio
                        FROM videojuegos v
                        INNER JOIN generos g ON v.id_genero = g.id_genero
                        ORDER BY v.calificacion_promedio DESC
                        LIMIT %s
                        """,
                        (faltantes,),
                    )
                for r in cur.fetchall():
                    items.append({
                        "id": r["id"],
                        "title": r["title"],
                        "genre": r["genre"],
                        "price": r["price"],
                        "match": int(r["calificacion_promedio"] * 18),
                    })

    return {
        "reasons": razones[:4] if razones else ["Catálogo activo de MJ GameStore"],
        "items": items,
    }


@app.get("/api/dashboard")
def get_dashboard(genre: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None):
    return {}