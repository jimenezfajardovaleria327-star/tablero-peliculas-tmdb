from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st


API_URL = "https://api.themoviedb.org/3/discover/movie"
GENRES = {
	28: "Acción",
	12: "Aventura",
	16: "Animación",
	35: "Comedia",
	80: "Crimen",
	18: "Drama",
	27: "Terror",
	878: "Ciencia ficción",
}
GRAY = "#B9C3D1"
BLUE = "#1C4C9A"
COLORS = ["#E69F00", "#56B4E9", "#009E73", "#0072B2"]
MIN_RECORDS = 200
MAX_PAGES_PER_GENRE = 5

st.set_page_config(page_title="Películas | TMDB", page_icon="🎬", layout="wide")
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})


class DataError(Exception):
	"""Error de configuración o estructura de datos que se puede explicar al usuario."""


@st.cache_data(ttl=21600, show_spinner=False)
def cargar_peliculas() -> pd.DataFrame:
	try:
		token = st.secrets["mi_token"]
	except Exception as error:
		raise DataError(
			"Falta la llave `mi_token`. Agrégala en `.streamlit/secrets.toml` "
			"para ejecutar localmente o en Secrets de Streamlit Cloud."
		) from error

	if not isinstance(token, str) or not token.strip():
		raise DataError("La llave `mi_token` está vacía. Revisa la configuración de Secrets.")

	session = requests.Session()
	session.headers.update({
		"accept": "application/json",
		"Authorization": f"Bearer {token.strip()}",
	})
	rows = []
	seen = set()

	try:
		for page in range(1, MAX_PAGES_PER_GENRE + 1):
			for genre_id, genre_name in GENRES.items():
				response = session.get(
					API_URL,
					params={
						"language": "es-MX",
						"page": page,
						"sort_by": "popularity.desc",
						"include_adult": "false",
						"include_video": "false",
						"primary_release_date.gte": "1980-01-01",
						"with_genres": genre_id,
					},
					timeout=25,
				)
				if response.status_code == 401:
					raise DataError("TMDB rechazó la llave (HTTP 401). Revócala si fue expuesta y genera otra.")
				if response.status_code == 429:
					raise DataError("TMDB limitó las consultas (HTTP 429). Espera unos minutos e inténtalo de nuevo.")
				response.raise_for_status()
				if "json" not in response.headers.get("Content-Type", "").lower():
					raise DataError("TMDB respondió con un formato distinto de JSON.")
				payload = response.json()
				results = payload.get("results") if isinstance(payload, dict) else None
				if not isinstance(results, list):
					raise DataError("La respuesta de TMDB no contiene la lista esperada de películas.")

				for movie in results:
					if not isinstance(movie, dict):
						continue
					movie_id = movie.get("id")
					key = (movie_id, genre_id)
					if movie_id is None or key in seen:
						continue
					seen.add(key)
					rows.append({
						"id": movie_id,
						"titulo": movie.get("title"),
						"genero": genre_name,
						"popularidad": movie.get("popularity"),
						"calificacion": movie.get("vote_average"),
						"votos": movie.get("vote_count"),
						"estreno": movie.get("release_date"),
					})

				frame = pd.DataFrame(rows)
				if not frame.empty:
					for column in ("popularidad", "calificacion", "votos"):
						frame[column] = pd.to_numeric(frame[column], errors="coerce")
					frame["estreno"] = pd.to_datetime(frame["estreno"], errors="coerce")
					frame = frame.dropna(subset=[
						"titulo", "popularidad", "calificacion", "votos", "estreno", "genero",
					])
					frame = frame[
						(frame["calificacion"] > 0)
						& (frame["votos"] > 0)
						& (frame["popularidad"] >= 0)
					].copy()
					if frame["id"].nunique() >= MIN_RECORDS and frame["genero"].nunique() >= 3:
						frame["anio"] = frame["estreno"].dt.year
						return frame.reset_index(drop=True)
	except DataError:
		raise
	except requests.RequestException as error:
		raise DataError(f"No se pudo consultar TMDB: {error}") from error
	except (ValueError, TypeError) as error:
		raise DataError(f"TMDB devolvió datos que no se pudieron interpretar: {error}") from error

	raise DataError(
		f"TMDB no entregó {MIN_RECORDS} registros válidos en los géneros consultados. "
		"Intenta más tarde; la app necesita al menos 200 para este análisis."
	)


st.title("Películas: popularidad y valoración")
st.caption("Fuente: TMDB API · Muestra de películas estrenadas desde 1980")

try:
	with st.spinner("Consultando y limpiando películas de TMDB..."):
		peliculas = cargar_peliculas()
except DataError as error:
	st.error(str(error))
	st.stop()

min_date = peliculas["estreno"].min().date()
max_date = peliculas["estreno"].max().date()
all_genres = sorted(peliculas["genero"].unique())

