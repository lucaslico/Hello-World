# DATA_SOURCES.md
## Fase 0: investigação técnica das fontes de dados

**Data da investigação:** 08/12/2026
**Escopo:** passagens em dinheiro, disponibilidade em milhas (LATAM Pass, Smiles, Azul Fidelidade), promoções dos programas, câmbio, calendário de feriados e entrega via WhatsApp.

## Resumo

Nenhum dos três programas de fidelidade (LATAM Pass, Smiles e Azul Fidelidade) oferece API pública ou documentada para consulta de disponibilidade de resgate. As alternativas existentes são intermediários brasileiros (Buscamilhas e Moblix), que vendem acesso B2B sob consulta comercial, e o seats.aero, cujo uso comercial depende de aprovação por escrito e que não cobre LATAM Pass diretamente. Por isso, o módulo de milhas não pode ser implementado de imediato sem contrato com algum fornecedor.

Para tarifas em dinheiro, o cenário mudou bastante em 2026: o Amadeus Self-Service foi desligado em 17/07/2026, o Kiwi Tequila e o Skyscanner só aceitam parceiros B2B aprovados e o Duffel exige cadastro comercial. As duas fontes viáveis para começar já são a **SerpApi (Google Flights)**, paga e com preço público, e a **Travelpayouts (Aviasales Data API)**, gratuita e baseada em cache de buscas de usuários. Como o volume total de combinações (cerca de 305 mil consultas por varredura completa) é muito maior do que qualquer plano acessível comporta, a estratégia proposta combina a Travelpayouts para a varredura ampla com a SerpApi para confirmar, em tempo real, apenas as combinações candidatas.

Câmbio (PTAX do Banco Central) e feriados nacionais (BrasilAPI) foram testados com sucesso hoje e podem ser integrados imediatamente, sem custo.

Para o WhatsApp, a única via oficial automatizável é a WhatsApp Business Platform (Cloud API), que envia mensagens individuais com cobrança por mensagem de modelo de marketing. Canais e Comunidades não possuem API oficial de publicação, e a API de Grupos é limitada a 8 participantes, o que a torna inadequada para distribuição a assinantes.

---

## 1. Volume de pesquisa (base para todas as decisões)

| Parâmetro | Valor |
|---|---|
| Origens (Sudeste 7, Nordeste 10, Sul 5) | 22 aeroportos |
| Origens agrupadas por cidade (SAO = GRU+CGH+VCP, RIO = GIG+SDU) | 19 grupos |
| Destinos (MCO, LAX, JFK+EWR, CDG+ORY) | 4 regiões, 6 aeroportos |
| Pares origem x região de destino | 19 x 4 = 76 |
| Datas de ida em 12 meses | ~365 |
| Permanências de 5 a 15 dias | 11 |
| Combinações de datas por par | ~4.015 |
| **Consultas para uma varredura completa** | **~305.000** |
| Consultas sem agrupar aeroportos (22 x 6 x 4.015) | ~530.000 |

Esse número inviabiliza a varredura completa em tempo real com qualquer API paga de preço acessível. O plano de 30.000 buscas mensais da SerpApi, por exemplo, cobriria cerca de 10% de uma única varredura por mês. A arquitetura precisa, portanto, de uma camada barata de varredura ampla e de uma camada cara de confirmação seletiva.

---

## 2. Matriz de fontes

Legenda de status:
- **Testado**: chamada real executada nesta investigação com resultado verificado.
- **Pendente de credencial**: a fonte existe e responde, mas o teste real depende de conta ou chave.
- **Pendente comercial**: depende de contato com o fornecedor.
- **Descartado**: inviável para o projeto neste momento.

### 2.1. Tarifas em dinheiro

