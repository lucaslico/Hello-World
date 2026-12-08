# ARCHITECTURE.md
## Proposta de arquitetura a partir das fontes disponíveis

**Base:** resultados da Fase 0 descritos em `DATA_SOURCES.md` e alterações da versão 1.1 da especificação (assinatura mensal com entrega via WhatsApp e inclusão da Região Sul).

## Resumo

A arquitetura parte de um fato medido na Fase 0: uma varredura completa exige cerca de 305 mil consultas, e a única fonte gratuita com cobertura ampla (Travelpayouts) trabalha com preços em cache. Por isso, a coleta foi dividida em três camadas com papéis diferentes. A varredura ampla usa a Travelpayouts para descobrir onde estão os preços baixos, a confirmação usa a SerpApi em tempo real apenas nas combinações candidatas, e uma amostragem de referência, também pela SerpApi, alimenta as estatísticas com dados não enviesados. O módulo de milhas nasce com a interface pronta e um adaptador manual, até que haja contrato com Buscamilhas ou Moblix. Na fase de validação, as oportunidades chegam ao responsável pela EasyGoing por um bot do Telegram, prontas para serem encaminhadas aos clientes; depois, a entrega passa a ser feita diretamente aos assinantes pelo WhatsApp.

---

## 1. Fluxo principal

```text
                 ┌──────────────────────────┐
                 │  Configuração (YAML + BD)│
                 │  origens, destinos,      │
                 │  janelas, orçamentos     │
                 └────────────┬─────────────┘
                              │
                 ┌────────────▼─────────────┐
                 │  Scheduler / Planejador  │
                 │  gera tarefas e respeita │
                 │  a cota de cada fonte    │
                 └──┬──────────┬─────────┬──┘
                    │          │         │
       ┌────────────▼──┐ ┌─────▼──────┐ ┌▼──────────────┐
       │ Camada 1      │ │ Camada 2   │ │ Camada 3      │
       │ Varredura     │ │ Confirmação│ │ Amostra de    │
       │ (Travelpayouts│ │ (SerpApi)  │ │ referência    │
       │  cache)       │ │            │ │ (SerpApi)     │
       └───────┬───────┘ └─────┬──────┘ └──────┬────────┘
               │               │               │
               └───────┬───────┴───────┬───────┘
                       │               │
              ┌────────▼───────┐ ┌─────▼─────────────┐
              │ Normalização,  │ │ Histórico imutável│
              │ câmbio (PTAX), │ │ (observações)     │
              │ deduplicação   │ └─────┬─────────────┘
              └────────────────┘       │
                              ┌────────▼──────────┐
                              │ Estatística e     │
                              │ Deal Score        │
                              └────────┬──────────┘
                                       │
                              ┌────────▼──────────┐
                              │ Curadoria e resumo│
                              │ por assinante     │
                              └────────┬──────────┘
                                       │
                              ┌────────▼──────────┐
                              │Telegram → WhatsApp│
                              └───────────────────┘
```

---

## 2. As três camadas de coleta

### Camada 1: varredura ampla (Travelpayouts)

A cada dia, o planejador consulta os 76 pares origem x região de destino na Travelpayouts, pedindo os menores preços por data de ida e volta dos próximos 12 meses. Como a fonte é gratuita e baseada em cache, essa camada cobre todo o espaço de datas a custo zero, mas seus preços são tratados como **indicativos**: ficam gravados com a idade informada pela fonte e nunca são enviados aos assinantes sem confirmação.

### Camada 2: confirmação em tempo real (SerpApi)

Uma combinação vira candidata quando o preço indicativo fica abaixo de um limiar configurável em relação ao histórico do par (por exemplo, abaixo do percentil 25 da própria Travelpayouts para o mesmo mês de viagem). As candidatas entram numa fila de prioridade, e a SerpApi confirma preço, companhias, escalas e condições tarifárias no Google Flights. Só uma tarifa confirmada pode virar oportunidade e entrar no resumo.

