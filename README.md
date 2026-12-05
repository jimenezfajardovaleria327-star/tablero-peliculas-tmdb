# Tablero de películas con TMDB

Tablero de Streamlit que consume la API de TMDB con un token Bearer. Analiza popularidad, calificaciones, votos y fechas de estreno para ocho géneros. El tablero exige al menos 200 registros válidos, guarda la consulta en caché durante seis horas y ofrece filtros reales de género y fecha.

## Ejecutar localmente

1. Crea una cuenta en [TMDB](https://www.themoviedb.org/) y solicita el API Read Access Token desde la configuración de API.
2. Crea `.streamlit/secrets.toml` y agrega tu token, sin compartirlo:

   ```toml
   mi_token = "TU_TOKEN"
   ```

3. Instala dependencias e inicia la app:

   ```bash
   pip install -r requirements.txt
   streamlit run examen22.py
   ```

La plantilla pública está en `secrets.toml.ejemplo`. No subas el archivo real `.streamlit/secrets.toml` ni incluyas llaves en capturas. Si una llave ya se publicó, revócala y genera otra.

## Publicar

Sube a un repositorio público únicamente `examen22.py`, `requirements.txt`, `.gitignore`, `secrets.toml.ejemplo` y este README. En Streamlit Community Cloud crea una app desde ese repositorio y configura Secrets con la misma línea TOML del paso local. La llave no va en el código ni en Git.

Después de publicar, abre la liga `.streamlit.app` usando datos móviles y confirma que cargan las cuatro gráficas. La publicación y esa prueba requieren iniciar sesión en tus cuentas de GitHub y Streamlit; no se pueden completar desde este entorno.

## Reporte de entrega

El PDF debe tener máximo tres páginas e incluir una captura completa del tablero ya publicado. Para cada gráfica, anota la pregunta que responde y una lectura de dos o tres renglones basada en los resultados visibles. Las gráficas responden:

- Distribución: ¿cómo se reparten las calificaciones y dónde está la mediana?
- Comparación: ¿qué género tiene la calificación promedio más alta?
- Relación: ¿cómo se asocian popularidad y cantidad de votos? La correlación no implica causalidad.
- Evolución: ¿cómo cambia la calificación promedio según el año de estreno?

Cierra con un párrafo sobre la parte más difícil. No incluyas el token en la captura. La app muestra resultados vivos, por lo que las lecturas del reporte deben escribirse después de publicar y revisar el tablero.

This product uses the TMDB API but is not endorsed or certified by TMDB.