| Fonte | API | Autenticação | Custo | Limites | Cobertura | Atualização | Confiabilidade | Restrições | Status |
|---|---|---|---|---|---|---|---|---|---|
| **SerpApi (Google Flights)** | Sim, documentada | Chave de API | Gratuito 250 buscas/mês; US$ 25 (1.000); US$ 75 (5.000); US$ 150 (15.000); US$ 275 (30.000); US$ 725 (100.000) | Vazão por hora de ~20% do volume do plano; buscas não acumulam | Tudo o que o Google Flights exibe, incluindo cias brasileiras e estrangeiras | Tempo real (consulta ao Google no momento da chamada) | Alta para preços; o Google Flights é uma das bases mais completas | Google não oferece API oficial de Flights; a SerpApi assume o risco jurídico ("U.S. Legal Shield"). Revisar termos para uso em produto pago | Pendente de credencial |
| **Travelpayouts (Aviasales Data API)** | Sim, documentada (`/aviasales/v3/get_latest_prices` e outros) | Token de afiliado | Gratuita | Não publicados de forma clara; recomendação de cache de 24 h | Depende do que usuários da Aviasales pesquisaram no mercado escolhido; cobertura de rotas brasileiras precisa ser medida | Cache de 2 a 7 dias, conforme o tipo de consulta | Média: preços são indicativos e podem estar desatualizados | Exige cadastro no programa de afiliados; dados devem ser apresentados com link de afiliado. A API de busca em tempo real só é liberada para projetos com 50 mil usuários ativos por mês | Pendente de credencial (endpoint respondeu 401 sem token) |
| Duffel | Sim | Chave, após cadastro comercial | Sem preço público para buscas; cobranças associadas a reservas | Não publicados | Conteúdo NDC e GDS de várias cias | Tempo real | Alta | Produto voltado a quem vende passagens; uso apenas para pesquisa precisa ser negociado | Pendente comercial (baixa prioridade) |
| Amadeus Self-Service | Desligada | - | - | - | - | - | - | Portal self-service encerrado em 17/07/2026; apenas Enterprise, sob contrato | Descartado |
| Kiwi.com Tequila | Restrita | Parceiro B2B aprovado | Receita compartilhada em reservas | - | Boa para combinações low cost | Tempo real | Alta | Cadastro self-service fechado; exige produto de viagem já em operação | Descartado no MVP |
| Skyscanner Travel API | Restrita | Parceiro aprovado | Sem cobrança por chamada para aprovados | 100 criações de busca/min | Ampla | Tempo real | Alta | Exige empresa estabelecida (fontes de terceiros citam 100 mil usuários ativos por mês) e proíbe cache e redistribuição | Descartado no MVP |
| Bibliotecas não oficiais do Google Flights (fast-flights e similares) | Não oficial | Nenhuma | Gratuita | Bloqueios imprevisíveis | Igual ao Google Flights | Tempo real | Baixa: dependem de endpoint interno não documentado | Scraping frágil, contrário ao princípio da seção 7.4 da especificação | Descartado |

### 2.2. Milhas

| Fonte | API | Autenticação | Custo | Cobertura | Atualização | Restrições | Status |
|---|---|---|---|---|---|---|---|
| LATAM Pass (oficial) | Não existe API pública | - | - | - | - | Sem integração autorizada conhecida | Indisponível |
| Smiles (oficial) | Não existe API pública | - | - | - | - | Sem integração autorizada conhecida | Indisponível |
| Azul Fidelidade (oficial) | Não existe API pública | - | - | - | - | Sem integração autorizada conhecida | Indisponível |
| **Buscamilhas** | Sim, B2B | Contrato | Sob consulta (comercial@buscamilhas.com) | Declara LATAM Pass, Smiles e Azul Fidelidade, além de tarifas das cias nacionais | Declara consulta em tempo real nos sites das cias | Termos e limites desconhecidos até o contato comercial; a fornecedora consulta os sites das cias, o que transfere a ela o risco de bloqueio | Pendente comercial |
| **Moblix** | Sim, B2B (documentação de API de voos e milhas) | Contrato | Sob consulta | Documentação lista GOL/Smiles, LATAM/LATAM Pass, Azul/Azul Fidelidade, Livelo e TAP | Tempo real (declarado) | Documentação pública antiga (cerca de 5 anos); confirmar se continua vigente | Pendente comercial |
| seats.aero | Sim (Partner API) | Chave do assinante Pro | Pro US$ 12,99/mês (reajuste anunciado para 09/11/2026) | Não cobre LATAM Pass diretamente; cobertura de Smiles e Azul não confirmada em fonte oficial | Cache de buscas do próprio serviço | Uso comercial exige aprovação por escrito, com preço não publicado | Pendente comercial (baixa prioridade) |

### 2.3. Promoções e eventos dos programas

| Fonte | Tipo | Custo | Observação | Status |
|---|---|---|---|---|
| Páginas oficiais dos programas e bancos | HTML sem formato estruturado | Gratuito | Sem API ou feed oficial identificado; leitura automática seria scraping de página promocional, que muda a cada campanha | Cadastro manual |
| Feed RSS do Melhores Destinos (`/feed`) | RSS estruturado | Gratuito | Respondeu 200 com `application/rss+xml` em 08/12/2026; mistura promoções com notícias gerais | Testado (uso como sinal) |
| Feed RSS do Passageiro de Primeira (`/feed/`) | RSS estruturado | Gratuito | Respondeu 200 com `application/rss+xml` em 08/12/2026; cobre transferências bonificadas com frequência | Testado (uso como sinal) |