### Camada 3: amostra de referência (SerpApi)

Se as estatísticas fossem calculadas apenas com as confirmações, o histórico ficaria enviesado para baixo, porque só seriam confirmadas as combinações que já pareciam baratas. Por isso, uma parte fixa da cota da SerpApi é usada numa amostra regular e pré-definida de datas para cada par (por exemplo, toda semana, as mesmas posições relativas: ida em 30, 60, 90, 120, 180 e 270 dias, com permanências de 7 e 10 dias). É essa amostra que define os percentis usados na classificação de oportunidades.

### Fonte gratuita para as camadas 2 e 3

Com a decisão de priorizar fontes gratuitas (seção 23 da especificação), as camadas 2 e 3 passam a usar o Google Flights por chamada direta, rodando no PC, com ritmo inicial de uma consulta a cada 20 segundos (cerca de 2.900 por dia). A SerpApi fica como reserva no plano gratuito. Detalhes e regras em `FONTES_GRATUITAS.md`; o ritmo e as cotas de cada fonte ficam em `config/monitoring.yaml`.

### Distribuição sugerida da cota mensal (caso a SerpApi seja contratada)

Considerando o plano de 15.000 buscas da SerpApi (US$ 150 por mês):

| Uso | Buscas por mês | Observação |
|---|---|---|
| Amostra de referência | ~6.000 | 76 pares x ~80 consultas por mês |
| Confirmação de candidatas | ~7.500 | cerca de 250 por dia |
| Reserva (reconfirmação antes do envio e falhas) | ~1.500 | evita enviar preço com mais de algumas horas |

Os números são ajustáveis no arquivo de configuração e o planejador nunca ultrapassa a cota registrada para a fonte.

---

## 3. Início sem histórico

Nas primeiras semanas, a amostra de referência ainda não terá observações suficientes, e a especificação proíbe inventar médias. A proposta é tratar esse período de forma explícita:

1. Enquanto um grupo comparável não atingir o mínimo de observações, a classificação fica como "Dados históricos insuficientes".
2. Se a SerpApi retornar o bloco de histórico de preços do Google para a rota, ele pode ser armazenado como **referência externa**, sempre identificado com essa origem e nunca misturado às estatísticas próprias.
3. A distribuição dos preços em cache da Travelpayouts pode servir como referência secundária, também identificada como tal.

Com isso, o primeiro mês do produto já consegue destacar preços muito abaixo das referências externas, com a confiança estatística registrada de forma honesta.

---

## 4. Milhas

A interface de adaptador (`search_award_availability()`) é criada desde o início, com dois adaptadores:

- **Manual**: cadastro administrativo de disponibilidades observadas, com fonte, data e hora da verificação.
- **Fornecedor contratado** (Buscamilhas ou Moblix): implementado somente após contrato, ambiente de testes e validação real de cobertura.

O cálculo de custo efetivo por milheiro, a comparação com o preço em dinheiro e a simulação de transferências bonificadas não dependem de fornecedor e podem ser implementados e testados já na Fase 5.

## 5. Promoções

Os feeds RSS testados alimentam uma fila de **sinais** filtrados por regras determinísticas (palavras-chave e nomes de programas). Cada sinal aparece no painel administrativo com o link original, e uma pessoa cadastra a promoção depois de conferir a página oficial do programa. Nenhum texto dos blogs é republicado aos assinantes.

## 6. Produto de assinatura e entrega

### 6.1. Novas entidades

Além das tabelas da seção 11 da especificação:

| Tabela | Finalidade |
|---|---|
| `subscribers` | assinante, telefone, status da assinatura, data e origem do opt-in |
| `subscriber_preferences` | origens e destinos de interesse, preço máximo, interesse em milhas |
| `digests` | cada resumo gerado, com data, critérios e versão do algoritmo |
| `digest_items` | oportunidades incluídas em cada resumo |
| `deliveries` | envio por assinante, identificador da mensagem na Meta, status de entrega e custo estimado |
| `source_quotas` | cota e consumo de cada fonte por período |
| `promotion_signals` | itens dos feeds aguardando revisão |

