import hashlib
from datetime import datetime
from typing import Optional, Union
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from database import get_connection

app = FastAPI(title="MJ GameStore API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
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
    if "Duplicate entry" in msg:
        if "nombre_usuario" in msg:
            return "Ese nombre de usuario ya está registrado. Elige otro."
        if "email" in msg:
            return "Ese correo electrónico ya está registrado. Usa otro."
        if "nombre_genero" in msg:
            return "Ese género ya existe en la base de datos."
        return "Ya existe un registro con esos mismos datos."
    if "foreign key constraint fails" in msg or "1452" in msg:
        if "id_usuario" in msg:
            return "El ID de usuario ingresado no existe en la base de datos."
        if "id_juego" in msg:
            return "El ID de videojuego ingresado no existe en la base de datos."
        return "No se puede completar la operación porque está vinculado a otros registros."
    if "1451" in msg:
        return "No se puede eliminar este registro porque tiene datos asociados."
    if "invalid literal for int()" in msg:
        return "Selecciona un usuario y un videojuego válidos de la lista."
    return f"Error en la base de datos: {msg}"


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"detail": "Verifica los valores ingresados: no se permiten números negativos ni calificaciones mayores a 5."},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=400,
        content={"detail": traducir_error_mysql(exc)},
    )


# -------------------- MODELOS PYDANTIC --------------------
class GameIn(BaseModel):
    title: str
    genre: str
    developer: str
    price: float = Field(ge=0)
    discount: int = Field(default=0, ge=0, le=100)
    rating: float = Field(default=0.0, ge=0, le=5)
    game_mode: str = "Un jugador"
    release_date: Optional[str] = None


class UserIn(BaseModel):
    name: str
    email: str
    password: str
    country: str = "Ecuador"
    age: int = Field(ge=10, le=100)
    favorite_genre: str
    created_at: Optional[str] = None


class PurchaseIn(BaseModel):
    user_id: Union[int, str]
    game_id: Union[int, str]
    payment_method: str = "Tarjeta Crédito"
    price: float = Field(ge=0)
    date: Optional[str] = None


class GenreIn(BaseModel):
    name: str
    description: str


# -------------------- CRUD: VIDEOJUEGOS (/api/games) --------------------
@app.get("/api/games")
def list_games():
    conn = get_connection()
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
        rows = cur.fetchall()
    conn.close()
    return rows