with st.sidebar:
	st.header("Filtros")
	selected_genres = st.multiselect("Géneros", all_genres, default=all_genres)
	date_range = st.date_input(
		"Fecha de estreno",
		value=(min_date, max_date),
		min_value=min_date,
		max_value=max_date,
	)
	st.caption("La consulta a TMDB se conserva en caché durante 6 horas.")

if not selected_genres:
	st.info("Selecciona al menos un género para ver el tablero.")
	st.stop()
if not isinstance(date_range, tuple) or len(date_range) != 2:
	st.info("Selecciona una fecha inicial y una final.")
	st.stop()
start_date, end_date = date_range
if start_date > end_date:
	st.error("La fecha inicial debe ser anterior o igual a la fecha final.")
	st.stop()

filtered = peliculas[
	peliculas["genero"].isin(selected_genres)
	& peliculas["estreno"].dt.date.between(start_date, end_date)
].copy()
if filtered.empty:
	st.warning("No hay películas para esos géneros y fechas. Amplía el rango o cambia la selección.")
	st.stop()

unique_movies = filtered.drop_duplicates("id")
first, second, third = st.columns(3)
first.metric("Películas en la selección", f"{unique_movies['id'].nunique():,}")
second.metric("Calificación promedio", f"{unique_movies['calificacion'].mean():.1f} / 10")
third.metric("Popularidad mediana", f"{unique_movies['popularidad'].median():.1f} puntos")

left, right = st.columns(2)
with left:
	ratings = unique_movies["calificacion"]
	median_rating = ratings.median()
	fig, ax = plt.subplots(figsize=(7, 4))
	ax.hist(ratings, bins=16, color=GRAY, edgecolor="white")
	ax.axvline(median_rating, color=BLUE, linewidth=2, label=f"Mediana: {median_rating:.1f}/10")
	ax.set_title(f"La mitad de las películas supera {median_rating:.1f}/10")
	ax.set_xlabel("Calificación TMDB (puntos de 0 a 10)")
	ax.set_ylabel("Películas (conteo)")
	ax.legend(frameon=False)
	st.pyplot(fig, use_container_width=True)
	plt.close(fig)

with right:
	by_genre = filtered.groupby("genero")["calificacion"].mean().sort_values()
	best_genre = by_genre.idxmax()
	best_rating = by_genre.max()
	fig, ax = plt.subplots(figsize=(7, 4))
	ax.barh(
		by_genre.index,
		by_genre.values,
		color=[BLUE if genre == best_genre else GRAY for genre in by_genre.index],
	)
	ax.set_xlim(0, 10)
	ax.set_title(f"{best_genre} lidera con {best_rating:.1f}/10")
	ax.set_xlabel("Calificación promedio (puntos de 0 a 10)")
	ax.set_ylabel("Género")
	st.pyplot(fig, use_container_width=True)
	plt.close(fig)

left, right = st.columns(2)
with left:
	relation = unique_movies[["popularidad", "votos"]]
	rho = relation.corr(method="spearman").iloc[0, 1]
	association = "no concluyente" if pd.isna(rho) else (
		f"positiva (rho={rho:.2f})" if rho >= 0 else f"negativa (rho={rho:.2f})"
	)
	fig, ax = plt.subplots(figsize=(7, 4))
	ax.scatter(
		unique_movies["popularidad"], unique_movies["votos"],
		color=BLUE, alpha=0.55, s=24, edgecolors="none",
	)
	ax.set_title(f"Popularidad y votos muestran una relación {association}")
	ax.set_xlabel("Popularidad TMDB (índice, sin unidad física)")
	ax.set_ylabel("Votos recibidos (conteo)")
	st.pyplot(fig, use_container_width=True)
	plt.close(fig)

with right:
	yearly = unique_movies.groupby("anio")["calificacion"].mean().sort_index()
	change = yearly.iloc[-1] - yearly.iloc[0]
	direction = "sube" if change > 0.1 else "baja" if change < -0.1 else "se mantiene estable"
	fig, ax = plt.subplots(figsize=(7, 4))
	ax.plot(yearly.index, yearly.values, color=BLUE, marker="o", markersize=3, linewidth=2)
	ax.set_title(f"La calificación promedio {direction} ({change:+.2f} puntos)")
	ax.set_xlabel("Año de estreno (año)")
	ax.set_ylabel("Calificación promedio (puntos de 0 a 10)")
	ax.grid(axis="y", color=GRAY, alpha=0.55)
	st.pyplot(fig, use_container_width=True)
	plt.close(fig)

with st.expander("Ver datos de la selección"):
	st.dataframe(
		filtered[["titulo", "genero", "estreno", "calificacion", "votos", "popularidad"]]
		.sort_values("popularidad", ascending=False),
		use_container_width=True,
		hide_index=True,
	)

st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")
