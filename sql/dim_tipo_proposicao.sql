-- =============================================================================
-- Tabela Dimensional: dim_tipo_proposicao
-- Objetivo: Classificar os tipos de proposições da Câmara dos Deputados para
--           análises de produção legislativa, relatoria, fiscalização e BI.
-- =============================================================================

CREATE TABLE IF NOT EXISTS dim_tipo_proposicao (
    sigla_tipo       TEXT PRIMARY KEY,
    nome_proposicao  TEXT NOT NULL,
    categoria        TEXT NOT NULL,
    produz_norma     BOOLEAN NOT NULL DEFAULT FALSE,
    criado_em        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_categoria_valida CHECK (
        categoria IN (
            'Legislativas',
            'Orçamentárias',
            'Pareceres e Relatoria',
            'Acessórias',
            'Fiscalização',
            'Procedimentais',
            'Comunicações',
            'Outras'
        )
    )
);

-- Caso a tabela já exista com a constraint antiga, atualiza o CHECK para incluir 'Pareceres e Relatoria'
ALTER TABLE dim_tipo_proposicao DROP CONSTRAINT IF EXISTS chk_categoria_valida;
ALTER TABLE dim_tipo_proposicao ADD CONSTRAINT chk_categoria_valida CHECK (
    categoria IN (
        'Legislativas',
        'Orçamentárias',
        'Pareceres e Relatoria',
        'Acessórias',
        'Fiscalização',
        'Procedimentais',
        'Comunicações',
        'Outras'
    )
);

-- Remove siglas gravadas com underline por engano em versões anteriores
DELETE FROM dim_tipo_proposicao WHERE sigla_tipo IN ('EMC_A', 'ATA_PRE');

-- Índice para acelerar filtros e agrupamentos por categoria em dashboards
CREATE INDEX IF NOT EXISTS idx_dim_tipo_proposicao_categoria 
    ON dim_tipo_proposicao (categoria);

