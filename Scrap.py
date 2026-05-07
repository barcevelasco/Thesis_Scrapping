## INSTALAR en terminal: pip install streamlit requests beautifulsoup4 pandas
## streamlit run buscador_tesiuam.py

import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time

# Configuración de la página
st.set_page_config(
    page_title="Buscador TESIUNAM",
    page_icon="📚",
    layout="wide"
)

# Título de la aplicación
st.title("📚 Buscador de Tesis TESIUNAM")
st.markdown("### Búsqueda booleana en el repositorio de tesis de la UNAM")

# Sidebar para la búsqueda
st.sidebar.header("🔍 Configuración de búsqueda")

# Entrada de términos de búsqueda
st.sidebar.markdown("### Operadores booleanos:")
st.sidebar.markdown("- Use **AND** para combinar términos")
st.sidebar.markdown("- Use **OR** para alternativas")
st.sidebar.markdown("- Use **NOT** para excluir términos")
st.sidebar.markdown("- Use **\"frase exacta\"** para búsquedas literales")
st.sidebar.markdown("")
st.sidebar.markdown("**Ejemplos:**")
st.sidebar.markdown("- `sistema financiero AND Mexico AND China`")
st.sidebar.markdown("- `\"cambio climático\" AND Mexico`")
st.sidebar.markdown("- `economía AND (México OR Mexico) NOT agricultura`")

terminos_busqueda = st.sidebar.text_input(
    "Términos de búsqueda:",
    value='sistema financiero AND Mexico AND China',
    help="Use operadores booleanos para una búsqueda más precisa"
)

# Campos de búsqueda disponibles en Koha
st.sidebar.markdown("### Campo de búsqueda")
campo_busqueda = st.sidebar.selectbox(
    "Buscar en:",
    options=[
        ("Palabra clave", "kw"),
        ("Título", "ti"),
        ("Sustentante/Autor", "sustt"),
        ("Asesor", "asesor"),
        ("Tema", "su"),
        ("Modalidad", "modtit"),
        ("Facultad/Escuela", "escfac"),
        ("Grado/Carrera", "grado"),
        ("Año", "pubdate")
    ],
    format_func=lambda x: x[0],
    help="Seleccione el campo donde desea buscar"
)

# Rango de años
st.sidebar.markdown("### Rango de años")
col1, col2 = st.sidebar.columns(2)
with col1:
    año_inicio = st.number_input("Año inicio:", min_value=1900, max_value=2026, value=2015)
with col2:
    año_fin = st.number_input("Año fin:", min_value=1900, max_value=2026, value=2026)

# Límite de resultados
limite_resultados = st.sidebar.slider(
    "Límite de resultados por página:",
    min_value=10,
    max_value=100,
    value=20,
    step=10
)

# Botón de búsqueda
buscar = st.sidebar.button("🔍 Buscar tesis", type="primary", use_container_width=True)

# Función para construir la consulta Koha con operadores booleanos
def construir_consulta_koha(terminos, campo="kw"):
    """Convierte la consulta booleana del usuario al formato de Koha"""
    # Mantener los operadores booleanos tal cual
    # Koha soporta AND, OR, NOT directamente en la consulta
    consulta = f"{campo}:({terminos})"
    return consulta

# Función para realizar la búsqueda en Koha
def buscar_tesis_koha(terminos, campo, año_inicio, año_fin, limite):
    """Realiza la búsqueda en la plataforma Koha"""
    base_url = "https://tesiunam.dgb.unam.mx/cgi-bin/koha/opac-search.pl"
    
    # Construir consulta con operadores booleanos
    consulta = construir_consulta_koha(terminos, campo)
    
    # Parámetros de búsqueda
    params = {
        'q': consulta,
        'limit': f'pubdate:{año_inicio}-{año_fin}',
        'count': limite,
        'sort_by': 'pubdate_dt desc',
        'format': 'html'
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.8'
    }
    
    try:
        session = requests.Session()
        # Obtener la página de búsqueda con los parámetros
        response = session.get(base_url, params=params, headers=headers, timeout=30)
        
        if response.status_code == 200:
            return response.text, None
        else:
            return None, f"Error {response.status_code}: No se pudo acceder al repositorio"
            
    except requests.RequestException as e:
        return None, f"Error de conexión: {str(e)}"

