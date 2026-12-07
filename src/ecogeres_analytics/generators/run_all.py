"""Gera todas as tabelas pela ordem das dependências e o ficheiro de controlo."""
import subprocess
import sys

ORDEM = [
    "generate_praticas_sustentaveis",
    "generate_operadores",
    "generate_clientes",
    "generate_ofertas",
    "generate_atividades",
    "generate_alojamentos",
    "generate_oferta_pratica",
    "generate_reservas",
    "generate_avaliacoes",
]


def main() -> None:
    for modulo in ORDEM:
        print(f"\n=== {modulo} ===", flush=True)
        subprocess.run(
            [sys.executable, "-m", f"ecogeres_analytics.generators.{modulo}"],
            check=True,
        )
    print("\n=== controlo_imperfeicoes ===", flush=True)
    subprocess.run(
        [sys.executable, "-m", "ecogeres_analytics.validation.controlo_imperfeicoes"],
        check=True,
    )


if __name__ == "__main__":
    main()
