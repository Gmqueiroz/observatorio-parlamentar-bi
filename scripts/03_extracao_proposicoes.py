import io
import os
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


def criar_tabela_proposicoes_rica(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proposicoes (
            id INT PRIMARY KEY,
            uri TEXT,
            siglaTipo TEXT,
            numero INT,
            ano INT,
            codTipo INT,
            descricaoTipo TEXT,
            ementa TEXT,
            ementaDetalhada TEXT,
            keywords TEXT,
            dataApresentacao TIMESTAMP,
            urlInteiroTeor TEXT,
            ultimoStatus_dataHora TIMESTAMP,
            ultimoStatus_regime TEXT,
            ultimoStatus_descricaoTramitacao TEXT,
            ultimoStatus_descricaoSituacao TEXT,
            ultimoStatus_despacho TEXT
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proposicoes_autores (
            id SERIAL PRIMARY KEY,
            id_proposicao INT,
            id_deputado INT,
            nome_autor TEXT,
            tipo_autor TEXT,
            CONSTRAINT uk_prop_autor UNIQUE (id_proposicao, id_deputado)
        );
    """)


def processar_proposicoes_csv_completo():
    anos = [2026]

    try:
        conexao = psycopg2.connect(**DB_CONFIG)
        conexao.autocommit = True
        cursor = conexao.cursor()
        criar_tabela_proposicoes_rica(cursor)

        for ano in anos:
            print(f"\n📂 Processando ano de {ano} via CSV completo...")

            # 1. Carga de Proposições
            url_prop = f"https://dadosabertos.camara.leg.br/arquivos/proposicoes/csv/proposicoes-{ano}.csv"
            print(f"📥 Baixando proposições: {url_prop}")

            resp_prop = requests.get(url_prop)
            if resp_prop.status_code == 200:
                df_prop = pd.read_csv(
                    io.StringIO(resp_prop.content.decode("utf-8-sig")),
                    sep=";",
                    low_memory=False,
                )
                print(f"📦 Inserindo/Atualizando {len(df_prop)} proposições ricas de {ano}...")

                def parse_int(val):
                    try:
                        return int(val)
                    except (ValueError, TypeError):
                        return None

                for _, row in df_prop.iterrows():
                    prop_id = row.get("id")
                    if pd.isna(prop_id):
                        continue

                    sql_prop = """
                        INSERT INTO proposicoes (
                            id, uri, siglaTipo, numero, ano, codTipo, descricaoTipo, 
                            ementa, ementaDetalhada, keywords, dataApresentacao, 
                            urlInteiroTeor, ultimoStatus_dataHora, ultimoStatus_regime, 
                            ultimoStatus_descricaoTramitacao, ultimoStatus_descricaoSituacao, 
                            ultimoStatus_despacho
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            ementa = EXCLUDED.ementa,
                            ementaDetalhada = EXCLUDED.ementaDetalhada,
                            ultimoStatus_descricaoTramitacao = EXCLUDED.ultimoStatus_descricaoTramitacao,
                            ultimoStatus_descricaoSituacao = EXCLUDED.ultimoStatus_descricaoSituacao,
                            ultimoStatus_despacho = EXCLUDED.ultimoStatus_despacho;
                    """

                    cursor.execute(
                        sql_prop,
                        (
                            parse_int(prop_id),
                            str(row.get("uri")) if pd.notna(row.get("uri")) else None,
                            str(row.get("siglaTipo")) if pd.notna(row.get("siglaTipo")) else None,
                            parse_int(row.get("numero")),
                            parse_int(row.get("ano")) or ano,
                            parse_int(row.get("codTipo")),
                            str(row.get("descricaoTipo")) if pd.notna(row.get("descricaoTipo")) else None,
                            str(row.get("ementa")) if pd.notna(row.get("ementa")) else None,
                            str(row.get("ementaDetalhada")) if pd.notna(row.get("ementaDetalhada")) else None,
                            str(row.get("keywords")) if pd.notna(row.get("keywords")) else None,
                            str(row.get("dataApresentacao")) if pd.notna(row.get("dataApresentacao")) else None,
                            str(row.get("urlInteiroTeor")) if pd.notna(row.get("urlInteiroTeor")) else None,
                            str(row.get("ultimoStatus_dataHora")) if pd.notna(row.get("ultimoStatus_dataHora")) else None,
                            str(row.get("ultimoStatus_regime")) if pd.notna(row.get("ultimoStatus_regime")) else None,
                            str(row.get("ultimoStatus_descricaoTramitacao")) if pd.notna(row.get("ultimoStatus_descricaoTramitacao")) else None,
                            str(row.get("ultimoStatus_descricaoSituacao")) if pd.notna(row.get("ultimoStatus_descricaoSituacao")) else None,
                            str(row.get("ultimoStatus_despacho")) if pd.notna(row.get("ultimoStatus_despacho")) else None,
                        ),
                    )
                print(f"✅ Proposições ricas de {ano} inseridas!")
            else:
                print(f"⚠️ Arquivo de proposições de {ano} não encontrado (Status {resp_prop.status_code}).")

            # 2. Carga de Autores via CSV correspondente
            url_autor = f"https://dadosabertos.camara.leg.br/arquivos/proposicoesAutores/csv/proposicoesAutores-{ano}.csv"
            print(f"📥 Baixando autores: {url_autor}")

            resp_autor = requests.get(url_autor)
            if resp_autor.status_code == 200:
                df_autor = pd.read_csv(
                    io.StringIO(resp_autor.content.decode("utf-8-sig")),
                    sep=";",
                    low_memory=False,
                )
                print(f"📦 Inserindo {len(df_autor)} registros de autores de {ano}...")

                for _, row in df_autor.iterrows():
                    prop_id = row.get("idProposicao") or row.get("id")
                    if pd.isna(prop_id):
                        continue

                    uri_autor = str(row.get("uriAutor", ""))
                    deputado_id = None
                    if "deputados/" in uri_autor:
                        try:
                            deputado_id = int(uri_autor.split("/")[-1])
                        except ValueError:
                            deputado_id = None

                    sql_autor = """
                        INSERT INTO proposicoes_autores (id_proposicao, id_deputado, nome_autor, tipo_autor)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (id_proposicao, id_deputado) DO UPDATE SET
                            nome_autor = EXCLUDED.nome_autor,
                            tipo_autor = EXCLUDED.tipo_autor;
                    """
                    cursor.execute(
                        sql_autor,
                        (
                            int(prop_id),
                            deputado_id,
                            str(row.get("nomeAutor") or row.get("nome") or "Desconhecido"),
                            str(row.get("tipoAutor") or row.get("tipo")),
                        ),
                    )
                print(f"✅ Autores de {ano} inseridos com sucesso!")
            else:
                print(f"⚠️ Arquivo de autores de {ano} não encontrado (Status {resp_autor.status_code}).")

        print("\n🎉 Carga completa e rica via CSV finalizada com sucesso!")

    except Exception as erro:
        print(f"❌ Erro crítico: {erro}")
    finally:
        if "conexao" in locals() and conexao.closed == 0:
            cursor.close()
            conexao.close()
            print("🔒 Conexão com o PostgreSQL encerrada.")


if __name__ == "__main__":
    processar_proposicoes_csv_completo()
