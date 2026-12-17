import os
import time
import pandas as pd
import psycopg2
import requests
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "camara_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
    "port": os.getenv("DB_PORT", "5432"),
}


def extrair_deputados_enriquecidos():
    url_lista = "https://dadosabertos.camara.leg.br/api/v2/deputados"
    headers = {"Accept": "application/json"}

    print("🔄 Buscando a lista básica de deputados...")
    response = requests.get(url_lista, headers=headers)

    if response.status_code != 200:
        print(f"❌ Erro ao buscar lista: {response.status_code}")
        return pd.DataFrame()

    deputados_basicos = response.json().get("dados", [])
    print(
        f"📋 {len(deputados_basicos)} deputados encontrados. Iniciando"
        " enriquecimento individual..."
    )

    dados_enriquecidos = []

    # Iterando sobre cada deputado para buscar os detalhes em /deputados/{id}
    for dep in deputados_basicos:
        dep_id = dep.get("id")
        url_detalhe = f"https://dadosabertos.camara.leg.br/api/v2/deputados/{dep_id}"

        resp_detalhe = requests.get(url_detalhe, headers=headers)

        if resp_detalhe.status_code == 200:
            detalhes_json = resp_detalhe.json().get("dados", {})
            dados_enriquecidos.append(detalhes_json)
        else:
            print(f"⚠️ Erro ao buscar detalhes do deputado ID {dep_id}")

        time.sleep(0.05)  # Pequena pausa para evitar sobrecarga na API

    df_enriquecido = pd.DataFrame(dados_enriquecidos)
    print("✅ Processo de enriquecimento concluído!")
    return df_enriquecido


def salvar_no_postgres(df):
    if df.empty:
        print("⚠️ DataFrame vazio. Nenhum dado para salvar.")
        return

    try:
        print("🔌 Conectando ao PostgreSQL...")
        conexao = psycopg2.connect(**DB_CONFIG)
        conexao.autocommit = True
        cursor = conexao.cursor()

        # Criando a tabela para os dados enriquecidos de deputados
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS deputados_enriquecidos (
                id INT PRIMARY KEY,
                uri VARCHAR(255),
                nomeCivil VARCHAR(255),
                nome VARCHAR(255),
                siglaPartido VARCHAR(50),
                siglaUf VARCHAR(10),
                gabinete_email VARCHAR(255),
                gabinete_telefone VARCHAR(50),
                escolaridade VARCHAR(100),
                situacao VARCHAR(100),
                condicaoEleitoral VARCHAR(100),
                sexo VARCHAR(10),
                dataNascimento DATE,
                dataFalecimento DATE,
                ufNascimento VARCHAR(10),
                municipioNascimento VARCHAR(150)
            );
        """)

        print("📥 Inserindo dados enriquecidos no PostgreSQL...")

        sql_upsert = """
            INSERT INTO deputados_enriquecidos (
                id, uri, nomeCivil, nome, siglaPartido, 
                siglaUf, gabinete_email, gabinete_telefone, 
                escolaridade, situacao, condicaoEleitoral, sexo, dataNascimento, 
                dataFalecimento, ufNascimento, municipioNascimento
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                nomeCivil = EXCLUDED.nomeCivil,
                nome = EXCLUDED.nome,
                siglaPartido = EXCLUDED.siglaPartido,
                siglaUf = EXCLUDED.siglaUf,
                gabinete_email = EXCLUDED.gabinete_email,
                gabinete_telefone = EXCLUDED.gabinete_telefone,
                escolaridade = EXCLUDED.escolaridade,
                situacao = EXCLUDED.situacao,
                condicaoEleitoral = EXCLUDED.condicaoEleitoral,
                sexo = EXCLUDED.sexo;
        """

        for _, row in df.iterrows():
            # Extraindo campos aninhados com segurança
            ultimo_status = row.get("ultimoStatus") or {}
            gabinete = ultimo_status.get("gabinete") or {}

            valores = (
                row.get("id"),
                row.get("uri"),
                row.get("nomeCivil"),
                ultimo_status.get("nome"),
                ultimo_status.get("siglaPartido"),
                ultimo_status.get("siglaUf"),
                gabinete.get("email"),
                gabinete.get("telefone"),
                row.get("escolaridade"),
                row.get("situacao"),
                row.get("condicaoEleitoral"),
                row.get("sexo"),
                row.get("dataNascimento") if pd.notna(row.get("dataNascimento")) and row.get("dataNascimento") else None,
                row.get("dataFalecimento") if pd.notna(row.get("dataFalecimento")) and row.get("dataFalecimento") else None,
                row.get("ufNascimento"),
                row.get("municipioNascimento"),
            )
            cursor.execute(sql_upsert, valores)

        print(f"✅ Sucesso! {len(df)} registros salvos na tabela do PostgreSQL.")

    except Exception as erro:
        print(f"❌ Erro ao salvar no banco: {erro}")

    finally:
        if "conexao" in locals() and conexao.closed == 0:
            cursor.close()
            conexao.close()
            print("🔒 Conexão encerrada.")


# Fluxo Principal
if __name__ == "__main__":
    df_final = extrair_deputados_enriquecidos()

    if not df_final.empty:
        # Mantém o CSV como backup local (ignorado pelo .gitignore)
        df_final.to_csv("deputados_enriquecidos.csv", index=False)

        # Insere no banco
        salvar_no_postgres(df_final)