### 6.2. Envio

O envio acontece em duas etapas.

**Etapa de validação (Telegram para o responsável).** O bot do Telegram envia ao responsável pela EasyGoing as oportunidades confirmadas, já formatadas para serem encaminhadas sem edição a clientes ou a grupos de WhatsApp. Cada mensagem traz o horário da última confirmação do preço. Esse é o mesmo modelo usado hoje pelos concorrentes brasileiros, que publicam manualmente em grupos silenciosos de WhatsApp (ver `PESQUISA_MERCADO.md`), e permite validar a qualidade dos alertas antes de automatizar a entrega.

**Etapa de escala (WhatsApp para o assinante).** O sistema gera um resumo por assinante a partir das suas preferências (por exemplo, quem mora em Curitiba recebe as oportunidades saindo de CWB e de cidades próximas configuradas). Antes do envio, cada tarifa é reconfirmada se a última confirmação tiver passado de um limite configurável. O envio usa modelos aprovados pela Meta na Cloud API. Uma alternativa intermediária, sem custo por mensagem, é manter um grupo silencioso de WhatsApp por região de saída, alimentado pelas mensagens do Telegram.

Nas duas etapas, a deduplicação impede que a mesma oportunidade seja reenviada sem mudança relevante de preço ou disponibilidade, e o Telegram também recebe os alertas internos de operação (falhas de integração e cota esgotada).

---

## 7. Stack

A stack da especificação foi mantida, com duas simplificações para a primeira versão:

- **Sem Redis no início**: a fila de tarefas fica numa tabela do PostgreSQL com bloqueio por linha (`SELECT ... FOR UPDATE SKIP LOCKED`), executada por um worker com APScheduler. O volume previsto (algumas centenas de chamadas pagas por dia) não justifica outro serviço.
- **Painel administrativo antes do dashboard completo**: as telas de configuração, revisão de sinais de promoção e cadastro manual de milhas vêm primeiro, porque são necessárias para operar; o dashboard em React com filtros e históricos vem depois.

Componentes: Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Alembic, APScheduler, httpx, pytest, Docker Compose e, na etapa de painel, React.

---

## 8. Plano de fases revisado

| Fase | Conteúdo | Depende de |
|---|---|---|
| 0b | Testes reais de cobertura da Travelpayouts e da SerpApi; pedido de proposta à Buscamilhas e à Moblix | Contas nas duas fontes |
| 1 | Infraestrutura, modelos, migrações, configuração de aeroportos (incluindo Sul) e destinos | - |
| 2 | Gerador de combinações, planejador com cotas, fila em PostgreSQL | Fase 1 |
| 3 | Adaptadores Travelpayouts e SerpApi, PTAX, histórico imutável | Fase 0b aprovada |
| 4 | Estatística, amostra de referência, Deal Score versionado | Fase 3 com algumas semanas de dados |
| 5 | Calculadora de milhas, cadastro de promoções, fila de sinais RSS, adaptador manual de milhas | Fase 1 |
| 6a | Envio das oportunidades confirmadas pelo bot do Telegram, em formato pronto para encaminhar | Bot do Telegram criado |
| 6b | Assinantes, preferências e envio via WhatsApp Cloud API | Validação concluída, empresa verificada na Meta e modelos aprovados |
| 7 | Dashboard completo e relatórios históricos | Fase 4 |
| 8 | Operação contínua, backups, monitoramento e revisão de custos | - |
| Paralela | Adaptador de milhas de fornecedor contratado | Contrato assinado |

As fases 1, 2 e 5 podem começar sem nenhuma credencial, então o desenvolvimento não precisa esperar as respostas comerciais.
