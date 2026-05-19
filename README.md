# Pedí DeUna — MVP funcional

Este proyecto es una primera versión funcional de **Pedí DeUna**.

Incluye:

- Backend con FastAPI
- Base de datos SQLite
- App pública accesible para usar por QR
- Dashboard simple para administrar productos, categorías y frases rápidas
- Carrito
- Botón para escuchar pedido
- Botón para pedir la cuenta
- Botón para pedir ayuda
- Comunicación rápida con voz
- Datos demo cargados automáticamente

---

## Cómo instalar

Necesitás tener Python 3.10 o superior.

```bash
cd pedi_deuna_mvp
python -m venv venv
```

### En Windows

```bash
venv\Scripts\activate
```

### En Mac / Linux

```bash
source venv/bin/activate
```

Luego instalá dependencias:

```bash
pip install -r requirements.txt
```

---

## Cómo ejecutar

```bash
uvicorn app.main:app --reload
```

Abrí en el navegador:

```text
http://127.0.0.1:8000
```

---

## Links principales

App pública demo:

```text
http://127.0.0.1:8000/l/demo
```

Dashboard:

```text
http://127.0.0.1:8000/dashboard
```

API docs:

```text
http://127.0.0.1:8000/docs
```

---

## Importante

Este MVP no tiene login todavía. Está pensado para probar la lógica, la experiencia y la estructura del sistema.

Después se puede sumar:

- Login por local
- Roles
- Supabase o PostgreSQL
- QR por mesa
- Panel multi-sucursal
- Métricas
- Subida de imágenes
- Integración con pagos
- Hosting web


---

## Versión visual 2

Esta versión incluye una interfaz más parecida al mockup de referencia:

- Sidebar lateral
- Dashboard con métricas
- Tarjetas de pedidos
- Editor de producto
- Vista tipo app del cliente
- Carrito visual
- Comunicación rápida estilo chat
- Estética clara, moderna, con violeta y rojo DeUna


---

## Multi-restaurante

Esta versión permite varios locales, cada uno con su URL:

- http://127.0.0.1:8000/l/cafe-deuna
- http://127.0.0.1:8000/l/pizzeria-luna
- http://127.0.0.1:8000/l/restaurante-norte
- http://127.0.0.1:8000/l/demo

Lista de locales:

- http://127.0.0.1:8000/restaurantes

Dashboard por local:

- http://127.0.0.1:8000/dashboard/cafe-deuna
- http://127.0.0.1:8000/dashboard/pizzeria-luna
- http://127.0.0.1:8000/dashboard/restaurante-norte

Cada local tiene sus propias categorías, productos, frases rápidas, pedidos y solicitudes.


---

## Administración completa

URL principal:

```text
http://127.0.0.1:8000/admin
```

Desde administración podés:

- Crear restaurantes/locales.
- Editar nombre, descripción, tipo, estado y slug.
- Ver y copiar la URL pública de cada local.
- Administrar productos por local.
- Administrar categorías por local.
- Administrar frases rápidas de comunicación.
- Ver pedidos.
- Ver solicitudes de ayuda o cuenta.
- Abrir la vista cliente.
- Usar la URL de cada restaurante para generar un QR.

Ejemplos:

```text
http://127.0.0.1:8000/l/cafe-deuna
http://127.0.0.1:8000/l/pizzeria-luna
http://127.0.0.1:8000/l/restaurante-norte
```
