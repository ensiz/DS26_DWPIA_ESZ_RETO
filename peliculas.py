
import json
import re
from html import escape
from urllib.parse import quote

import pandas as pd
import streamlit as st
from google.cloud import firestore
from google.oauth2 import service_account
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# ====================================
# VARIABLES DE SESIÓN
# ====================================

if "allFilms" not in st.session_state:
    st.session_state.allFilms = False

if "actualizar_peliculas" not in st.session_state:
    st.session_state.actualizar_peliculas = False

if "mensaje" not in st.session_state:
    st.session_state.mensaje = ""

# ====================================
# FUNCIONES DE BÚSQUEDA
# ====================================

# Función para buscar peliculas por nombre (titulo)
def loadByMovie(name):

    dfMovies = loadMovies()

    resultado = dfMovies[
        dfMovies["name"].str.contains(
            name,
            case=False,
            na=False,
            regex=False
        )
    ]

    return resultado

# Función para buscar peliculas por director
def loadByDirector(director):

    dfMovies = loadMovies()

    resultado = dfMovies[
        dfMovies["director"] == director
    ]

    return resultado

# ====================================
# CARGAR PELÍCULAS CON CACHÉ
# ====================================

#@st.cache_resource
#def conectarFirebase():
#    return firestore.Client.from_service_account_json("keys.json")

#db = conectarFirebase()

key_dict = json.loads(st.secrets["textkey"])

creds = service_account.Credentials.from_service_account_info(
    key_dict
)

db = firestore.Client(
    credentials=creds,
    project=key_dict["project_id"]
)

st.write("Proyecto Firebase:", db.project)
st.write("Cuenta de servicio:", key_dict["client_email"])
st.write("Base de datos:", db._database)

# Referencia a la colección
dbMovies = db.collection("movies")
dbVisitas = db.collection("visitas")

@st.cache_data(ttl=300)
def loadMovies():
    movies_ref = dbMovies.stream()
    movies = [movie.to_dict() for movie in movies_ref]
    return pd.DataFrame(movies)
dfMovies = loadMovies()

# Obtener listado de directores únicos del dataframe
directores = sorted(
    dfMovies["director"].dropna().unique().tolist()
)

# Función para desmarcar el checkbox
def desmarcar_checkbox():
    st.session_state.allFilms = False

# ====================================
# APLICACIÓN
# ====================================

# Se coloca el titulo de la app
st.header("Blockbuster app")
st.subheader("Catálogo de películas")

# Se coloca un componente checkbox en el sidebar del dashboard que permita visualizar 
# todos los filmes recuperados de la colección movies


# ====================================
# MOSTRAR TODAS LAS PELICULAS
# ====================================

# Verificar si se agregó una película
if st.session_state.actualizar_peliculas:

    # Activar checkbox antes de crearlo
    st.session_state.allFilms = True

    # Restablecer indicador
    st.session_state.actualizar_peliculas = False


# Crear checkbox
allFilms = st.sidebar.checkbox(
    "Mostrar todos los filmes",
    key="allFilms"
)


# Mostrar mensaje de confirmación
if st.session_state.mensaje:

    st.sidebar.success(st.session_state.mensaje)

    st.session_state.mensaje = ""




# Mostrar catálogo completo
if allFilms:

    dfMovies = loadMovies()

    st.subheader("Listado completo de películas")

    st.success(f"Total de películas: {len(dfMovies)}")

    st.dataframe(
        dfMovies,
        column_config={
            "name": "Película",
            "company": "Compañía",
            "director": "Director",
            "genere": "Género"
        },
        width="stretch",
        hide_index=True
    )

# ====================================
# BUSCAR PELICULAS POR TITULO
# ====================================

st.sidebar.subheader("Buscar película por título")

# Componente de texto
nameSearch = st.sidebar.text_input(
    "Título de la película:",
    placeholder="Escribe el nombre de la película"
)

# Botón de comando
btnBuscarMovie = st.sidebar.button(
    "Buscar",
    on_click=desmarcar_checkbox
)

# ====================================
# BUSCAR PELICULAS POR DIRECTOR
# ====================================

st.sidebar.subheader("Buscar peliculas por director")

# Selectbox
directorSearch = st.sidebar.selectbox(
    "Seleccionar Director",
    directores
)

# Botón de búsqueda
btnBuscarDirector = st.sidebar.button(
    "Filtrar por director",
    on_click=desmarcar_checkbox
)

# Ejecutar búsqueda
if btnBuscarDirector:

    dfDirector = loadByDirector(directorSearch)

    if dfDirector.empty:

        st.warning("No se encontraron películas.")

    else:

        # Mostrar total de películas
        st.success(
            f"Se encontraron {len(dfDirector)} películas "
            f"del director {directorSearch}"
        )

        # Mostrar DataFrame
        st.dataframe(
            dfDirector,
            column_config={
                "name": "Película",
                "company": "Compañía",
                "director": "Director",
                "genere": "Género"
            },
            width='stretch',
            hide_index=True
        )

# ====================================
# AGREGAR PELÍCULA
# ====================================

st.sidebar.subheader("Agregar película")

