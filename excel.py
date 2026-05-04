import pandas as pd
from etl_script import ProduccionETL
import os

def exportar_con_auditoria():
    # 1. Configuración de conexión
    SHEET_ID = "1P1_Bt7QBpXAJ85Ctjl0w531CkO8rCqJNaLnnu0vpNoQ"
    GID = "761561844"
    nombre_archivo = "Datos.excel.xlsx"

    print("🛠️  Iniciando motor de exportación de alto nivel...")
    
    try:
        # 2. Ejecutar el ETL con Esteroides
        etl = ProduccionETL(SHEET_ID, GID)
        df_main, df_mermas, df_ocurrencias = etl.ejecutar_pipeline()

        print(f"✅ Datos extraídos: {len(df_main)} filas en Tabla Madre.")
        print(f"✅ Mermas procesadas: {len(df_mermas)} registros.")
        print(f"✅ Ocurrencias procesadas: {len(df_ocurrencias)} registros.")

        # 3. Preparación para Excel (Limpieza de formatos)
        # Excel no soporta zonas horarias, las eliminamos para evitar errores
        if 'Timestamp' in df_main.columns:
            df_main['Timestamp'] = pd.to_datetime(df_main['Timestamp']).dt.tz_localize(None)
        
        # 4. Escritura en disco con 3 pestañas
        with pd.ExcelWriter(nombre_archivo, engine='openpyxl') as writer:
            df_main.to_excel(writer, sheet_name='1_PRODUCCION_MADRE', index=False)
            df_mermas.to_excel(writer, sheet_name='2_DETALLE_MERMAS', index=False)
            df_ocurrencias.to_excel(writer, sheet_name='3_DETALLE_OCURRENCIAS', index=False)

        # 5. Confirmación final
        ruta = os.path.abspath(nombre_archivo)
        print("\n" + "="*60)
        print(f"🎯 ¡ÉXITO TOTAL! El reporte ha sido generado.")
        print(f"📂 UBICACIÓN: {ruta}")
        print("="*60)
        print("🔍 PUNTOS DE REVISIÓN SUGERIDOS:")
        print("1. En 'DETALLE_MERMAS', busca la OP 31797: deberían haber 3 filas.")
        print("2. En 'DETALLE_OCURRENCIAS', busca 'Set-UP' y 'Colación'.")
        print("3. Verifica que los números como 1.50 o 10.0 se sumen correctamente.")

    except Exception as e:
        print(f"❌ ERROR CRÍTICO: {str(e)}")

if __name__ == "__main__":
    exportar_con_auditoria()