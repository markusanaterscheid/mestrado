import os
import re
import pandas as pd
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import numpy as np
from tqdm import tqdm

# Configurações de Classes (Mantido seu dicionário original)
CODE_CLASS = {
    3:  {"name":"formação florestal","name_clean": "formacao_florestal"},
    9:  {"name":"silvicultura","name_clean": "silvicultura"},
    15: {"name":"pastagem","name_clean": "pastagem"},
    21: {"name":"mosaico de usos","name_clean": "mosaico"},
    24: {"name":"área urbana", "name_clean": "area_urbana"},
    25: {"name":"área sem vegetação", "name_clean": "area_sem_vegetacao"},
    33: {"name":"água", "name_clean": "agua"},
    39: {"name":"soja", "name_clean":"soja"},
    41: {"name":"outras culturas", "name_clean": "outras_culturas"}
}

def get_area_stats(raster_path):
    """
    Calcula a área de cada classe de forma precisa.
    Se o raster estiver em graus (WGS84), ele calcula a área baseada no 
    tamanho nominal do pixel do MapBiomas (30x30m).
    """
    with rasterio.open(raster_path) as src:
        # Lemos os dados (como os recortes são pequenos, podemos ler tudo de uma vez)
        data = src.read(1)
        
        # Identifica o tamanho do pixel
        # Se for WGS84 (graus), src.res retorna valores como (0.000269, 0.000269)
        # Se for UTM (metros), retorna (30, 30)
        if src.crs.is_projected:
            pixel_area = abs(src.res[0] * src.res[1])
        else:
            # Para MapBiomas em WGS84, cada pixel equivale a 900m² nominais
            pixel_area = 900 

        # Contagem de pixels ultra rápida com NumPy
        unique, counts = np.unique(data, return_counts=True)
        counts_dict = dict(zip(unique, counts))

        results = []
        for code, info in CODE_CLASS.items():
            count = counts_dict.get(code, 0)
            area_m2 = count * pixel_area
            results.append({
                "classe_id": code,
                "classe": info["name"],
                "classe_clean": info["name_clean"],
                "area_ha": area_m2 / 10000
            })
        return results

def main():
    input_folder = "mapbiomas_clipped"
    output_csv = "mapbiomas_final_table.csv"
    
    files = sorted([f for f in os.listdir(input_folder) if f.endswith(".tif")])
    temp_data = []

    print(f"🚀 Processando anos e pivotando colunas...")

    for file in tqdm(files, desc="Analisando"):
        year_match = re.search(r'(\d{4})', file)
        if not year_match: continue
        year = int(year_match.group(1))

        path = os.path.join(input_folder, file)
        
        try:
            stats = get_area_stats(path)
            for item in stats:
                # Criamos uma estrutura simples para o pivot
                temp_data.append({
                    "ano": year,
                    "classe": item["classe_clean"],
                    "area_ha": item["area_ha"]
                })
        except Exception as e:
            print(f"Erro no arquivo {file}: {e}")

    # 1. Criar DataFrame no formato longo
    df_long = pd.DataFrame(temp_data)

    # 2. O PULO DO GATO: Pivotar para que cada classe vire uma coluna
    # Index é o que mantém a linha única (ano)
    # Columns são as categorias que virarão nomes de campos
    # Values são os números que preencherão as células
    df_wide = df_long.pivot(index="ano", columns="classe", values="area_ha")

    # 3. Limpeza final
    df_wide = df_wide.fillna(0) # Substitui anos sem certa classe por 0
    df_wide.reset_index(inplace=True) # Transforma o 'ano' de volta em uma coluna comum

    # Salvar
    df_wide.to_csv(output_csv, index=False)

    print(f"\n✅ Sucesso! Tabela consolidada salva em: {output_csv}")
    print("\nEstrutura da tabela:")
    print(df_wide.head())

if __name__ == "__main__":
    main()