O uso proposto para os feeds é apenas de **sinal para revisão manual**: um filtro determinístico por palavras-chave (por exemplo "bônus", "transferência", "bonificada", "compra de milhas", nomes dos programas) gera itens numa fila do painel administrativo, e uma pessoa confirma os dados na página oficial antes de cadastrar a promoção. O conteúdo dos blogs não deve ser republicado aos assinantes, porque é material editorial de terceiros.

### 2.4. Dados de apoio

| Fonte | Uso | Custo | Teste realizado | Status |
|---|---|---|---|---|
| Banco Central, PTAX (OData em olinda.bcb.gov.br) | Câmbio USD e EUR para BRL | Gratuito, sem autenticação | `CotacaoMoedaPeriodo` para USD e EUR entre 01/12 e 07/12/2026 retornou boletins de abertura, intermediários e fechamento (ex.: USD venda 5,5648 em 01/12/2026 10:08) | Testado |
| BrasilAPI, feriados (`/api/feriados/v1/{ano}`) | Calendário de feriados nacionais | Gratuito, sem autenticação | Retornou os feriados de 2027, incluindo Carnaval em 08 e 09/02/2027 | Testado |
| Cadastro próprio | Férias escolares, alta temporada, feriados estaduais | - | Não existe fonte nacional única para férias escolares; manter calendário configurável em YAML | Manual |

### 2.5. Entrega via WhatsApp

| Opção | Automatizável | Custo | Limitações | Avaliação |
|---|---|---|---|---|
| **WhatsApp Business Platform (Cloud API)**, mensagens individuais com modelo | Sim, API oficial | Cobrança por mensagem entregue. Referência de terceiros para o Brasil em 2026: cerca de US$ 0,07 por mensagem de marketing e US$ 0,008 por mensagem de utilidade. Meta anunciou cobrança em BRL para o Brasil no segundo semestre de 2026 | Exige empresa verificada no Meta Business, número dedicado, opt-in do assinante e modelos aprovados. Fora da janela de 24 h só é possível enviar modelos | Recomendada |
| Cloud API, Groups API | Sim | Igual à anterior | Máximo de 8 participantes por grupo e exige Official Business Account | Inadequada para assinantes |
| Canal do WhatsApp | Não (sem API oficial de publicação) | Gratuito | Postagem manual; canal é público por link, então não restringe o conteúdo a quem paga | Apenas vitrine gratuita |
| Comunidade com grupo de avisos | Não | Gratuito | Postagem manual; controle de acesso feito à mão | Possível para piloto pequeno |
| Bibliotecas não oficiais (WhatsApp Web automatizado) | Tecnicamente sim | Gratuito | Violam os termos do WhatsApp e levam a banimento do número | Descartada |

**Estimativa de custo de envio pela Cloud API**, usando a referência de US$ 0,07 por mensagem de marketing: com 1.000 assinantes e 8 envios por mês, seriam 8.000 mensagens, ou cerca de US$ 560 mensais. Agrupar as oportunidades num resumo por envio, em vez de uma mensagem por oportunidade, é a principal alavanca de custo. A categoria efetiva (marketing ou utilidade) é definida pela Meta na aprovação do modelo, e os valores precisam ser confirmados na tabela oficial vigente antes da precificação da assinatura.

---

## 3. Respostas às oito perguntas da seção 21

**1. Quais fontes permitem pesquisar passagens em dinheiro?**
SerpApi (Google Flights) em tempo real e Travelpayouts (Aviasales Data API) com preços em cache. Duffel, Kiwi Tequila e Skyscanner também permitem, mas dependem de aprovação comercial.

**2. Quais fontes permitem pesquisar emissões com milhas?**
Nenhum programa oferece API oficial. Buscamilhas e Moblix declaram cobertura dos três programas via contrato B2B. O seats.aero tem API, mas não cobre LATAM Pass diretamente e exige aprovação para uso comercial.

**3. Quais fontes permitem acompanhar promoções?**
Não há fonte estruturada oficial. Os feeds RSS de blogs especializados funcionam como sinal, e a confirmação precisa ser manual, na página oficial do programa.

**4. Quais possuem APIs oficiais ou integrações documentadas?**
SerpApi, Travelpayouts, Duffel, Banco Central (PTAX), BrasilAPI e WhatsApp Cloud API. Buscamilhas e Moblix possuem documentação para clientes.