# Función para extraer resultados del HTML de Koha
def extraer_resultados_koha(html_content):
    """Extrae información de tesis del HTML generado por Koha"""
    soup = BeautifulSoup(html_content, 'html.parser')
    resultados = []
    
    # Buscar los resultados en la tabla de resultados de búsqueda
    # Los resultados suelen estar en <div class="search_results"> o similar
    resultados_div = soup.find('div', class_='searchresults')
    
    if resultados_div:
        # Buscar cada ítem de resultado
        items = resultados_div.find_all('div', class_='row')
        
        for item in items:
            try:
                # Título y enlace
                titulo_tag = item.find('a', class_='title')
                if not titulo_tag:
                    continue
                
                titulo = titulo_tag.get_text(strip=True)
                enlace = titulo_tag.get('href', '')
                if enlace and not enlace.startswith('http'):
                    enlace = f"https://tesiunam.dgb.unam.mx{enlace}"
                
                # Autor/Sustentante
                autor = "No especificado"
                autor_p = item.find('span', class_='author')
                if autor_p:
                    autor_text = autor_p.get_text(strip=True)
                    autor = autor_text.replace('por', '').strip() if 'por' in autor_text else autor_text.strip()
                
                # Año de publicación
                año = "No especificado"
                año_span = item.find('span', class_='results_summary_pubdate')
                if año_span:
                    año_text = año_span.get_text(strip=True)
                    # Extraer año con regex
                    año_match = re.search(r'(19|20)\d{2}', año_text)
                    if año_match:
                        año = año_match.group(0)
                
                # Editorial/Institución
                editorial = "No especificada"
                editorial_span = item.find('span', class_='results_summary_publisher')
                if editorial_span:
                    editorial = editorial_span.get_text(strip=True)
                
                # Disponibilidad
                disponible = False
                disponibilidad_span = item.find('span', class_='results_summary_availability')
                if disponibilidad_span and 'Disponible' in disponibilidad_span.get_text():
                    disponible = True
                
                resultados.append({
                    'Título': titulo,
                    'Autor/Sustentante': autor,
                    'Año': año,
                    'Institución': editorial,
                    'Disponible': '✅ Sí' if disponible else '❓ Por consultar',
                    'Enlace': enlace
                })
                
            except Exception as e:
                continue
    
    # Si no encontramos resultados con ese método, intentar buscar tablas
    if not resultados:
        tablas = soup.find_all('table')
        for tabla in tablas:
            for fila in tabla.find_all('tr'):
                celdas = fila.find_all('td')
                if len(celdas) >= 3:
                    try:
                        titulo_tag = fila.find('a')
                        titulo = titulo_tag.get_text(strip=True) if titulo_tag else "Sin título"
                        enlace = titulo_tag.get('href', '') if titulo_tag else ''
                        if enlace and not enlace.startswith('http'):
                            enlace = f"https://tesiunam.dgb.unam.mx{enlace}"
                        
                        resultados.append({
                            'Título': titulo,
                            'Autor/Sustentante': celdas[1].get_text(strip=True) if len(celdas) > 1 else "No especificado",
                            'Año': celdas[2].get_text(strip=True) if len(celdas) > 2 else "No especificado",
                            'Institución': "No especificada",
                            'Disponible': '❓ Por consultar',
                            'Enlace': enlace
                        })
                    except Exception:
                        continue
    
    return resultados

# Función para obtener el conteo total de resultados
def obtener_conteo_total(html_content):
    """Extrae el número total de resultados encontrados"""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Buscar el texto que indica el número de resultados
    # Formato típico: "Se encontraron X resultados"
    resultados_texto = soup.find('span', class_='results_summary')
    if resultados_texto:
        texto = resultados_texto.get_text()
        numeros = re.findall(r'\d+', texto)
        if numeros:
            return int(numeros[0])
    
    # Otra forma común en Koha
    breadcrumb = soup.find('div', id='breadcrumbs')
    if breadcrumb:
        texto = breadcrumb.get_text()
        numeros = re.findall(r'\d+', texto)
        if numeros:
            return int(numeros[0])
    
    # Si no encuentra, estimar por número de resultados mostrados
    return None