name = st.sidebar.text_input("Película")
company = st.sidebar.text_input("Compañía")
director = st.sidebar.text_input("Director")
genere = st.sidebar.text_input("Género")

submit = st.sidebar.button("Agregar película")


if submit:

    if name.strip() and company.strip() and director.strip() and genere.strip():

        # Referencia a Firestore
        doc_ref = dbMovies.document(name.strip())

        if doc_ref.get().exists:

            st.sidebar.warning("La película ya existe.")

        else:

            # Guardar película
            doc_ref.set({
                "name": name.strip(),
                "company": company.strip(),
                "director": director.strip(),
                "genere": genere.strip()
            })

            # Limpiar caché
            loadMovies.clear()

            # Indicar que debe actualizarse el catálogo
            st.session_state.actualizar_peliculas = True

            # Mensaje de confirmación
            st.session_state.mensaje = "Película agregada correctamente"

            # Reiniciar aplicación
            st.rerun()

    else:

        st.sidebar.warning("Completa todos los campos")

# ====================================
# REGISTRAR VISITA Y COMENTARIO
# ====================================

st.sidebar.divider()
st.sidebar.subheader("Registro de visitantes")

with st.sidebar.form(
    "form_registro_visita",
    clear_on_submit=True
):
    email_visita = st.text_input(
        "Email",
        placeholder="correo@ejemplo.com"
    )

    comentario_visita = st.text_area(
        "Comentario",
        placeholder="Escribe tu comentario",
        max_chars=2000
    )

    registrar_visita = st.form_submit_button(
        "Registrar visita"
    )

if registrar_visita:

    email_limpio = email_visita.strip()
    comentario_limpio = comentario_visita.strip()

    patron_email = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"

    if not email_limpio or not comentario_limpio:

        st.sidebar.warning(
            "Completa el email y el comentario."
        )

    elif not re.fullmatch(patron_email, email_limpio):

        st.sidebar.warning(
            "Ingresa un email válido."
        )

    else:
        consulta = text("""
            INSERT INTO people (
                email,
                comment 
            )
            VALUES (
                :email,
                :comentario
            )
        """)
        parametros = {
                    "email": email_limpio,
                    "comentario": comentario_limpio
                }
        
        try:
            conn = st.connection("postgresql", type="sql")
            with conn.connect() as conexion, conexion.begin():
                conexion.execute(consulta, parametros)
            
            st.sidebar.success(
                "¡Visita registrada correctamente!"
            )

        except Exception as esql:
            st.sidebar.error(
                "No se pudo registrar la visita."
            )

            with st.expander("Detalles del error SQL"):

                st.subheader("Consulta SQL enviada")
                st.code(
                    str(consulta),
                    language="sql"
                )

                st.subheader("Parámetros enviados")
                st.json({
                    "email": parametros["email"],
                    "comentario": parametros["comentario"]
                })

                st.subheader("Error de PostgreSQL")
                st.code(
                    str(esql),  
                    language="text"
                )

# ====================================
# CONSULTAR COMENTARIOS DE VISITANTES
# ====================================

# Inicializar estado
if "mostrar_visitas" not in st.session_state:
    st.session_state.mostrar_visitas = False

# Botón para mostrar u ocultar visitas
if st.sidebar.button("Ver visitas"):
    st.session_state.mostrar_visitas = (
        not st.session_state.mostrar_visitas
    )

# Mostrar comentarios
if st.session_state.mostrar_visitas:

    try:
        consulta = text("""
            SELECT
                email,
                comment
            FROM people
        """)

        conn = st.connection("postgresql", type="sql")
        with conn.connect() as conexion:
            registros = conexion.execute(
                consulta
            ).mappings().all()

        if registros:

            # Generar numeración consecutiva
            for numero, registro in enumerate(registros, start=1):
                comentario = escape(
                    str(registro["comment"] or "")
                )

                email = str(
                    registro["email"] or ""
                ).strip()
                
                st.sidebar.write(f"{numero}.- {comentario}")

                st.sidebar.markdown(
                    f":blue[<u>{email}</u>]",
                    unsafe_allow_html=True
                )

                st.sidebar.write("")
        else:
            st.sidebar.info(
                "No hay comentarios registrados."
            )

    except Exception as e:

        st.sidebar.error(
            "No se pudieron consultar las visitas."
        )

        with st.sidebar.expander("Detalles del error"):
            st.code(str(consulta), language="sql")
            st.error(str(e))

# ====================================
# RESULTADOS BÚSQUEDA POR TÍTULO
# ====================================

if btnBuscarMovie:

    if nameSearch.strip() == "":

        st.sidebar.warning("Ingrese el título de una película.")

    else:

        dfResultado = loadByMovie(nameSearch)

        if dfResultado.empty:

            st.warning("Película no encontrada.")

        else:

            st.success(
                f"Se encontraron {len(dfResultado)} películas."
            )

            st.dataframe(
                dfResultado,
                column_config={
                    "name": "Película",
                    "company": "Compañía",
                    "director": "Director",
                    "genere": "Género"
                },
                width="stretch",
                hide_index=True
            )

