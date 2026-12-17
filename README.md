# Observatório Parlamentar — ETL & Dashboard Power BI (Câmara dos Deputados)

Pipeline de dados ponta a ponta (ETL) desenvolvida em **Python** e integrada ao **PostgreSQL** para alimentar um dashboard analítico no **Power BI** com Dados Abertos da Câmara dos Deputados (período de **2023 a 2026**).

---

## 🎯 Objetivo do Projeto

Construir uma base de dados relacional estruturada, confiável e facilmente atualizável que entregue uma visão 360° da atuação dos deputados federais em quatro pilares:

* **Perfil Parlamentar:** Dados cadastrais enriquecidos (escolaridade, situação, gabinete, partido, UF e naturalidade).
* **Dimensão Financeira (CEAP):** Monitoramento da Cota para o Exercício da Atividade Parlamentar, detalhando valores líquidos, glosas, subcotas e fornecedores.
* **Produção Legislativa:** Mapeamento de projetos de lei, PECs e demais proposições, contemplando relações de autoria e coautoria.
* **Posicionamento Político:** Histórico de sessões de votação no plenário cruzado com os votos nominais individuais de cada deputado.

---

## 🧠 Linha de Pensamento e Decisões Arquiteturais

O projeto evoluiu de forma iterativa, priorizando performance, integridade referencial e facilidade de manutenção para reexecuções periódicas:

1. **Escolha do PostgreSQL e Ambiente Isolado:** Após testes iniciais com a API, estruturou-se uma instância local do **PostgreSQL** (`camara_db`) aliada a um ambiente virtual Python (`venv`), garantindo isolamento de dependências, tratamento nativo de caracteres UTF-8 e conexão direta com o Power BI.
2. **Enriquecimento em Duas Etapas via API REST:** Como o endpoint principal (`/deputados`) retorna apenas dados básicos, o fluxo consulta a lista geral e busca individualmente `/deputados/{id}`, persistindo os dados com `ON CONFLICT (id) DO UPDATE` (Upsert) para atualizar cadastros sem gerar duplicidades.
3. **Pivô Estratégico (API Paginada ➔ CSVs Oficiais Consolidados):** Na extração de despesas, proposições e votações, a paginação da API (limite de 100 itens por requisição) e instabilidades (erros `504 Gateway Time-out`) tornavam a carga lenta e entregavam metadados resumidos. A arquitetura foi migrada para os arquivos CSV/ZIP anuais oficiais da Câmara, trazendo muito mais colunas analíticas em fração do tempo.
4. **Modelagem N:N para Coautoria:** Para refletir que uma proposição pode ter múltiplos autores e um deputado pode assinar várias matérias, criou-se a tabela associativa `proposicoes_autores` com restrição composta (`UNIQUE (id_proposicao, id_deputado)`), evitando distorções nas contagens do Power BI.
5. **Qualidade de Dados e Padronização:**
   * Leitura com `utf-8-sig` para remover o caractere invisível BOM (`ï»¿`) dos cabeçalhos.
   * Filtragem de `ideCadastro` não nulo nas despesas para isolar parlamentares pessoas físicas de gastos de lideranças partidárias.
   * Limpeza de prefixos longos em colunas aninhadas nas votações e uso do tipo `TEXT` para campos descritivos, evitando erros de estouro de tamanho (`VARCHAR`).
6. **Idempotência e Performance de Carga:** Substituição do `DROP TABLE` e inserções linha a linha por limpeza cirúrgica apenas do ano processado (`DELETE FROM tabela WHERE ano = %s`) combinada com carga em lote via `psycopg2.extras.execute_batch`. Isso preserva o histórico (2023–2025) enquanto permite atualizar o ano corrente (2026) em segundos.
7. **Segurança de Credenciais:** Isolamento das configurações de acesso ao banco via variáveis de ambiente (`.env` + `python-dotenv`), mantendo senhas fora do versionamento no GitHub.

---

## 💻 Explicação dos Códigos

Todos os scripts ficam na pasta `scripts/` e compartilham a leitura segura de credenciais via `.env`:

* **`01_extracao_deputados.py`**  
  Consome a API REST da Câmara (`/deputados` e `/deputados/{id}`), extrai campos aninhados (`ultimoStatus` e `gabinete`) e realiza *Upsert* na tabela `deputados_enriquecidos`. Também gera um backup local em CSV (ignorado pelo `.gitignore`).
* **`02_extracao_despesas.py`**  
  Baixa o arquivo compactado `Ano-{ano}.csv.zip` da CEAP diretamente em memória (`io.BytesIO` + `zipfile`), filtra registros válidos de deputados, converte valores monetários do formato brasileiro para `NUMERIC`, remove apenas o ano em processamento e insere em lote na tabela `despesas_deputados`.
* **`03_extracao_proposicoes.py`**  
  Consome os arquivos oficiais `proposicoes-{ano}.csv` e `proposicoesAutores-{ano}.csv`. Popula a tabela `proposicoes` com metadados completos (ementa detalhada, palavras-chave, data de apresentação e último status de tramitação) e a tabela `proposicoes_autores`, extraindo o `id_deputado` a partir da URI do autor com proteção contra duplicidade.
* **`04_extracao_votacoes_geral.py`**  
  Baixa `votacoes-{ano}.csv`, padroniza os nomes das colunas (removendo prefixos longos como `ultimaApresentacaoProposicao_`), converte contagens de votos (`votosSim`, `votosNao`, `votosOutros`) para inteiros e realiza carga em lote com atualização cirúrgica por ano na tabela `votacoes_geral`.
* **`05_extracao_votacoes_votos.py`**  
  Baixa `votacoesVotos-{ano}.csv`, mapeando o voto nominal individual de cada parlamentar por sessão (`idVotacao`) e carregando os dados em lote na tabela `votacoes_votos`, preservando o histórico de anos não incluídos na lista de execução.

---

## 💡 Insights

*Em breve: esta seção será preenchida com as principais análises, descobertas e indicadores extraídos do dashboard.*

---

## 🚀 Próximos Passos

Adaptação do Banco de Dados e dos códigos para a análise de múltiplas legislaturas.
