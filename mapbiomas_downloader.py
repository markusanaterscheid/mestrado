import os
import requests
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor

def download_file(year, output_folder):
    """
    Função para baixar um arquivo TIFF específico de um ano.
    Verifica a integridade da resposta e exibe o progresso individual.
    """
    base_url = "https://storage.googleapis.com/mapbiomas-public/initiatives/brasil/collection_10/lulc/coverage/brazil_coverage"
    file_url = f"{base_url}_{year}.tif"
    file_name = f"brazil_coverage_{year}.tif"
    file_path = os.path.join(output_folder, file_name)

    try:
        response = requests.get(file_url, stream=True)
        response.raise_for_status()  # Levanta erro se o status não for 200
        
        total_size = int(response.headers.get('content-length', 0))
        
        # Gerencia a escrita do arquivo e a barra de progresso por arquivo
        with open(file_path, 'wb') as file, tqdm(
            desc=file_name,
            total=total_size,
            unit='iB',
            unit_scale=True,
            unit_divisor=1024,
            leave=False  # Remove a barra individual ao completar para limpar o console
        ) as progress_bar:
            for chunk in response.iter_content(chunk_size=8192):
                size_written = file.write(chunk)
                progress_bar.update(size_written)
        
        return f"Year {year}: Success"
    except Exception as error:
        return f"Year {year}: Error -> {error}"

def run_downloader():
    """
    Configura o ambiente, define o intervalo de anos e gerencia
    o pool de threads para downloads simultâneos.
    """
    # Configurações básicas
    TARGET_DIRECTORY = "mapbiomas_data"
    START_YEAR = 1984
    END_YEAR = 2024
    MAX_WORKERS = 4  # Quantidade de downloads ao mesmo tempo
    
    # Cria o diretório de destino se não existir
    if not os.path.exists(TARGET_DIRECTORY):
        os.makedirs(TARGET_DIRECTORY)
        print(f"Diretório '{TARGET_DIRECTORY}' criado com sucesso.")

    years_list = list(range(START_YEAR, END_YEAR + 1))
    
    print(f"Iniciando o download de {len(years_list)} arquivos...")

    # Utiliza ThreadPoolExecutor para baixar múltiplos arquivos paralelamente
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # A função map distribui os anos entre as threads disponíveis
        results = list(tqdm(
            executor.map(lambda y: download_file(y, TARGET_DIRECTORY), years_list), 
            total=len(years_list), 
            desc="Progresso Geral", 
            colour='blue'
        ))

    # Exibe o resumo final das operações
    print("\n--- Relatório Final ---")
    for result in results:
        print(result)

if __name__ == "__main__":
    run_downloader()