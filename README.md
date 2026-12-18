# 🎄 Amigo secreto navideño (versión sin servidor pesado)

Servidor mínimo en **Python stdlib** (sin Flask, sin dependencias) + SQLite.
Nació para el intercambio de 8 personas: Dora, Eddar, Edelberto, Katherine,
Manuela, Jorge, Daniel y Fernanda.

## Idea

Cada persona **no ve quién le toca a nadie**. Solo anota su propio par
(*yo soy X* → *me tocó Y*). El servidor valida que el par pertenezca a una
permutación válida y el panel de admin — solo con clave — devuelve **el descarte**:
a quién le toca a Daniel. Los pares de los demás **nunca se envían al navegador**.

## Rutas

| Ruta | Quién | Qué hace |
|---|---|---|
| `GET /` | todos | formulario: ¿quién eres? / ¿a quién le regalas? |
| `POST /asignar` | todos | valida y guarda el par (303 → `/listo`) |
| `GET /listo?y=Nombre` | todos | "¡Anotado!" + contador de respuestas (solo número) |
| `GET /admin?k=CLAVE` | solo Daniel | descarte + quién falta por responder |
| `GET /reiniciar?k=CLAVE` | solo Daniel | borra todo y empieza otra ronda |
| `GET /salud` | healthcheck | `ok` |

## Validaciones del servidor (anti-trampa)

1. Ambos nombres deben estar en la lista (no se aceptan nombres escritos a mano).
2. Nadie se regala a sí mismo.
3. Una persona = un par (si ya respondió, no puede cambiarlo por su cuenta).
4. Nadie puede ser el regalado de dos personas (si alguien ya dijo que le tocó X,
   X está tomado). Esto es lo que hace posible el descarte.

## Cómo corre localmente

```bash
DB_PATH=/tmp/amigo.db ADMIN_KEY=miclave PORT=8080 python3 app.py
```

Variables de entorno:

- `NOMBRES` — lista separada por comas (por defecto los 8).
- `ADMIN_KEY` — clave del panel `/admin`. **Obligatoria en producción.**
- `MI_NOMBRE` — a quién se le aplica el descarte (por defecto `Daniel`).
- `DB_PATH` — ruta del SQLite (en el contenedor: `/data/amigo.db`).
- `PORT` — puerto interno (por defecto `8080`).

## Docker

```bash
docker build -t amigo-secreto .
docker run -p 8080:8080 -e ADMIN_KEY=miclave -v amigo-data:/data amigo-secreto
```

## Despliegue

Pensado para Coolify en el VPS: build pack **Dockerfile**, puerto interno **8080**,
dominio `intercambio.danielrojaslab.com`, y un volumen persistente en `/data`
para que las respuestas sobrevivan a un redeploy.
