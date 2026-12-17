import io
import os
import pandas as pd
import psycopg2
import requests
from dotenv import load_dotenv
from psycopg2.extras import execute_batch

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "camara_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
    "port": os.getenv("DB_PORT", "5432"),
}


def processar_votacoes_votos():
    anos = [2023, 2024, 2025, 2026]

    try:
        conexao = psycopg2.connect(**DB_CONFIG)
        conexao.autocommit = True
        cursor = conexao.cursor()

        # Mantém a tabela existente e preserva o histórico de anos fora da lista
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS votacoes_votos (
                id_interno_reg SERIAL PRIMARY KEY,
                "idVotacao" TEXT,
                "objetoVotacao" TEXT,
                "voto" TEXT,
                "dataHoraRegistro" TEXT,
                "deputado_id" INT,
                "deputado_uri" TEXT,
                "deputado_nome" TEXT,
                "deputado_siglaPartido" TEXT,
                "deputado_uriPartido" TEXT,
                "deputado_siglaUf" TEXT,
                "deputado_idLegislatura" INT,
                "ano" INT
            );
        """)

        for ano in anos:
            url = f"https://dadosabertos.camara.leg.br/arquivos/votacoesVotos/csv/votacoesVotos-{ano}.csv"
            print(f"\n📂 Processando votos dos parlamentares do ano de {ano}...")
            print(f"📥 Baixando arquivo: {url}")

            response = requests.get(url)

            if response.status_code == 200:
                df = pd.read_csv(
                    io.StringIO(response.content.decode("utf-8-sig")),
                    sep=";",
                    low_memory=False,
                )

                df.columns = [
                    c.strip().replace("-", "_").replace(".", "_") for c in df.columns
                ]

                # Limpeza cirúrgica: remove apenas os registros do ano que está sendo atualizado
                cursor.execute('DELETE FROM votacoes_votos WHERE "ano" = %s;', (ano,))
                print(f"🧹 Dados antigos de {ano} removidos para atualização...")

                print(f"📦 Inserindo {len(df)} registros de votos de {ano} no PostgreSQL...")

                colunas_destino = [
                    "idVotacao",
                    "objetoVotacao",
                    "voto",
                    "dataHoraRegistro",
                    "deputado_id",
                    "deputado_uri",
                    "deputado_nome",
                    "deputado_siglaPartido",
                    "deputado_uriPartido",
                    "deputado_siglaUf",
                    "deputado_idLegislatura",
                    "ano",
                ]

                sql_insert = """
                    INSERT INTO votacoes_votos (
                        "idVotacao", "objetoVotacao", "voto", "dataHoraRegistro", 
                        "deputado_id", "deputado_uri", "deputado_nome", "deputado_siglaPartido", 
                        "deputado_uriPartido", "deputado_siglaUf", "deputado_idLegislatura", "ano"
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """

                dados_para_inserir = []
                for _, row in df.iterrows():

                    def get_val(col_name):
                        if col_name in df.columns:
                            return row[col_name]
                        for c in df.columns:
                            if c.endswith(f"_{col_name}") or c == col_name:
                                return row[c]
                        return None

                    linha_valores = []
                    for col in colunas_destino:
                        if col == "ano":
                            linha_valores.append(ano)
                            continue

                        val = get_val(col)
                        if pd.isna(val):
                            linha_valores.append(None)
                        elif col in ["deputado_id", "deputado_idLegislatura"]:
                            try:
                                linha_valores.append(int(val))
                            except (ValueError, TypeError):
                                linha_valores.append(None)
                        else:
                            linha_valores.append(str(val))

                    dados_para_inserir.append(tuple(linha_valores))

                execute_batch(cursor, sql_insert, dados_para_inserir, page_size=1000)
                print(f"✅ Votos do ano de {ano} carregados com sucesso!")

            else:
                print(
                    f"⚠️ Arquivo de votos de {ano} não encontrado (Status"
                    f" {response.status_code})."
                )

        print("\n🎉 Carga completa de votos dos parlamentares concluída com sucesso!")

    except Exception as erro:
        print(f"❌ Erro crítico: {erro}")
    finally:
        if "conexao" in locals() and conexao.closed == 0:
            cursor.close()
            conexao.close()
            print("🔒 Conexão com o PostgreSQL encerrada.")


if __name__ == "__main__":
    processar_votacoes_votos()