# Área principal para mostrar resultados
if buscar:
    if not terminos_busqueda:
        st.error("❌ Por favor, ingrese términos de búsqueda")
    else:
        campo_seleccionado = campo_busqueda[1]  # Obtener el código del campo
        nombre_campo = campo_busqueda[0]
        
        with st.spinner(f"🔍 Buscando tesis con: '{terminos_busqueda}' en el campo '{nombre_campo}'..."):
            # Realizar la búsqueda
            html_resultado, error = buscar_tesis_koha(
                terminos_busqueda, 
                campo_seleccionado,
                año_inicio, 
                año_fin,
                limite_resultados
            )
            
            if error:
                st.error(error)
                st.info("💡 **Sugerencia:** Si el error persiste, intente:")
                st.info("- Simplificar los términos de búsqueda")
                st.info("- Usar 'Palabra clave' como campo de búsqueda")
                st.info("- Reducir el rango de años")
            else:
                # Extraer resultados
                resultados = extraer_resultados_koha(html_resultado)
                conteo_total = obtener_conteo_total(html_resultado)
                
                if resultados:
                    # Crear DataFrame
                    df = pd.DataFrame(resultados)
                    
                    # Mostrar estadísticas
                    if conteo_total:
                        st.success(f"✅ **Se encontraron {conteo_total} tesis** que coinciden con: '{terminos_busqueda}'")
                        st.info(f"📄 Mostrando {len(df)} de {conteo_total} resultados (página 1)")
                    else:
                        st.success(f"✅ Se encontraron {len(df)} tesis que coinciden con la búsqueda")
                    
                    # Mostrar resumen de la búsqueda
                    with st.expander("📊 Resumen de la búsqueda", expanded=False):
                        st.markdown(f"**Consulta realizada:** `{terminos_busqueda}`")
                        st.markdown(f"**Campo de búsqueda:** {nombre_campo}")
                        st.markdown(f"**Rango de años:** {año_inicio} - {año_fin}")
                    
                    # Filtros adicionales en la interfaz principal
                    st.markdown("### 🔎 Filtros adicionales sobre los resultados")
                    col_f1, col_f2, col_f3 = st.columns(3)
                    with col_f1:
                        filtro_autor = st.text_input("Filtrar por autor:", placeholder="Nombre del autor...")
                    with col_f2:
                        filtro_titulo = st.text_input("Filtrar por título:", placeholder="Palabras en el título...")
                    with col_f3:
                        filtro_año = st.text_input("Filtrar por año:", placeholder="Ej: 2020, 2021-2022...")
                    
                    # Aplicar filtros
                    df_filtrado = df.copy()
                    if filtro_autor:
                        df_filtrado = df_filtrado[df_filtrado['Autor/Sustentante'].str.contains(filtro_autor, case=False, na=False)]
                    if filtro_titulo:
                        df_filtrado = df_filtrado[df_filtrado['Título'].str.contains(filtro_titulo, case=False, na=False)]
                    if filtro_año:
                        if '-' in filtro_año:
                            año_min, año_max = filtro_año.split('-')
                            df_filtrado = df_filtrado[(df_filtrado['Año'] >= año_min) & (df_filtrado['Año'] <= año_max)]
                        else:
                            df_filtrado = df_filtrado[df_filtrado['Año'] == filtro_año]
                    
                    if len(df_filtrado) < len(df):
                        st.info(f"📌 Mostrando {len(df_filtrado)} de {len(df)} resultados después del filtro")
                    
                    # Mostrar resultados
                    if not df_filtrado.empty:
                        st.markdown("### 📖 Resultados de la búsqueda")
                        
                        for idx, row in df_filtrado.iterrows():
                            with st.container():
                                col1, col2 = st.columns([0.85, 0.15])
                                with col1:
                                    st.markdown(f"**📄 {row['Título']}**")
                                    st.markdown(f"*👤 Autor/Sustentante:* {row['Autor/Sustentante']}")
                                    st.markdown(f"*📅 Año:* {row['Año']}")
                                    if row['Institución'] != "No especificada":
                                        st.markdown(f"*🏛️ Institución:* {row['Institución'][:100]}...")
                                    st.markdown(f"*✅ Disponibilidad:* {row['Disponible']}")
                                with col2:
                                    if row['Enlace']:
                                        st.markdown(f"[🔗 Ver detalle]({row['Enlace']})")
                                    else:
                                        st.markdown("🔗 Sin enlace")
                                st.divider()
                        
                        # Opción de descarga
                        st.markdown("### 💾 Exportar resultados")
                        
                        # Preparar CSV
                        csv = df_filtrado.to_csv(index=False)
                        nombre_archivo = f"tesis_{terminos_busqueda.replace(' ', '_').replace('"', '')[:50]}.csv"
                        
                        st.download_button(
                            label="📥 Descargar resultados (CSV)",
                            data=csv,
                            file_name=nombre_archivo,
                            mime="text/csv"
                        )
                        
                        # Mostrar tabla resumen
                        with st.expander("📋 Ver tabla completa de resultados"):
                            st.dataframe(df_filtrado, use_container_width=True)
                            
                    else:
                        st.warning("⚠️ No hay resultados que coincidan con los filtros aplicados")
                else:
                    st.warning("🔍 No se encontraron resultados para esta búsqueda. Intente:")
                    st.markdown("- Usar términos más generales")
                    st.markdown("- Revisar la ortografía de las palabras")
                    st.markdown("- Probar con un sinónimo")
                    st.markdown("- Ampliar el rango de años")

# Información adicional en la barra lateral
st.sidebar.markdown("---")
st.sidebar.markdown("### ℹ️ Información")
st.sidebar.markdown("""
**Acerca de:**  
Esta aplicación busca tesis en el repositorio TESIUNAM de la UNAM, que utiliza la plataforma Koha.

**Búsqueda booleana:**  
- **AND** : Todos los términos deben aparecer
- **OR** : Al menos un término debe aparecer  
- **NOT** : Excluye términos específicos
- **"frase"** : Búsqueda de frase exacta

**Ejemplos útiles:**
- `"sistema financiero" AND Mexico`
- `economía AND (Mexico OR China)`
- `cambio climático NOT agricultura`

**Notas:**  
- Los resultados pueden incluir tesis con acceso restringido
- La disponibilidad debe verificarse en el sitio
- Algunas tesis pueden no tener PDF disponible en línea
""")

# Footer
st.markdown("---")
st.markdown("*Desarrollado para la búsqueda de tesis en TESIUNAM - UNAM*")
st.markdown("*Plataforma: Koha - Sistema de Biblioteca Integrado*")
