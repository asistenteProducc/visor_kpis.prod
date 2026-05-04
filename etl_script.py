import pandas as pd
import re

class ProduccionETL:
    def __init__(self, sheet_id, gid):
        self.url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"

    def _limpiar_numero(self, valor):
        """Conversión acorazada: extrae el número sin importar si viene sucio."""
        if pd.isna(valor) or str(valor).strip() == "": return 0.0
        s = str(valor).replace(',', '.').strip()
        try:
            num_match = re.search(r"[-+]?\d*\.\d+|\d+", s)
            return float(num_match.group()) if num_match else 0.0
        except:
            return 0.0

    def _extraer_detalles_con_esteroides(self, df, columna_origen):
        """
        MOTOR CORREGIDO:
        Extrae mermas/ocurrencias individuales con contexto operativo, 
        sin duplicar totales de peso o cantidad.
        """
        datos = []
        for _, fila in df.iterrows():
            texto_crudo = str(fila.get(columna_origen, ""))
            if not texto_crudo or texto_crudo.lower() == "nan": continue

            # 1. Separamos por las categorías principales (;)
            bloques_cat = [b.strip() for b in texto_crudo.split(';') if b.strip()]

            for bloque in bloques_cat:
                if ':' not in bloque: continue

                categoria, contenido = bloque.split(':', 1)
                categoria = categoria.strip()

                # 2. Extracción de Subcategoría y Valor
                hallazgos = re.findall(r'([^_]+)_([\d,.]+)', contenido)

                for subcat_cruda, valor_crudo in hallazgos:
                    subcat_limpia = subcat_cruda.strip(" ,-")
                    if not subcat_limpia: continue 

                    # 3. Construcción del registro (Sin 'Cantidad' ni 'Merma Total' para evitar duplicados)
                    datos.append({
                        'ID_Registro': fila['ID_Registro'],
                        'Fecha Registro': fila.get('Fecha Registro'),
                        'Número OP': fila.get('Número OP', 'N/A'),
                        'Operador': fila.get('Operador', 'N/A'),
                        'Máquina': fila.get('Máquina', 'N/A'),
                        'Producto': fila.get('Producto', 'N/A'),
                        'Materia Prima': fila.get('Materia Prima', 'N/A'),
                        'Área': fila.get('Área', 'N/A'),
                        'Hora Inicio': fila.get('Hora Inicio', 'N/A'),
                        'Hora Fin': fila.get('Hora Fin', 'N/A'),
                        'Categoría': categoria,
                        'Subcategoría': subcat_limpia,
                        'Valor': self._limpiar_numero(valor_crudo),
                        'Comentarios': fila.get('Comentarios', '')  # Comentarios al final
                    })

        return pd.DataFrame(datos)

    def ejecutar_pipeline(self):
        # 1. Ingesta
        df_raw = pd.read_csv(self.url)

        # 2. Limpieza Base y Filtros de Negocio
        df = df_raw.dropna(how='all').copy()
        if 'Acción' in df.columns:
            df = df[df['Acción'].astype(str).str.lower().str.strip() == 'salida'].copy()

        # 3. Generación de Llave Primaria
        df.insert(0, 'ID_Registro', range(1, len(df) + 1))

        # 4. Formateo de Tabla Madre (Se mantiene intacta)
        df['Cantidad'] = df['Cantidad'].apply(self._limpiar_numero)
        df['Merma Total (Kg)'] = df['Merma Total (Kg)'].apply(self._limpiar_numero)
        df['Fecha Registro'] = pd.to_datetime(df['Fecha Registro'], errors='coerce').dt.date

        columnas_madre = [
            'ID_Registro', 'Timestamp', 'Acción', 'Fecha Registro', 'Número OP', 
            'Cliente', 'Producto', 'Materia Prima', 'Área', 'Operador', 'Máquina', 
            'Cantidad', 'Merma Total (Kg)', 'Hora Inicio', 'Hora Fin', 'Comentarios'
        ]
        
        cols_existentes = [c for c in columnas_madre if c in df.columns]
        df_main = df[cols_existentes].copy()

        # 5. Generación de Tablas Hijas corregidas
        df_mermas = self._extraer_detalles_con_esteroides(df, 'Mermas Detalladas')
        df_ocurrencias = self._extraer_detalles_con_esteroides(df, 'Ocurrencias Detalladas')

        return df_main, df_mermas, df_ocurrencias