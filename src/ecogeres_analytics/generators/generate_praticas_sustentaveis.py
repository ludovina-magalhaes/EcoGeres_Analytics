from pathlib import Path
import pandas as pd


# Reference data
praticas = [
    (1, "Utilização de energia solar"),
    (2, "Eficiência energética dos edifícios"),
    (3, "Utilização de iluminação LED"),
    (4, "Aproveitamento de águas pluviais"),
    (5, "Utilização responsável da água"),
    (6, "Proteção de rios, ribeiras e nascentes"),
    (7, "Separação e reciclagem de resíduos"),
    (8, "Compostagem de resíduos orgânicos"),
    (9, "Redução de plásticos descartáveis"),
    (10, "Redução do desperdício alimentar"),
    (11, "Conservação da biodiversidade"),
    (12, "Plantação de espécies arbóreas autóctones"),
    (13, "Controlo de espécies invasoras"),
    (14, "Gestão sustentável das áreas florestais"),
    (15, "Sensibilização para a prevenção de incêndios rurais"),
    (16, "Promoção de deslocações pedestres e cicláveis"),
    (17, "Utilização de veículos elétricos"),
    (18, "Consumo de produtos alimentares locais"),
    (19, "Contratação de trabalhadores locais"),
    (20, "Valorização do artesanato local"),
    (21, "Construção com materiais naturais e locais"),
    (22, "Educação ambiental dos visitantes"),
    (23, "Respeito pelos trilhos autorizados e zonas protegidas"),
    (24, "Limitação da dimensão dos grupos turísticos"),
    (25, "Recolha de resíduos nos trilhos pedestres")
]


# Create DataFrame
df = pd.DataFrame(
    praticas,
    columns=["id_pratica", "nome"]
)


# Define output path
output_path = Path("data/raw/praticas_sustentaveis.csv")

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)


# Export to CSV
df.to_csv(
    output_path,
    index=False,
    encoding="utf-8"
)


# Execution summary
print("CSV generated successfully")
print(f"File: {output_path}")
print(f"Total records: {len(df)}")
print(f"Total columns: {len(df.columns)}")