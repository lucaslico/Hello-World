# CUSTOS.md
## Estimativa de custo mensal com dados e operação

**Data:** 08/12/2026
**Câmbio usado:** US$ 1 = R$ 5,56 (PTAX de venda do Banco Central em 01/12/2026). Compras em dólar no cartão também pagam IOF, estimado aqui em cerca de 3,5%.

## Resumo

O único custo relevante com dados de passagens em dinheiro é a SerpApi, porque a Travelpayouts, o câmbio do Banco Central e o calendário de feriados são gratuitos. Com o servidor incluído, a operação fica entre **R$ 180 e R$ 1.700 por mês**, conforme a quantidade de buscas em tempo real contratada. O cenário recomendado para operar com qualidade custa **cerca de R$ 960 por mês**, valor coberto por aproximadamente **32 assinantes a R$ 30**, que é o meio da faixa de preço praticada no mercado brasileiro (ver `PESQUISA_MERCADO.md`). Para a fase de validação, em que você recebe os alertas no Telegram e encaminha manualmente, o cenário enxuto de **cerca de R$ 530 por mês** é suficiente.

---

## 1. Itens de custo

| Item | Custo | Observação |
|---|---|---|
| SerpApi (Google Flights em tempo real) | US$ 0 a US$ 275 por mês | Único custo variável de dados; planos na tabela abaixo |
| Travelpayouts | Gratuito | Varredura ampla com preços em cache |
| PTAX (Banco Central) e BrasilAPI | Gratuito | Câmbio e feriados |
| Telegram (bot) | Gratuito | Canal da fase de validação |
| Servidor para rodar o sistema 24 h | R$ 40 a R$ 150 por mês (estimativa) | Máquina pequena com 2 vCPU e 4 GB de memória; valor exato depende do provedor escolhido |
| WhatsApp Cloud API (fase posterior) | Cerca de R$ 0,40 por mensagem de marketing | Referência de terceiros de US$ 0,0718 por mensagem no Brasil; confirmar na tabela oficial da Meta |
| Fornecedor de milhas (Buscamilhas ou Moblix) | Sob consulta | Só entra depois de proposta comercial |

## 2. Cenários de SerpApi

| Cenário | Plano SerpApi | Buscas por mês | Custo SerpApi em R$ (com IOF) | Total com servidor | O que o sistema consegue fazer |
|---|---|---|---|---|---|
| Teste de cobertura | Free | 250 | R$ 0 | R$ 0 (roda nesta sessão) | Apenas a Fase 0b: medir cobertura e qualidade dos dados |
| Mínimo | Starter, US$ 25 | 1.000 | ~R$ 144 | ~R$ 180 a R$ 290 | Cerca de 33 confirmações por dia. Sem amostra de referência própria, então a classificação depende de referências externas |
| **Enxuto (validação)** | Developer, US$ 75 | 5.000 | ~R$ 432 | **~R$ 470 a R$ 580** | Amostra de referência de cerca de 30 consultas por par ao mês e cerca de 80 confirmações por dia |
| **Recomendado** | Production, US$ 150 | 15.000 | ~R$ 863 | **~R$ 900 a R$ 1.010** | Amostra de cerca de 80 consultas por par ao mês, 250 confirmações por dia e reconfirmação antes de cada envio |
| Ampliado | Big Data, US$ 275 | 30.000 | ~R$ 1.582 | ~R$ 1.620 a R$ 1.730 | Permite acrescentar destinos e aeroportos do Sul sem perder frequência |

As buscas não acumulam de um mês para o outro, e o plano pode ser trocado mensalmente. Por isso, a recomendação é subir de cenário apenas quando houver assinantes pagando.

## 3. Ponto de equilíbrio

Considerando o meio de cada faixa de servidor:

| Cenário | Custo mensal aproximado | Assinantes a R$ 20 | Assinantes a R$ 30 | Assinantes a R$ 40 |
|---|---|---|---|---|
| Enxuto | R$ 530 | 27 | 18 | 14 |
| Recomendado | R$ 960 | 48 | 32 | 24 |
| Ampliado | R$ 1.680 | 84 | 56 | 42 |

Quando o envio passar para a WhatsApp Cloud API, cada assinante acrescenta um custo proporcional ao número de mensagens. Com 8 resumos por mês, seriam cerca de **R$ 3,20 por assinante**, o que representa pouco mais de 10% de uma assinatura de R$ 30. Taxas da plataforma de pagamento e impostos não estão incluídos nesta conta.

## 4. Sequência sugerida

1. **Agora:** plano Free da SerpApi e Travelpayouts para o teste de cobertura (custo zero).
2. **Validação com você recebendo no Telegram:** cenário Enxuto.
3. **A partir de cerca de 30 assinantes pagantes:** cenário Recomendado.
4. **Expansão de destinos ou origens:** cenário Ampliado.

## Fontes

- SerpApi, planos: https://serpapi.com/pricing e https://serpapi.com/high-volume
- WhatsApp, preços: https://developers.facebook.com/docs/whatsapp/pricing e https://help.manychat.com/hc/en-us/articles/14281380243740
- Câmbio: PTAX do Banco Central, consultado nesta investigação
