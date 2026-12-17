import io
import os
import zipfile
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


def processar_e_salvar_despesas_otimizado():
    anos = [2026]

    try:
        print("🔌 Conectando ao PostgreSQL...")
        conexao = psycopg2.connect(**DB_CONFIG)
        conexao.autocommit = True
        cursor = conexao.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS despesas_deputados (
                id SERIAL PRIMARY KEY,
                ideCadastro VARCHAR(50),
                txNomeParlamentar VARCHAR(255),
                siglaPartido VARCHAR(50),
                siglaUf VARCHAR(10),
                numSubCota INT,
                txtDescricao VARCHAR(255),
                nomeFornecedor VARCHAR(255),
                cnpjCPFFornecedor VARCHAR(50),
                valorDocumento NUMERIC(12, 2),
                ano INT,
                mes INT,
                valorLiquido NUMERIC(12, 2),
                valorGlosa NUMERIC(12, 2),
                datEmissao TIMESTAMP
            );
        """)

        for ano in anos:
            url = f"https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip"
            print(f"\n🔄 Baixando arquivo consolidado de despesas de {ano}...")

            response = requests.get(url)

            if response.status_code == 200:
                print(f"📦 Extraindo e processando dados de {ano}...")

                with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                    nome_arquivo_csv = z.namelist()[0]
                    with z.open(nome_arquivo_csv) as f:
                        df = pd.read_csv(
                            f,
                            sep=";",
                            encoding="utf-8-sig",
                            low_memory=False,
                            on_bad_lines="skip",
                        )

                # Filtra apenas registros que possuem ideCadastro
                df = df[df["ideCadastro"].notna()].copy()

                # Limpeza segura: apaga apenas os dados do ano atual do loop
                cursor.execute("DELETE FROM despesas_deputados WHERE ano = %s;", (ano,))
                print(f"🧹 Dados antigos de {ano} removidos para atualização...")

                print(f"📥 Preparando {len(df)} registros para inserção rápida...")

                def limpar_valor(val):
                    if pd.isna(val):
                        return 0.0
                    if isinstance(val, str):
                        val = val.replace(".", "").replace(",", ".")
                    try:
                        return float(val)
                    except ValueError:
                        return 0.0

                dados_para_inserir = []
                for _, row in df.iterrows():
                    valores = (
                        str(row.get("ideCadastro")),
                        row.get("txNomeParlamentar"),
                        row.get("sgPartido") or row.get("siglaPartido"),
                        row.get("sgUf") or row.get("siglaUf"),
                        int(row.get("numSubCota")) if pd.notna(row.get("numSubCota")) else None,
                        row.get("txtDescricao"),
                        row.get("txtFornecedor") or row.get("nomeFornecedor"),
                        str(row.get("txtCNPJCPF") or row.get("cnpjCPFFornecedor") or row.get("cpfCNPJFornecedor")),
                        limpar_valor(row.get("vlrDocumento") or row.get("valorDocumento") or row.get("vlrLiquido")),
                        int(row.get("ano")) if pd.notna(row.get("ano")) else ano,
                        int(row.get("mes")) if pd.notna(row.get("mes")) else None,
                        limpar_valor(row.get("vlrLiquido") or row.get("valorLiquido")),
                        limpar_valor(row.get("vlrGlosa") or row.get("valorGlosa")),
                        row.get("datEmissao") if pd.notna(row.get("datEmissao")) else None,
                    )
                    dados_para_inserir.append(valores)

                sql_insert = """
                    INSERT INTO despesas_deputados (
                        ideCadastro, txNomeParlamentar, siglaPartido, 
                        siglaUf, numSubCota, txtDescricao, 
                        nomeFornecedor, cnpjCPFFornecedor, valorDocumento, 
                        ano, mes, valorLiquido, valorGlosa, datEmissao
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """

                execute_batch(cursor, sql_insert, dados_para_inserir, page_size=2000)
                print(f"✅ Ano {ano} processado com sucesso!")

            else:
                print(f"❌ Erro ao baixar o ano {ano}: Status {response.status_code}")

    except Exception as erro:
        print(f"❌ Erro crítico: {erro}")
    finally:
        if "conexao" in locals() and conexao.closed == 0:
            cursor.close()
            conexao.close()
            print("🔒 Conexão com o PostgreSQL encerrada.")


if __name__ == "__main__":
    processar_e_salvar_despesas_otimizado()