**5. Quais possuem custos?**
SerpApi (a partir de US$ 25/mês, com plano gratuito de 250 buscas), WhatsApp Cloud API (por mensagem), Buscamilhas e Moblix (sob consulta), seats.aero (assinatura mais aprovação comercial) e Duffel (sob consulta). Travelpayouts, PTAX, BrasilAPI e feeds RSS são gratuitos.

**6. Quais limitações técnicas existem?**
O volume de 305 mil combinações por varredura excede qualquer plano acessível de busca em tempo real. A Travelpayouts tem dados defasados de até 7 dias e cobertura irregular em rotas pouco pesquisadas. Não há disponibilidade de milhas sem fornecedor contratado. O WhatsApp exige empresa verificada, opt-in e modelos aprovados.

**7. Quais integrações podem ser implementadas imediatamente?**
PTAX, BrasilAPI e leitura dos feeds RSS (já testados). Travelpayouts e SerpApi assim que as contas forem criadas, porque ambas têm cadastro self-service.

**8. Quais dependem de alternativas ou intervenção manual?**
Milhas (até haver contrato com Buscamilhas ou Moblix), cadastro de promoções (sempre com confirmação humana), calendário de férias escolares e envio por Canal ou Comunidade do WhatsApp, caso a Cloud API não seja adotada.

---

## 4. Testes reais pendentes (próximo passo da Fase 0)

A especificação exige que a cobertura de cada fonte seja comprovada com testes reais. Os testes abaixo dependem de credenciais e devem gerar um relatório de cobertura antes da Fase 1 avançar para o coletor:

1. **Travelpayouts**: para os 76 pares origem x região, medir quantos retornam algum preço nos próximos 12 meses, com que idade média do dado e em quantas datas distintas. O critério de aprovação sugerido é cobertura de pelo menos 60% dos pares principais (capitais do Sudeste e Sul para os quatro destinos).
2. **SerpApi**: com o plano gratuito (250 buscas), executar uma amostra de cerca de 40 pares e datas, conferindo preço em BRL, companhias, escalas, condições de bagagem e o bloco de histórico de preços do Google ("price insights"), caso ele seja retornado para essas rotas.
3. **Comparação cruzada**: para as mesmas datas, comparar o preço da Travelpayouts com o da SerpApi, para medir a defasagem do cache e calibrar quando um preço de cache vale uma confirmação.
4. **Buscamilhas e Moblix**: solicitar proposta comercial, ambiente de testes, limites de consulta e termos de redistribuição dos dados aos assinantes.

---

## 5. Fontes consultadas

- Amadeus, encerramento do Self-Service: https://amadeus.com/en/industry-messaging/statement-regarding-amadeus-for-developers-portal e https://skift.com/2026/09/03/amadeus-brings-travel-tech-into-claude/
- Duffel: https://duffel.com/pricing
- SerpApi, planos: https://serpapi.com/pricing e https://serpapi.com/high-volume
- Travelpayouts, Data API: https://support.travelpayouts.com/hc/en-us/articles/203956163 e https://support.travelpayouts.com/hc/en-us/articles/30565016140434
- Kiwi.com Tequila: https://media.kiwi.com/articles-and-interviews/better-for-business-kiwi-com-takes-a-new-approach-to-partnerships/
- Skyscanner Travel API: https://skyscannerpartnersupport.zendesk.com/hc/en-us/articles/4687312848797-Which-services-can-I-access-and-what-are-the-rate-limits
- seats.aero: https://docs.seats.aero/article/68-seatsaero-pro-api-access-limits-and-usage, https://seats.aero/terms, https://docs.seats.aero/article/80-does-seats-aero-support-latam-or-latam-pass-awards e https://upgradedpoints.com/news/seats-aero-price-increase
- Buscamilhas: https://buscamilhas.com/api-passagens-aereas/
- Moblix: https://suporte.moblix.com.br/hc/pt-br/articles/360037571914-Documenta%C3%A7%C3%A3o-da-API-de-Voos-e-Milhas-Flights-and-Loyalty-Program-API
- fast-flights (não oficial): https://github.com/AWeirdDev/flights
- Banco Central, PTAX: https://dadosabertos.bcb.gov.br/dataset/dolar-americano-usd-todos-os-boletins-diarios/resource/061ad7c7-0228-4c33-92ff-b6b3aa0235d2
- BrasilAPI: https://brasilapi.com.br/docs
- WhatsApp, preços: https://developers.facebook.com/docs/whatsapp/pricing e https://help.manychat.com/hc/en-us/articles/14281380243740
- WhatsApp, Groups API: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/
- WhatsApp, envio de mensagens: https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages
