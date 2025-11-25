import pandas as pd
import numpy as np
import glob 
import os
from functools import reduce


months = {"Enero": 1, "Febrero": 2, "Marzo": 3, "Abril": 4, "Mayo": 5, "Junio": 6,
              "Julio": 7, "Agosto": 8, "Septiembre": 9, "Octubre": 10, "Noviembre": 11, "Diciembre": 12}


def process_ipc(file_path: str):

    months = {
        "enero": "01",
        "febrero": "02",
        "marzo": "03",
        "abril": "04",
        "mayo": "05",
        "junio": "06",
        "julio": "07",
        "agosto": "08",
        "septiembre": "09",
        "setiembre": "09",
        "octubre": "10",
        "noviembre": "11",
        "diciembre": "12"
    }

    # Leer CSV
    ipc = pd.read_csv(file_path, sep=";")

    # Quitar comillas de nombres de columna
    ipc.columns = ipc.columns.str.replace('"', '')

    # Quitar comillas en cada celda de Año, Periodo e IPC
    ipc["Año"] = ipc["Año"].astype(str).str.replace('"', '').str.strip()
    ipc["Periodo"] = ipc["Periodo"].astype(str).str.replace('"', '').str.strip().str.lower()
    ipc["IPC general"] = ipc["IPC general"].astype(str).str.replace('"', '').str.replace(",", ".", regex=False)

    # Convertir IPC a float
    ipc["IPC general"] = ipc["IPC general"].astype(float)

    # Mapear meses
    ipc["month"] = ipc["Periodo"].map(months)

    # Crear DateTime
    ipc["DateTime"] = ipc["Año"] + "-" + ipc["month"]

    # Seleccionar columnas
    final = ipc[["DateTime", "IPC general"]]

    # Guardar
    final.to_csv("clean_data/ipc_processed.csv", index=False)

    return final



def process_unemployment(file_path: str):
    """
    Parses unemployment data from a CSV file.

    Args:
        file_path (str): The path to the CSV file containing unemployment data.
    """
    unemp = pd.read_csv("data_raw/unemployment.csv", dtype=str, engine="python")
    # convertir fecha y dejar solo año-mes
    unemp["DATE"] = pd.to_datetime(unemp["DATE"], errors="coerce").dt.strftime("%Y-%m")
    unemp = unemp.rename(columns={"DATE": "DateTime"})
    unemp = unemp.drop(columns = ["TIME PERIOD"])
    unemp["Unemployment rate"] = pd.to_numeric(unemp["Unemployment rate"], errors="coerce")
    # guardar limpio 
    unemp.to_csv("clean_data/unemployment_clean.csv", index=False)


def term_to_month(t):
    año, tri = t.split("T")
    año = int(año)
    tri = int(tri)

    # Primer mes del trimestre
    start_month = (tri - 1) * 3 + 1  
    meses = [f"{año}-{m:02d}" for m in range(start_month, start_month+3)]
    return meses


def process_gdp(path_file: str):
    df = pd.read_csv(path_file, sep=";", index_col=0)

    df = df.T 
    df.index.name = "Trimestre"
    df.reset_index(inplace=True)

    filas = []

    for _, fila in df.iterrows():
        trimestre = fila["Trimestre"]
        meses = term_to_month(trimestre)

        # Cada mes recibirá los mismos valores trimestrales
        for mes in meses:
            nueva = {"DateTime": mes}
            for col in df.columns[1:]:
                nueva[col] = fila[col]
            filas.append(nueva)

    gdp = pd.DataFrame(filas)

    gdp["DateTime"] = pd.to_datetime(gdp["DateTime"], format="%Y-%m").dt.strftime("%Y-%m")
    gdp = gdp.sort_values("DateTime")
    gdp.to_csv("clean_data/gdp_clean.csv", index=False)


def process_interest_types(file_path: str):
    import pandas as pd

    # Leer CSV correctamente: separador coma y quitar comillas
    rates = pd.read_csv(file_path, sep=",", quotechar='"')

    # Renombrar columnas
    rates = rates.rename(columns={
        "Préstamos y créditos (TAE)": "TAE",
        "Depósitos (TEDR)": "TEDR"
    })

    # Convertir DateTime a formato YYYY-MM
    rates["DateTime"] = pd.to_datetime(rates["DateTime"], format="%Y-%m").dt.strftime("%Y-%m")

    # Convertir números con coma decimal a float
    for col in ["TAE", "TEDR"]:
        rates[col] = rates[col].astype(str).str.replace(",", ".", regex=False).astype(float)

    # Guardar limpio
    rates.to_csv("clean_data/interest_rates_clean.csv", index=False)

    return rates



def combine_clean_csvs(folder_path="clean_data", output_file="clean_data/data.csv", start_date="2003-01"):
    """
    Combina todos los CSV en la carpeta especificada en un solo CSV, filtrando desde start_date.
    
    Args:
        folder_path (str): Carpeta donde están los CSV limpios.
        output_file (str): Ruta donde se guardará el CSV combinado.
        start_date (str): Fecha mínima a incluir, en formato 'YYYY-MM'.
    """
    # Obtener todos los CSV de la carpeta
    csv_files = glob.glob(os.path.join(folder_path, "*.csv"))
    
    if not csv_files:
        print("No se encontraron CSV en la carpeta:", folder_path)
        return
    
    dfs = []
    
    for file in csv_files:
        # Leer CSV
        df = pd.read_csv(file)
        
        # Convertir primera columna a DateTime
        first_col = df.columns[0]
        df[first_col] = pd.to_datetime(df[first_col], errors="coerce").dt.strftime("%Y-%m")
        
        # Renombrar la primera columna a DateTime
        df = df.rename(columns={first_col: "DateTime"})
        
        dfs.append(df)
    
    # Combinar todos los dataframes en base a DateTime
    data_final = reduce(lambda left, right: pd.merge(left, right, on="DateTime", how="outer"), dfs)
    
    # Filtrar desde start_date
    data_final = data_final[data_final["DateTime"] >= start_date]
    
    # Ordenar por fecha y reiniciar índice
    data_final = data_final.sort_values("DateTime").reset_index(drop=True)
    
    # Guardar CSV final
    data_final.to_csv(output_file, index=False)
    print(f"CSV combinado guardado en {output_file}")
    
    return data_final




if __name__ == "__main__":
    process_ipc("data_raw/ipc.csv")
    process_unemployment("data_raw/unemployment.csv")
    process_gdp("data_raw/gdp.csv")
    process_interest_types("data_raw/interest_types.csv")
    combine_clean_csvs()
    

