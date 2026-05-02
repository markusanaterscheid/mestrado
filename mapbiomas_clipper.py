import os
import rasterio
from rasterio.mask import mask
import fiona
from tqdm import tqdm
from shapely.geometry import shape, mapping
from shapely.ops import transform
from pyproj import Transformer, CRS

def clip_raster(file_name, input_folder, output_folder, shapes):
    input_path = os.path.join(input_folder, file_name)
    output_path = os.path.join(output_folder, f"clipped_{file_name}")

    try:
        with rasterio.open(input_path) as src:
            out_image, out_transform = mask(src, shapes, crop=True)

            out_meta = src.meta.copy()
            out_meta.update({
                "driver": "GTiff",
                "height": out_image.shape[1],
                "width": out_image.shape[2],
                "transform": out_transform
            })

            with rasterio.open(output_path, "w", **out_meta) as dest:
                dest.write(out_image)

        return f"{file_name}: OK"

    except Exception as error:
        return f"{file_name}: ERRO -> {error}"


def run_clipper():
    INPUT_DIRECTORY = "mapbiomas_data"
    OUTPUT_DIRECTORY = "mapbiomas_clipped"
    VECTOR_FILE = os.path.join("polygon_data", "municipios_sudoeste_amsop.geojson")

    if not os.path.exists(OUTPUT_DIRECTORY):
        os.makedirs(OUTPUT_DIRECTORY)

    tiff_files = [f for f in os.listdir(INPUT_DIRECTORY) if f.endswith('.tif')]

    if not tiff_files:
        print(f"Nenhum arquivo TIFF encontrado em '{INPUT_DIRECTORY}'.")
        return

    # --- Carregamento e reprojeção ---
    try:
        with fiona.open(VECTOR_FILE, "r") as geojson:

            # CRS mais robusto
            geojson_crs = CRS.from_user_input(
                geojson.crs_wkt if geojson.crs_wkt else geojson.crs
            )

            with rasterio.open(os.path.join(INPUT_DIRECTORY, tiff_files[0])) as src:
                raster_crs = src.crs

            print(f"CRS vetor: {geojson_crs}")
            print(f"CRS raster: {raster_crs}")

            project = Transformer.from_crs(
                geojson_crs, raster_crs, always_xy=True
            ).transform

            shapes = []
            for feature in geojson:
                try:
                    geom_obj = shape(feature["geometry"])

                    # Corrige geometria inválida
                    if not geom_obj.is_valid:
                        geom_obj = geom_obj.buffer(0)

                    # Simplificação opcional (reduz peso)
                    geom_obj = geom_obj.simplify(0.0001, preserve_topology=True)

                    if geojson_crs != raster_crs:
                        geom_obj = transform(project, geom_obj)

                    shapes.append(mapping(geom_obj))

                except Exception as e:
                    print(f"Erro em geometria ignorada: {e}")

            print(f"✔ {len(shapes)} geometrias carregadas")

    except Exception as e:
        print(f"Erro ao processar vetor: {e}")
        return

    # --- Processamento sequencial (mais seguro) ---
    print(f"Iniciando recorte de {len(tiff_files)} arquivos...\n")

    results = []
    for f in tqdm(tiff_files, desc="Corte MapBiomas", colour='magenta'):
        result = clip_raster(f, INPUT_DIRECTORY, OUTPUT_DIRECTORY, shapes)
        results.append(result)

    # --- Relatório ---
    print("\n--- Relatório Final ---")
    for result in results:
        print(result)


if __name__ == "__main__":
    run_clipper()