@app.post("/api/games", status_code=201)
def create_game(payload: GameIn):
    fecha_actual = payload.release_date or datetime.now().strftime("%Y-%m-%d")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_genero FROM generos WHERE nombre_genero = %s", (payload.genre,))
            gen = cur.fetchone()
            if not gen:
                cur.execute("SELECT id_genero FROM generos LIMIT 1")
                gen = cur.fetchone()

            cur.execute("""
                INSERT INTO videojuegos (
                    titulo, id_genero, desarrollador, precio,
                    descuento_porcentaje, calificacion_promedio, modo_juego, fecha_lanzamiento
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                payload.title,
                gen["id_genero"],
                payload.developer,
                payload.price,
                payload.discount,
                payload.rating,
                payload.game_mode,
                fecha_actual,
            ))
            new_id = cur.lastrowid
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    data = payload.model_dump()
    data["release_date"] = fecha_actual
    return {"id": new_id, **data}


@app.put("/api/games/{game_id}")
def update_game(game_id: int, payload: GameIn):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_genero FROM generos WHERE nombre_genero = %s", (payload.genre,))
            gen = cur.fetchone()
            if not gen:
                cur.execute("SELECT id_genero FROM generos LIMIT 1")
                gen = cur.fetchone()

            if payload.release_date:
                cur.execute("""
                    UPDATE videojuegos
                    SET titulo = %s, id_genero = %s, desarrollador = %s, precio = %s,
                        descuento_porcentaje = %s, calificacion_promedio = %s, modo_juego = %s,
                        fecha_lanzamiento = %s
                    WHERE id_juego = %s
                """, (
                    payload.title, gen["id_genero"], payload.developer, payload.price,
                    payload.discount, payload.rating, payload.game_mode, payload.release_date, game_id,
                ))
            else:
                cur.execute("""
                    UPDATE videojuegos
                    SET titulo = %s, id_genero = %s, desarrollador = %s, precio = %s,
                        descuento_porcentaje = %s, calificacion_promedio = %s, modo_juego = %s
                    WHERE id_juego = %s
                """, (
                    payload.title, gen["id_genero"], payload.developer, payload.price,
                    payload.discount, payload.rating, payload.game_mode, game_id,
                ))

            cur.execute("SELECT fecha_lanzamiento AS f FROM videojuegos WHERE id_juego = %s", (game_id,))
            row = cur.fetchone()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    data = payload.model_dump()
    data["release_date"] = str(row["f"])[:10] if row and row["f"] else datetime.now().strftime("%Y-%m-%d")
    return {"id": game_id, **data}


@app.delete("/api/games/{game_id}", status_code=204)
def delete_game(game_id: int):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM videojuegos WHERE id_juego = %s", (game_id,))
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="No se puede eliminar: el videojuego tiene compras asociadas.")
    conn.close()
    return None


# -------------------- CRUD: USUARIOS (/api/users) --------------------
@app.get("/api/users")
def list_users():
    conn = get_connection()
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
        rows = cur.fetchall()
    conn.close()
    return rows


@app.post("/api/users", status_code=201)
def create_user(payload: UserIn):
    ahora = datetime.now()
    fecha_db = f"{payload.created_at} 12:00:00" if payload.created_at else ahora.strftime("%Y-%m-%d %H:%M:%S")
    fecha_vista = payload.created_at or ahora.strftime("%Y-%m-%d")
    hashed_pw = hash_password(payload.password)

    conn = get_connection()
    try:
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
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    data = payload.model_dump()
    data["created_at"] = fecha_vista
    return {"id": new_id, **data}


@app.put("/api/users/{user_id}")
def update_user(user_id: int, payload: UserIn):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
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
            cur.execute("SELECT fecha_registro AS f FROM usuarios WHERE id_usuario = %s", (user_id,))
            row = cur.fetchone()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    data = payload.model_dump()
    data["created_at"] = str(row["f"])[:10] if row and row["f"] else datetime.now().strftime("%Y-%m-%d")
    return {"id": user_id, **data}


@app.delete("/api/users/{user_id}", status_code=204)
def delete_user(user_id: int):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM usuarios WHERE id_usuario = %s", (user_id,))
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="No se puede eliminar: el usuario tiene compras registradas.")
    conn.close()
    return None


# -------------------- CRUD: COMPRAS (/api/purchases) --------------------
@app.get("/api/purchases")
def list_purchases():
    conn = get_connection()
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
        rows = cur.fetchall()
    conn.close()
    return rows


@app.post("/api/purchases", status_code=201)
def create_purchase(payload: PurchaseIn):
    ahora = datetime.now()
    fecha_db = f"{payload.date} 12:00:00" if payload.date else ahora.strftime("%Y-%m-%d %H:%M:%S")
    fecha_vista = payload.date or ahora.strftime("%Y-%m-%d")
    conn = get_connection()
    try:
        uid = extraer_id(payload.user_id)
        gid = extraer_id(payload.game_id)
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO compras (id_usuario, fecha_compra, metodo_pago, total_pagado)
                VALUES (%s, %s, %s, %s)
            """, (uid, fecha_db, payload.payment_method, payload.price))
            id_compra = cur.lastrowid

            cur.execute("""
                INSERT INTO detalle_compras (id_compra, id_juego, precio_unitario)
                VALUES (%s, %s, %s)
            """, (id_compra, gid, payload.price))
            new_id = cur.lastrowid

            cur.execute("SELECT nombre_usuario FROM usuarios WHERE id_usuario = %s", (uid,))
            u_row = cur.fetchone()
            cur.execute("SELECT titulo FROM videojuegos WHERE id_juego = %s", (gid,))
            g_row = cur.fetchone()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    data = payload.model_dump()
    data["user_id"] = f"{uid} - {u_row['nombre_usuario']}" if u_row else str(uid)
    data["game_id"] = f"{gid} - {g_row['titulo']}" if g_row else str(gid)
    data["date"] = fecha_vista
    return {"id": new_id, **data}