INSERT INTO dim_tipo_proposicao (sigla_tipo, nome_proposicao, categoria, produz_norma)
VALUES
    -- 1. LEGISLATIVAS (Normas principais e projetos de lei — inclui siglas históricas para múltiplas legislaturas)
    ('PEC',     'Proposta de Emenda à Constituição',                         'Legislativas',          TRUE),
    ('PL',      'Projeto de Lei',                                            'Legislativas',          TRUE),
    ('PLP',     'Projeto de Lei Complementar',                               'Legislativas',          TRUE),
    ('PLV',     'Projeto de Lei de Conversão',                               'Legislativas',          TRUE),
    ('MPV',     'Medida Provisória',                                         'Legislativas',          TRUE),
    ('PDL',     'Projeto de Decreto Legislativo',                            'Legislativas',          TRUE),
    ('PDC',     'Projeto de Decreto Legislativo (Histórico)',                'Legislativas',          TRUE),
    ('PRC',     'Projeto de Resolução da Câmara',                            'Legislativas',          TRUE),
    ('PLC',     'Projeto de Lei da Câmara (Histórico)',                      'Legislativas',          TRUE),
    ('PLS',     'Projeto de Lei do Senado (Histórico)',                      'Legislativas',          TRUE),
    ('APJ',     'Anteprojeto',                                               'Legislativas',          FALSE),
    ('PRO',     'Proposta',                                                  'Legislativas',          FALSE),
    ('OBJ',     'Objeto de Deliberação',                                     'Legislativas',          FALSE),

    -- 2. ORÇAMENTÁRIAS
    ('PLN',     'Projeto de Lei do Congresso Nacional',                      'Orçamentárias',         TRUE),
    ('EMO',     'Emenda ao Orçamento',                                       'Orçamentárias',         FALSE),
    ('EML',     'Emenda à LDO',                                              'Orçamentárias',         FALSE),
    ('EPP',     'Emenda ao PPA',                                             'Orçamentárias',         FALSE),
    ('SPP',     'Sugestão ao PPA',                                           'Orçamentárias',         FALSE),
    ('SOR',     'Sugestão de Emenda ao Orçamento',                           'Orçamentárias',         FALSE),
    ('SLD',     'Sugestão de Emenda à LDO',                                  'Orçamentárias',         FALSE),
    ('RAT',     'Relatório Setorial',                                        'Orçamentárias',         FALSE),
    ('CAE',     'Relatório de Admissibilidade de Emendas',                   'Orçamentárias',         FALSE),
    ('COI',     'Relatório de Obras com Indícios Irregulares',               'Orçamentárias',         FALSE),
    ('CFIS',    'Relatório de Fiscalização Orçamentária',                    'Orçamentárias',         FALSE),
    ('CAC',     'Relatório de Atividades de Comitê',                         'Orçamentárias',         FALSE),
    ('RPL',     'Relatório Preliminar',                                      'Orçamentárias',         FALSE),
    ('RPLE',    'Relatório Preliminar com Emendas',                          'Orçamentárias',         FALSE),
    ('RPLOA',   'Relatório Preliminar da LOA',                               'Orçamentárias',         FALSE),
    ('RRL',     'Relatório do Relator (CMO)',                                'Orçamentárias',         FALSE),
    ('RRC',     'Relatório de Receita',                                      'Orçamentárias',         FALSE),

    -- 3. PARECERES E RELATORIA (Separado de Fiscalização para não distorcer indicadores)
    ('PRL',     'Parecer do Relator',                                        'Pareceres e Relatoria', FALSE),
    ('PAR',     'Parecer de Comissão',                                       'Pareceres e Relatoria', FALSE),
    ('PARF',    'Parecer de Comissão para Redação Final',                    'Pareceres e Relatoria', FALSE),
    ('PRLP',    'Parecer Preliminar',                                        'Pareceres e Relatoria', FALSE),
    ('PRLE',    'Parecer às Emendas',                                        'Pareceres e Relatoria', FALSE),
    ('PPP',     'Parecer Proferido em Plenário',                             'Pareceres e Relatoria', FALSE),
    ('PEP',     'Parecer às Emendas de Plenário',                            'Pareceres e Relatoria', FALSE),
    ('PES',     'Parecer às Emendas ao Substitutivo do Relator',             'Pareceres e Relatoria', FALSE),
    ('PSS',     'Parecer às Emendas ou ao Substitutivo do Senado',           'Pareceres e Relatoria', FALSE),
    ('PPR',     'Parecer Reformulado de Plenário',                           'Pareceres e Relatoria', FALSE),
    ('PRR',     'Parecer Reformulado',                                       'Pareceres e Relatoria', FALSE),
    ('PRV',     'Parecer Vencedor',                                          'Pareceres e Relatoria', FALSE),
    ('VTS',     'Voto em Separado',                                          'Pareceres e Relatoria', FALSE),
    ('MAN',     'Manifestação do Relator',                                   'Pareceres e Relatoria', FALSE),
    ('CVO',     'Complementação de Voto',                                    'Pareceres e Relatoria', FALSE),
    ('REL',     'Relatório',                                                 'Pareceres e Relatoria', FALSE),
    ('REL-A',   'Relatório Adotado pela Comissão',                           'Pareceres e Relatoria', FALSE),
    ('RLF',     'Relatório Final',                                           'Pareceres e Relatoria', FALSE),
    ('RLP',     'Relatório Prévio',                                          'Pareceres e Relatoria', FALSE),

    -- 4. ACESSÓRIAS (Emendas, Substitutivos, Subemendas e Redação Final)
    ('EMC',     'Emenda na Comissão',                                        'Acessórias',            FALSE),
    ('EMC-A',   'Emenda Adotada pela Comissão',                              'Acessórias',            FALSE),
    ('EMP',     'Emenda de Plenário',                                        'Acessórias',            FALSE),
    ('EMA',     'Emenda Aglutinativa de Plenário',                           'Acessórias',            FALSE),
    ('EMR',     'Emenda de Relator',                                         'Acessórias',            FALSE),
    ('EMS',     'Emenda ou Substitutivo do Senado',                          'Acessórias',            FALSE),
    ('ESB',     'Emenda ao Substitutivo',                                    'Acessórias',            FALSE),
    ('SBT',     'Substitutivo',                                              'Acessórias',            FALSE),
    ('SBT-A',   'Substitutivo Adotado pela Comissão',                        'Acessórias',            FALSE),
    ('SBE',     'Subemenda',                                                 'Acessórias',            FALSE),
    ('SBE-A',   'Subemenda Adotada pela Comissão',                           'Acessórias',            FALSE),
    ('SBR',     'Subemenda de Relator',                                      'Acessórias',            FALSE),
    ('SSP',     'Subemenda Substitutiva de Plenário',                        'Acessórias',            FALSE),
    ('RDF',     'Redação Final',                                             'Acessórias',            FALSE),
    ('ERD',     'Emenda de Redação',                                         'Acessórias',            FALSE),
    ('ERR',     'Errata',                                                    'Acessórias',            FALSE),
    ('ADD',     'Adendo',                                                    'Acessórias',            FALSE),

    -- 5. FISCALIZAÇÃO (Controle externo, CPIs, informações e ética)
    ('PFC',     'Proposta de Fiscalização e Controle',                       'Fiscalização',          FALSE),
    ('RIC',     'Requerimento de Informação',                                'Fiscalização',          FALSE),
    ('RCP',     'Requerimento de Instituição de CPI',                        'Fiscalização',          FALSE),
    ('SIT',     'Solicitação de Informação ao TCU',                          'Fiscalização',          FALSE),
    ('REP',     'Representação',                                             'Fiscalização',          FALSE),

    -- 6. PROCEDIMENTAIS
    ('REQ',     'Requerimento',                                              'Procedimentais',        FALSE),
    ('RPD',     'Requerimento Procedimental',                                'Procedimentais',        FALSE),
    ('RPDR',    'Requerimento Procedimental em Plenário',                    'Procedimentais',        FALSE),
    ('DTQ',     'Destaque',                                                  'Procedimentais',        FALSE),
    ('REC',     'Recurso',                                                   'Procedimentais',        FALSE),
    ('REM',     'Reclamação',                                                'Procedimentais',        FALSE),
    ('PIN',     'Proposta de Instrução Normativa',                           'Procedimentais',        FALSE),
    ('ATA',     'Ata de Reunião',                                            'Procedimentais',        FALSE),
    ('ATA-PRE', 'Ata Preparatória',                                          'Procedimentais',        FALSE),
    ('CON',     'Consulta',                                                  'Procedimentais',        FALSE),
    ('PROC',    'Processo Interno',                                          'Procedimentais',        FALSE),
    ('AA',      'Autógrafo',                                                 'Procedimentais',        FALSE),
    ('SAP',     'Solicitação de Audiência / Alteração Procedimental',        'Procedimentais',        FALSE),

    -- 7. COMUNICAÇÕES
    ('MSC',     'Mensagem do Poder Executivo',                               'Comunicações',          FALSE),
    ('MCN',     'Mensagem do Congresso Nacional',                            'Comunicações',          FALSE),
    ('MST',     'Mensagem do STF',                                           'Comunicações',          FALSE),
    ('TVR',     'Ato de Concessão e Renovação de Rádio e TV',                'Comunicações',          FALSE),
    ('AVN',     'Aviso',                                                     'Comunicações',          FALSE),
    ('CMC',     'Comunicação de Medida Cautelar',                            'Comunicações',          FALSE),
    ('DOC',     'Documento / Ofício',                                        'Comunicações',          FALSE),
    ('OF',      'Ofício',                                                    'Comunicações',          FALSE),
    ('INC',     'Indicação',                                                 'Comunicações',          FALSE),
    ('INA',     'Indicação de Autoridade',                                   'Comunicações',          FALSE),
    ('SUG',     'Sugestão Legislativa',                                      'Comunicações',          FALSE)
ON CONFLICT (sigla_tipo) DO UPDATE SET
    nome_proposicao = EXCLUDED.nome_proposicao,
    categoria       = EXCLUDED.categoria,
    produz_norma    = EXCLUDED.produz_norma;
