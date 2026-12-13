# PESQUISA_MERCADO.md
## Serviços parecidos: quem vende, como entrega e quanto cobra

**Data da pesquisa:** 08/12/2026
**Atenção:** os preços foram coletados nas páginas públicas de cada serviço e em matérias de 2026. Algumas páginas são antigas e muitos valores são promocionais, então convém conferir cada um antes de usar como referência de precificação.

## Resumo

No Brasil, os serviços pagos de alerta de passagens cobram entre **R$ 15 e R$ 60 por mês**, com a maior parte concentrada entre R$ 20 e R$ 40, e quase todos oferecem desconto para planos trimestrais, semestrais ou anuais. A entrega dominante é o **grupo de WhatsApp "silencioso"**, no qual só os administradores publicam e o número informado na compra é adicionado ao grupo. Quase todos também mantêm um grupo ou canal gratuito com menos alertas, que funciona como vitrine para a versão paga. Os serviços americanos e europeus cobram entre US$ 49 e US$ 199 por ano e entregam principalmente por e-mail e aplicativo.

Nenhum dos serviços brasileiros encontrados mostra publicamente uma referência estatística de preço (por exemplo, "este valor está 35% abaixo da mediana dos últimos meses") nem compara de forma explícita o preço em dinheiro com o custo real das milhas. Esses dois pontos, somados à personalização por cidade de origem, são os diferenciais mais claros para a EasyGoing.

---

## 1. Brasil

| Serviço | Foco | Entrega | Preço encontrado |
|---|---|---|---|
| Passageiro de Primeira, Mundo VIP | Executiva e primeira classe, com milhas | Grupo de WhatsApp; o número da compra é adicionado ao grupo | R$ 55,90 a R$ 59,90 no mensal; cerca de R$ 40,90 por mês no anual à vista |
| Passageiro de Primeira, grupos gratuitos | Alertas gerais em menor quantidade | Grupo e canal de WhatsApp | Gratuito (vitrine para o pago) |
| Pontos pra Voar, grupo de alertas | Milhas e dinheiro | Grupos silenciosos de WhatsApp, também com versão gratuita | R$ 36,71 no mensal; R$ 32,95 por mês no trimestral; R$ 27,77 por mês no anual |
| Comunidade VMM | Passagens com milhas | Comunidade e grupos | R$ 29,90 no mensal; R$ 390 no anual |
| Safe Milhas, Radar e Grupo VIP | Milhas e dinheiro | Radar no site e grupo VIP | R$ 20 por mês no semestral (R$ 120 no Pix) |
| Embarque Econômico | Passagens baratas | Grupo, com pagamento pela Hubla | R$ 40 por mês |
| Alertas Executivas | Executiva | Grupo | R$ 57,90 por mês (preço promocional) |
| voaBarato | Passagens baratas | Grupo de WhatsApp gratuito, com plano pago | R$ 15 no mensal, menor nos planos longos |
| Promo Viagem JP | Saídas de João Pessoa e Recife | Grupo de alertas | R$ 15,90 no mensal; R$ 39,90 no trimestral; garantia de 7 dias |
| Melhores Destinos | Promoções gerais | Aplicativo com alertas, canal no Telegram, e-mail e redes sociais | Gratuito |

### O que se repete entre eles

1. **WhatsApp em grupo, e não em mensagem individual.** O assinante entra num grupo onde só a equipe publica. Isso não usa a API oficial de mensagens individuais e não tem custo por mensagem, mas exige gestão manual de quem entra e sai do grupo quando a assinatura vence.
2. **Modelo gratuito e pago lado a lado.** O grupo gratuito recebe uma parte dos alertas e serve de prova do serviço.
3. **Desconto nos planos longos.** Na maioria dos casos, o anual sai de 20% a 30% mais barato por mês que o mensal.
4. **Segmentação simples.** Os grupos se dividem por tipo de alerta (econômica, executiva, milhas) e, em casos como o Promo Viagem JP, por região de saída.

## 2. Exterior

| Serviço | Entrega | Preço |
|---|---|---|
| Going | E-mail e aplicativo | Plano gratuito limitado; Premium cerca de US$ 49 por ano; Elite US$ 199 por ano |
| Dollar Flight Club | E-mail e aplicativo | Premium US$ 69 por ano; Premium+ US$ 99 por ano |
| Thrifty Traveler | E-mail e aplicativo | Premium US$ 129,99 por ano; Premium+ US$ 189,99 por ano (valores após reajuste de março de 2026) |
| Jack's Flight Club | E-mail e aplicativo | Cerca de US$ 60 por ano nos EUA; £ 48 por ano no Reino Unido |

Os serviços de fora vendem principalmente planos anuais, separam o cliente por aeroporto de origem e destacam o quanto o preço está abaixo do normal da rota.

## 3. Implicações para a EasyGoing

1. **Preço:** uma assinatura entre R$ 25 e R$ 35 por mês, com anual em torno de R$ 20 a R$ 25 por mês, fica no meio do mercado. Pelo cálculo de `CUSTOS.md`, cerca de 32 assinantes a R$ 30 pagam o cenário recomendado de dados.
2. **Entrega na validação:** o seu plano de receber no Telegram e encaminhar manualmente é o mesmo modelo que o mercado usa hoje, porque os concorrentes publicam manualmente em grupos silenciosos. O sistema pode gerar a mensagem já formatada para ser encaminhada sem edição.
3. **Entrega em escala:** quando a personalização por cidade de origem for importante, a API oficial de mensagens individuais passa a fazer sentido, com custo de cerca de R$ 3,20 por assinante ao mês. Até lá, um grupo silencioso por região de saída (Sudeste, Nordeste e Sul) reproduz boa parte dessa personalização sem custo de envio.
4. **Diferenciais possíveis:** referência histórica explícita em cada alerta, horário da última confirmação do preço, comparação entre dinheiro e milhas com o custo do milheiro declarado e cobertura de cidades do Nordeste e do Sul que os grandes grupos atendem pouco.
5. **Vitrine gratuita:** um canal ou grupo gratuito com uma fração dos alertas segue o padrão do mercado e ajuda a converter assinantes.

## Fontes

- Passageiro de Primeira, grupos de alerta: https://passageirodeprimeira.com/grupos-de-alerta/ e https://passageirodeprimeira.com/novidade-chegou-o-grupo-de-alertas-do-pp-para-executiva-e-primeira-classe/
- Alertas de Viagem do PP: https://alertas.passageirodeprimeira.com/
- Pontos pra Voar, grupos: https://pontospravoar.com/grupos-silenciosos-e-gratis-as-melhores-ofertas-no-seu-celular/
- Farejador de Milhas: https://farejadordemilhas.com.br/posts/promocao-de-43-para-alertas-de-passagens-baratas
- Comunidade VMM: https://www.comunidadevmm.com.br/
- Safe Milhas: https://safemilhas.com.br/radar
- Embarque Econômico: https://embarqueeconomico.com/
- Alertas Executivas: https://alertasexecutivas.com.br/
- voaBarato: https://voabarato.com.br/
- Promo Viagem JP: https://www.promoviagemjp.com/
- Melhores Destinos no Telegram: https://www.melhoresdestinos.com.br/telegram-promocoes-passagens.html
- Comparativos internacionais: https://thriftynomads.com/flight-deal-subscriptions/, https://thepointsparty.com/articles/thrifty-traveler-vs-dollar-flight-club e https://comparesubscriptions.com/points/is-going-premium-worth-it-2026