@app.put("/api/purchases/{detail_id}")
def update_purchase(detail_id: int, payload: PurchaseIn):
    conn = get_connection()
    try:
        uid = extraer_id(payload.user_id)
        gid = extraer_id(payload.game_id)
        with conn.cursor() as cur:
            cur.execute("SELECT id_compra FROM detalle_compras WHERE id_detalle = %s", (detail_id,))
            row = cur.fetchone()
            fecha_vista = datetime.now().strftime("%Y-%m-%d")
            if row:
                cur.execute("""
                    UPDATE detalle_compras SET id_juego = %s, precio_unitario = %s WHERE id_detalle = %s
                """, (gid, payload.price, detail_id))
                cur.execute("""
                    UPDATE compras
                    SET id_usuario = %s, metodo_pago = %s, total_pagado = %s
                    WHERE id_compra = %s
                """, (uid, payload.payment_method, payload.price, row["id_compra"]))
                cur.execute("SELECT fecha_compra AS f FROM compras WHERE id_compra = %s", (row["id_compra"],))
                f_row = cur.fetchone()
                if f_row and f_row["f"]:
                    fecha_vista = str(f_row["f"])[:10]

            cur.execute("SELECT nombre_usuario FROM usuarios WHERE id_usuario = %s", (uid,))
            u_row = cur.fetchone()
            cur.execute("SELECT titulo FROM videojuegos WHERE id_juego = %s", (gid,))
            g_row = cur.fetchone()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    data = payload.model_dump()
    data["user_id"] = f"{uid} - {u_row['nombre_usuario']}" if u_row else str(uid)
    data["game_id"] = f"{gid} - {g_row['titulo']}" if g_row else str(gid)
    data["date"] = fecha_vista
    return {"id": detail_id, **data}


@app.delete("/api/purchases/{detail_id}", status_code=204)
def delete_purchase(detail_id: int):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM detalle_compras WHERE id_detalle = %s", (detail_id,))
    conn.close()
    return None


# -------------------- CRUD: GÉNEROS (/api/genres) --------------------
@app.get("/api/genres")
def list_genres():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id_genero AS id, nombre_genero AS name, descripcion AS description
            FROM generos
            ORDER BY id_genero ASC
        """)
        rows = cur.fetchall()
    conn.close()
    return rows


@app.post("/api/genres", status_code=201)
def create_genre(payload: GenreIn):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO generos (nombre_genero, descripcion) VALUES (%s, %s)",
                (payload.name, payload.description),
            )
            new_id = cur.lastrowid
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    return {"id": new_id, **payload.model_dump()}


@app.put("/api/genres/{genre_id}")
def update_genre(genre_id: int, payload: GenreIn):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE generos SET nombre_genero = %s, descripcion = %s WHERE id_genero = %s",
                (payload.name, payload.description, genre_id),
            )
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=traducir_error_mysql(e))
    conn.close()
    return {"id": genre_id, **payload.model_dump()}


@app.delete("/api/genres/{genre_id}", status_code=204)
def delete_genre(genre_id: int):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM generos WHERE id_genero = %s", (genre_id,))
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="No se puede eliminar un género con videojuegos asignados.")
    conn.close()
    return None


# -------------------- OPCIONES AUTOCOMPLETADO --------------------
@app.get("/api/options/users")
def get_user_options():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT id_usuario AS id, nombre_usuario AS name, email FROM usuarios ORDER BY nombre_usuario ASC")
        rows = cur.fetchall()
    conn.close()
    return rows


@app.get("/api/options/games")
def get_game_options():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT id_juego AS id, titulo AS title, CAST(precio AS DOUBLE) AS price FROM videojuegos ORDER BY titulo ASC")
        rows = cur.fetchall()
    conn.close()
    return rows


# -------------------- TIENDA Y DASHBOARD --------------------
@app.get("/api/recommendations")
def get_recommendations():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("""
            SELECT 
                v.id_juego AS id,
                v.titulo AS title,
                g.nombre_genero AS genre,
                CAST(v.precio AS DOUBLE) AS price,
                v.calificacion_promedio
            FROM videojuegos v
            INNER JOIN generos g ON v.id_genero = g.id_genero
            ORDER BY v.calificacion_promedio DESC
            LIMIT 6
        """)
        top = cur.fetchall()
    conn.close()

    return {
        "reasons": ["Catálogo activo de MJ GameStore"],
        "items": [
            {
                "id": r["id"],
                "title": r["title"],
                "genre": r["genre"],
                "price": r["price"],
                "match": int(r["calificacion_promedio"] * 19),
            }
            for r in top
        ],
    }


@app.get("/api/dashboard")
def get_dashboard(genre: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None):
    return {}