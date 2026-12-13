# EASYGOING FLIGHT MONITOR
## Especificação Técnica e Plano de Implementação

**Projeto:** EasyGoing Flight Monitor  
**Versão:** 1.0  
**Objetivo:** Monitoramento automatizado de oportunidades de passagens aéreas em dinheiro e milhas, com identificação determinística de bons negócios.

---

# 1. VISÃO GERAL DO PROJETO

Desenvolver um sistema de monitoramento contínuo de passagens aéreas, capaz de pesquisar diferentes combinações de origem, destino e datas, comparando tarifas comerciais e emissões com milhas.

O sistema deverá construir uma base histórica própria, identificar padrões de preços e determinar automaticamente quando uma passagem representa uma oportunidade de compra.

O projeto não deverá depender de qualquer LLM, inteligência artificial generativa ou interpretação probabilística de linguagem.

Toda a lógica deverá ser implementada por código convencional, regras matemáticas, consultas estruturadas, APIs e algoritmos determinísticos.

O sistema deverá funcionar localmente ou em infraestrutura online, preferencialmente utilizando Docker para facilitar a migração.

## Objetivos principais

1. Encontrar passagens aéreas baratas em dinheiro.
2. Encontrar oportunidades de emissão com milhas.
3. Monitorar promoções de transferência bonificada de pontos.
4. Monitorar promoções de compra de milhas.
5. Calcular o custo efetivo de cada emissão em reais.
6. Construir uma base histórica de preços e disponibilidade.
7. Identificar estatisticamente bons negócios.
8. Enviar alertas automáticos quando oportunidades forem encontradas.
9. Permitir expansão futura para novas companhias, programas e destinos.

# 2. ESCOPO INICIAL

## 2.1. Aeroportos de origem

O monitoramento inicial deverá contemplar as regiões Sudeste e Nordeste do Brasil.

Lista inicial configurável:

**Sudeste**
- GRU – São Paulo/Guarulhos
- CGH – São Paulo/Congonhas
- VCP – Campinas
- GIG – Rio de Janeiro/Galeão
- SDU – Rio de Janeiro/Santos Dumont
- CNF – Belo Horizonte/Confins
- VIX – Vitória

**Nordeste**
- SSA – Salvador
- REC – Recife
- FOR – Fortaleza
- NAT – Natal
- JPA – João Pessoa
- MCZ – Maceió
- AJU – Aracaju
- THE – Teresina
- SLZ – São Luís
- IOS – Ilhéus

A lista deverá ser configurável, permitindo adicionar ou remover aeroportos sem alterar o código.

Os aeroportos deverão ser cadastrados individualmente, inclusive quando duas cidades possuírem mais de um aeroporto.

## 2.2. Destinos

O sistema deverá trabalhar inicialmente com quatro regiões de destino.

**Orlando**
- MCO – Orlando International Airport

**Califórnia**
- LAX – Los Angeles International Airport

**Nova York**
- JFK – John F. Kennedy International Airport
- EWR – Newark Liberty International Airport

**Paris**
- CDG – Charles de Gaulle Airport
- ORY – Orly Airport

Os destinos deverão possuir uma identificação de região, permitindo agrupar diferentes aeroportos sob uma mesma cidade ou região.

Exemplo:

Uma pesquisa para Nova York deverá considerar JFK e EWR, consolidando os resultados sob o destino NYC.

A pesquisa por Califórnia deverá começar com LAX, mas permitir a inclusão futura de outros aeroportos.

# 3. PROGRAMAS DE FIDELIDADE

O monitoramento inicial deverá contemplar:

- LATAM Pass
- Smiles
- Azul Fidelidade

Cada programa deverá possuir um módulo independente de integração.

O sistema deverá distinguir claramente:

1. Disponibilidade de assentos para resgate.
2. Quantidade de milhas exigidas.
3. Taxas adicionais em dinheiro.
4. Promoções de transferência de pontos.
5. Promoções de compra de milhas.
6. Custo efetivo de aquisição de milhas.

Não presumir que uma API de tarifas comerciais também fornece disponibilidade de resgate.

A disponibilidade de cada informação deverá ser identificada individualmente.

# 4. MOTOR DE PESQUISA DE DATAS

Esta é uma das partes centrais do projeto.

O objetivo não é apenas pesquisar uma viagem específica, mas construir uma base suficientemente ampla para identificar os melhores preços em diferentes períodos.

## 4.1. Janela de pesquisa

Configuração inicial:

- Horizonte de pesquisa: próximos 12 meses.
- Duração mínima da viagem: 5 dias.
- Duração máxima da viagem: 15 dias.
- Pesquisa de ida e volta.
- Classe econômica como padrão.
- Um passageiro adulto como configuração inicial.

Todos esses parâmetros deverão ser configuráveis.

## 4.2. Combinações de datas

Para cada data de ida, gerar combinações de retorno com permanência entre 5 e 15 dias.

Exemplo:

Ida: 10/03/2027

Possíveis retornos:
- 15/03/2027
- 16/03/2027
- 17/03/2027
- 18/03/2027
- 19/03/2027
- 20/03/2027
- 21/03/2027
- 22/03/2027
- 23/03/2027
- 24/03/2027
- 25/03/2027

O sistema deverá percorrer todas as combinações válidas dentro do horizonte estabelecido.

Não é necessário executar todas as pesquisas simultaneamente.

Implementar um mecanismo inteligente de agendamento, com filas de prioridade, limites de requisições e controle de consumo das APIs.

## 4.3. Estratégia de coleta

Dividir o trabalho em três categorias:

**A. Construção da base inicial**

Executar uma varredura ampla das combinações de datas disponíveis.

O objetivo é construir a primeira referência histórica.

**B. Monitoramento recorrente**

Repetir pesquisas periodicamente, priorizando:

- Datas próximas.
- Rotas com maior frequência de oportunidades.
- Rotas com preços recentemente reduzidos.
- Datas ainda pouco observadas.
- Combinações próximas a períodos de férias e feriados.

**C. Reavaliação histórica**

Atualizar periodicamente as combinações já pesquisadas para identificar mudanças de preço e disponibilidade.

Importante: não confundir ausência de resultado com indisponibilidade de voo. Cada pesquisa deverá registrar seu status de execução.

# 5. MONITORAMENTO DE PASSAGENS EM DINHEIRO

Este módulo deverá operar independentemente dos programas de milhas.

O objetivo é encontrar as menores tarifas comerciais disponíveis.

## 5.1. Informações que deverão ser armazenadas

Para cada resultado:

- Companhia aérea.
- Aeroporto de origem.
- Aeroporto de destino.
- Data de ida.
- Data de volta.
- Preço total em BRL.
- Moeda original.
- Taxas incluídas.
- Classe tarifária.
- Cabine.
- Quantidade de escalas.
- Duração total da viagem.
- Companhia operadora.
- Fonte da informação.
- URL para consulta ou reserva, quando disponível.
- Data e hora da coleta.

Quando possível, registrar também:

- Bagagem incluída.
- Possibilidade de alteração.
- Possibilidade de reembolso.
- Tipo de tarifa.

## 5.2. Comparabilidade

Não comparar indiscriminadamente tarifas com condições diferentes.

Por exemplo:

- Tarifa sem bagagem.
- Tarifa com bagagem.
- Tarifa reembolsável.

O sistema deverá preservar as condições da tarifa e permitir comparações equivalentes.

A tarifa mais barata deverá ser identificada, mas também deverá ser possível consultar o menor preço considerando determinada condição tarifária.

## 5.3. Conversão cambial

Todos os valores deverão ser normalizados para BRL.

Quando uma tarifa vier em USD ou EUR:

- Registrar a moeda original.
- Registrar o valor original.
- Registrar a taxa de câmbio utilizada.
- Registrar a data e hora da conversão.
- Armazenar o valor convertido.

Nunca sobrescrever o valor original.

# 6. MONITORAMENTO DE MILHAS

O segundo motor deverá pesquisar oportunidades de emissão nos três programas.

## 6.1. Dados necessários

Para cada disponibilidade:

- Programa de fidelidade.
- Companhia aérea operadora.
- Aeroporto de origem.
- Aeroporto de destino.
- Data de ida.
- Data de volta.
- Milhas exigidas.
- Taxas adicionais em BRL.
- Classe de cabine.
- Quantidade de escalas.
- Duração total.
- Disponibilidade.
- Fonte.
- Data e hora da coleta.

O sistema deverá distinguir emissões diretamente pela companhia do programa e emissões por parceiros, quando essa informação estiver disponível.

## 6.2. Custo efetivo por milheiro

Criar um motor de cálculo para determinar o custo efetivo de aquisição das milhas.

A unidade padrão será:

**R$/1.000 milhas.**

Cada programa deverá ter uma referência de custo configurável.

Exemplo:

- LATAM Pass: R$ 25/milheiro.
- Smiles: R$ 17/milheiro.
- Azul Fidelidade: R$ 20/milheiro.

Esses números são apenas exemplos de configuração, não preços de mercado.

O sistema deverá permitir alterar os valores a qualquer momento.

## 6.3. Cálculo de emissão

Para cada oportunidade, calcular:

Custo efetivo da emissão = (milhas necessárias / 1.000 × custo do milheiro) + taxas em dinheiro.

Exemplo:

Emissão:
- 50.000 milhas.
- Custo do milheiro: R$ 20.
- Taxas: R$ 250.

Custo efetivo:

50 × R$ 20 + R$ 250 = R$ 1.250.

Esse valor deverá ser comparado com a tarifa comercial equivalente.

## 6.4. Comparação entre dinheiro e milhas

Para cada combinação de origem, destino e datas, o sistema deverá apresentar:

- Menor tarifa em dinheiro.
- Menor emissão em milhas.
- Custo efetivo da emissão.
- Diferença absoluta entre as opções.
- Diferença percentual.
- Programa mais vantajoso.
- Melhor alternativa considerando o custo configurado de aquisição de milhas.

O sistema não deverá considerar automaticamente que milhas são gratuitas.

O custo econômico das milhas deverá sempre ser explicitado.

# 7. MONITORAMENTO DE EVENTOS E PROMOÇÕES

Criar um módulo independente para acompanhar eventos dos programas de fidelidade.

Esse módulo será fundamental para melhorar a avaliação econômica das emissões.

## 7.1. Eventos monitorados

**Transferência bonificada**

Exemplos:
- 50% de bônus.
- 80% de bônus.
- 100% de bônus.
- 120% de bônus.

Registrar:
- Programa de origem.
- Programa de destino.
- Percentual de bônus.
- Data de início.
- Data de encerramento.
- Regras de elegibilidade.
- Necessidade de cadastro.
- Limites de transferência.
- Fonte.
- Data de identificação.

**Compra de milhas**

Registrar:
- Programa.
- Preço por milheiro.
- Percentual de desconto.
- Bônus adicional.
- Limite de aquisição.
- Condições.
- Vigência.

**Outros eventos**

- Clube de milhas com bônus de adesão.
- Promoções de renovação de assinatura.
- Campanhas especiais.
- Alterações relevantes nas regras de acúmulo e transferência.

## 7.2. Cálculo de custo de aquisição

O sistema deverá conseguir simular diferentes cenários.

Exemplo:

Uma transferência de 100.000 pontos com bônus de 100% gera 200.000 milhas.

Se os pontos de origem custaram R$ 2.000:

Custo efetivo de aquisição:

R$ 2.000 / 200 = R$ 10 por milheiro.

O sistema deverá permitir calcular automaticamente:

- Custo sem bônus.
- Custo com bônus.
- Custo considerando limites.
- Custo considerando taxas.
- Custo considerando elegibilidade.

## 7.3. Histórico de promoções

Manter histórico permanente dos eventos.

Isso permitirá analisar:

- Frequência das promoções.
- Bônus médios.
- Maiores bônus observados.
- Intervalo entre campanhas.
- Menor custo de aquisição observado.
- Melhor oportunidade histórica de cada programa.

## 7.4. Fontes de eventos

Investigar fontes públicas, APIs disponíveis e páginas oficiais dos programas.

Quando não existir integração automatizável confiável, implementar inicialmente um cadastro administrativo manual.

Não utilizar LLM para interpretar promoções.

Qualquer automação de leitura deverá utilizar regras determinísticas, formatos estruturados ou parsers específicos e testáveis.

Não depender de scraping frágil, contornar CAPTCHA ou mecanismos de autenticação, nem violar os termos das fontes.

# 8. MOTOR DE INTELIGÊNCIA DE PREÇOS

Este será o principal diferencial do projeto.

Não basta encontrar uma passagem barata. Precisamos saber se ela representa efetivamente um bom negócio.

O sistema deverá construir uma referência histórica e comparar cada nova tarifa com seu histórico.

## 8.1. Base estatística

Para cada combinação de:

- Origem.
- Destino.
- Período da viagem.
- Duração.
- Antecedência da compra.
- Classe.
- Tipo de tarifa.

Calcular:

- Menor preço observado.
- Média.
- Mediana.
- Percentil 10.
- Percentil 25.
- Percentil 50.
- Percentil 75.
- Percentil 90.
- Desvio padrão.
- Quantidade de observações.

A comparação deverá priorizar dados semelhantes.

Por exemplo, uma viagem para Orlando em janeiro não deverá ser comparada indiscriminadamente com uma viagem em julho.

## 8.2. Sazonalidade

Criar agrupamentos por:

- Mês da viagem.
- Estação do ano.
- Feriados.
- Férias escolares.
- Natal e Ano Novo.
- Carnaval.
- Temporadas de alta demanda.

As datas de feriados deverão ser armazenadas em calendário próprio, configurável.

## 8.3. Determinação de bons negócios

Criar inicialmente três categorias:

**Excelente oportunidade**

Preço abaixo do percentil 10 histórico, considerando uma amostra estatística suficiente.

**Boa oportunidade**

Preço abaixo do percentil 25 histórico.

**Preço normal**

Preço dentro da faixa histórica esperada.

Os limites deverão ser configuráveis.

Para evitar classificações erradas:

- Exigir quantidade mínima de observações.
- Utilizar amostras comparáveis.
- Não considerar pesquisas sem resultado como preços.
- Não considerar preços inválidos.
- Identificar mudanças abruptas na fonte.
- Registrar a confiança estatística da classificação.

Quando não existir histórico suficiente, o sistema deverá apresentar:

"Dados históricos insuficientes".

Não inventar médias ou referências.

## 8.4. Pontuação de oportunidade

Criar um Deal Score determinístico de 0 a 100.

Variáveis possíveis:

- Posição do preço na distribuição histórica.
- Diferença em relação à mediana.
- Diferença em relação ao menor preço observado.
- Custo efetivo em milhas.
- Diferença entre dinheiro e milhas.
- Qualidade da tarifa.
- Quantidade de escalas.
- Duração da viagem.
- Disponibilidade confirmada.

O algoritmo deverá ser transparente e documentado.

Não utilizar machine learning ou modelos generativos.

O score deverá ser versionado, permitindo que futuras alterações nas regras não modifiquem retroativamente a classificação original.

# 9. ARQUITETURA TÉCNICA

Utilizar uma arquitetura modular.

## 9.1. Stack recomendada

- Python 3.12 ou versão estável compatível.
- FastAPI para backend.
- PostgreSQL para banco de dados.
- SQLAlchemy para ORM.
- Alembic para migrações.
- Redis para filas e cache, se necessário.
- APScheduler ou sistema de filas para agendamento.
- React para interface.
- Docker e Docker Compose.
- Telegram Bot API para notificações.

Não introduzir dependências desnecessárias.

A primeira versão deverá priorizar confiabilidade e facilidade de manutenção.

## 9.2. Separação dos módulos

Criar módulos independentes para:

1. Airport Manager.
2. Flight Search Engine.
3. Cash Fare Collector.
4. Award Search Engine.
5. Loyalty Programs Manager.
6. Promotion Monitor.
7. Currency Manager.
8. Historical Price Engine.
9. Deal Detection Engine.
10. Notification Engine.
11. Scheduler.
12. API Backend.
13. Dashboard.

Cada fonte de dados deverá possuir seu próprio adaptador.

Uma falha na integração de uma companhia não poderá interromper o funcionamento das demais.

## 9.3. Adaptadores de fontes

Criar uma interface padronizada para as fontes de dados.

Exemplo conceitual:

- search_cash_fares()
- search_award_availability()
- get_flight_details()
- get_source_status()

Cada integração deverá retornar objetos normalizados.

Não permitir que a lógica de negócio dependa diretamente do formato de resposta de uma API específica.

O sistema deverá registrar a origem de todos os dados.

# 10. INVESTIGAÇÃO DAS FONTES DE DADOS

Antes de iniciar o desenvolvimento completo, realizar uma etapa obrigatória de pesquisa técnica.

Investigar:

**Tarifas comerciais**
- APIs de distribuição aérea.
- GDS.
- Agregadores de tarifas.
- APIs oficiais de companhias aéreas.
- Fontes que ofereçam disponibilidade e preços atualizados.

**Milhas**
- APIs ou integrações autorizadas para LATAM Pass.
- APIs ou integrações autorizadas para Smiles.
- APIs ou integrações autorizadas para Azul Fidelidade.
- Fornecedores especializados em disponibilidade de assentos prêmio.

**Eventos**
- Páginas oficiais dos programas.
- APIs públicas.
- Feeds e fontes estruturadas.
- Fontes de campanhas promocionais.

Para cada fonte, documentar:

| Item | Informação necessária |
|---|---|
| Fonte | Nome |
| Tipo | Dinheiro, milhas ou eventos |
| API | Disponível ou não |
| Autenticação | Tipo necessário |
| Custo | Gratuita ou paga |
| Limites | Requisições permitidas |
| Cobertura | Rotas e programas |
| Atualização | Frequência |
| Confiabilidade | Avaliação técnica |
| Restrições | Termos de uso |

**IMPORTANTE:** Não começar implementando scraping de sites aleatórios antes de concluir essa investigação.

A cobertura efetiva de cada fonte deverá ser comprovada com testes reais.

Não declarar uma integração como concluída apenas porque ela retorna dados simulados.

# 11. BANCO DE DADOS

Criar um banco relacional com as seguintes entidades principais.

## 11.1. Estrutura

**airports**
- id
- iata_code
- city
- country
- region
- active

**destinations**
- id
- name
- code
- active

**destination_airports**
- destination_id
- airport_id

**flight_routes**
- id
- origin_airport_id
- destination_airport_id

**flight_searches**
- id
- route_id
- departure_date
- return_date
- search_status
- search_source
- searched_at

**cash_fares**
- id
- flight_search_id
- airline
- operating_airline
- original_price
- original_currency
- price_brl
- baggage_information
- fare_class
- cabin
- stops
- duration
- booking_url
- collected_at

**award_fares**
- id
- flight_search_id
- loyalty_program
- airline
- miles_required
- taxes_brl
- cabin
- stops
- duration
- availability_status
- collected_at

**loyalty_programs**
- id
- name
- active
- default_mile_cost_brl

**mile_valuations**
- id
- loyalty_program_id
- cost_per_1000
- effective_date
- source
- notes

**promotions**
- id
- loyalty_program_id
- promotion_type
- origin_program
- destination_program
- bonus_percentage
- purchase_price_per_1000
- start_date
- end_date
- eligibility_rules
- source_url
- verified_at

**exchange_rates**
- id
- currency
- rate_to_brl
- collected_at
- source

**price_statistics**
- id
- route_id
- travel_period
- duration_group
- advance_purchase_group
- percentile_10
- percentile_25
- median
- percentile_75
- percentile_90
- sample_size
- calculated_at

**deals**
- id
- flight_search_id
- fare_type
- deal_score
- deal_category
- effective_price_brl
- historical_percentile
- algorithm_version
- detected_at

**notifications**
- id
- deal_id
- channel
- sent_at
- delivery_status

A estrutura poderá ser ajustada durante a implementação, mas deverá preservar o histórico e a rastreabilidade dos dados.

## 11.2. Histórico imutável

Não sobrescrever observações antigas.

Cada nova pesquisa deverá gerar uma nova observação ou snapshot.

Isso é fundamental para identificar:

- Evolução dos preços.
- Mudanças de disponibilidade.
- Frequência das promoções.
- Histórico de oportunidades.
- Variação de preços por antecedência.

Implementar mecanismos de deduplicação para evitar registros repetidos da mesma coleta.

# 12. DASHBOARD

Desenvolver uma interface simples e funcional.

## 12.1. Página inicial

Exibir:

- Melhores oportunidades encontradas.
- Melhores preços em dinheiro.
- Melhores emissões com milhas.
- Oportunidades recentes.
- Promoções ativas.
- Rotas com maiores reduções.
- Estado das integrações.

## 12.2. Filtros

Permitir filtrar por:

- Destino.
- Origem.
- Companhia.
- Programa de fidelidade.
- Período.
- Duração da viagem.
- Valor máximo em BRL.
- Milhas máximas.
- Categoria do deal.
- Tipo de tarifa.

## 12.3. Histórico

Permitir consultar:

- Evolução dos preços por rota.
- Histórico de emissões.
- Comparação entre dinheiro e milhas.
- Custo histórico dos programas.
- Histórico de promoções.

## 12.4. Configurações

Permitir alterar:

- Aeroportos ativos.
- Destinos.
- Horizonte de pesquisa.
- Duração mínima e máxima.
- Frequência de coleta.
- Custo do milheiro.
- Critérios de oportunidade.
- Canais de notificação.

# 13. SISTEMA DE ALERTAS

Criar um sistema de notificações pelo Telegram.

Cada oportunidade deverá possuir:

- Origem.
- Destino.
- Data de ida.
- Data de volta.
- Companhia aérea.
- Preço em BRL.
- Alternativa em milhas, quando disponível.
- Custo efetivo em BRL.
- Deal Score.
- Classificação histórica.
- Link para consulta ou reserva.
- Horário da última confirmação.

Exemplo de notificação:

**OPORTUNIDADE ENCONTRADA – ORLANDO**

Origem: Rio de Janeiro (GIG)  
Destino: Orlando (MCO)  
Ida: 10/03/2027  
Volta: 20/03/2027  
Companhia: Exemplo Airways

Preço: R$ 2.450

Referência histórica: R$ 3.800  
Diferença: -35,5%

Classificação: Excelente oportunidade.

Disponibilidade: Confirmada na última consulta.

O sistema deverá implementar deduplicação de alertas.

Não enviar repetidamente a mesma oportunidade, a menos que exista uma alteração relevante de preço ou disponibilidade.

# 14. AGENDAMENTO E PERFORMANCE

A quantidade de combinações possíveis é elevada.

Portanto, o sistema não poderá executar todas as pesquisas indiscriminadamente.

Implementar:

- Filas de pesquisa.
- Limites por fonte.
- Controle de requisições.
- Retentativas com backoff.
- Controle de falhas.
- Priorização de rotas.
- Cache quando apropriado.
- Monitoramento de consumo das APIs.

Criar níveis de frequência configuráveis.

Exemplo inicial:

- Rotas prioritárias: a cada 6 horas.
- Rotas intermediárias: diariamente.
- Rotas de baixa prioridade: a cada 48 horas.

Esses intervalos deverão ser ajustados conforme os limites e custos reais de cada fonte.

O sistema deverá registrar quando uma informação foi coletada e nunca apresentar um preço antigo como se fosse uma disponibilidade atual.

# 15. CONFIABILIDADE E TESTES

Implementar testes automatizados para todas as regras de negócio.

## Testes obrigatórios

**Conversão cambial**
- Conversão correta.
- Preservação da moeda original.
- Identificação de cotações desatualizadas.

**Milhas**
- Cálculo de custo efetivo.
- Aplicação de bônus.
- Comparação entre programas.
- Comparação com tarifas comerciais.

**Datas**
- Geração correta das combinações.
- Permanência mínima de 5 dias.
- Permanência máxima de 15 dias.
- Tratamento de anos bissextos.

**Estatística**
- Cálculo de mediana.
- Percentis.
- Quantidade mínima de observações.
- Tratamento de valores inválidos.
- Classificação de oportunidades.

**Integrações**
- Respostas válidas.
- Respostas vazias.
- Falhas de autenticação.
- Timeout.
- Limites de requisição.
- Dados duplicados.

Criar testes com dados simulados e fixtures controladas.

Os testes de integração reais deverão ser separados dos testes unitários.

# 16. SEGURANÇA

- Nunca armazenar senhas em código.
- Utilizar variáveis de ambiente.
- Criar arquivo .env.example.
- Não enviar credenciais ao Git.
- Registrar logs sem expor dados sensíveis.
- Utilizar HTTPS nas integrações.
- Proteger o dashboard com autenticação.
- Limitar acessos administrativos.
- Fazer backups automáticos do banco.

Não depender de contas pessoais de programas de fidelidade sem avaliar as condições de acesso e segurança de cada integração.

# 17. ESTRUTURA DE DIRETÓRIOS

Sugestão inicial:

```text
easygoing-flight-monitor/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   │
│   │   ├── collectors/
│   │   │   ├── base.py
│   │   │   ├── cash/
│   │   │   ├── awards/
│   │   │   └── promotions/
│   │   │
│   │   ├── services/
│   │   │   ├── flight_search.py
│   │   │   ├── miles_calculator.py
│   │   │   ├── currency.py
│   │   │   ├── statistics.py
│   │   │   ├── deal_detector.py
│   │   │   └── notifications.py
│   │   │
│   │   ├── scheduler/
│   │   ├── workers/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── Dockerfile
│
├── config/
│   ├── airports.yaml
│   ├── destinations.yaml
│   ├── loyalty_programs.yaml
│   └── monitoring.yaml
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATA_SOURCES.md
│   ├── BUSINESS_RULES.md
│   └── API_INTEGRATIONS.md
│
├── scripts/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

# 18. PLANO DE IMPLEMENTAÇÃO

Dividir o desenvolvimento em etapas independentes.

## FASE 0 – INVESTIGAÇÃO TÉCNICA

Antes de programar o motor de pesquisa:

1. Investigar as fontes de tarifas comerciais.
2. Investigar as fontes de disponibilidade de milhas.
3. Investigar as fontes de eventos promocionais.
4. Verificar custos e limitações.
5. Fazer testes reais de disponibilidade.
6. Documentar a cobertura de cada fonte.

**Entregável:** DATA_SOURCES.md com a matriz de integrações e um relatório de viabilidade.

Não avançar para uma arquitetura que dependa de uma fonte inexistente.

## FASE 1 – INFRAESTRUTURA

1. Criar projeto.
2. Configurar Python.
3. Configurar FastAPI.
4. Configurar PostgreSQL.
5. Configurar Docker.
6. Criar modelos de dados.
7. Criar migrações.
8. Criar configuração dos aeroportos e destinos.

**Entregável:** sistema executável, banco estruturado e API inicial.

## FASE 2 – MOTOR DE DATAS

1. Criar gerador de combinações.
2. Implementar janela de 12 meses.
3. Implementar permanência de 5 a 15 dias.
4. Criar fila de pesquisas.
5. Criar controle de frequência.
6. Criar controle de duplicidade.

**Entregável:** gerador completo de pesquisas programadas.

## FASE 3 – TARIFAS EM DINHEIRO

1. Implementar primeiro adaptador de tarifas.
2. Normalizar resultados.
3. Converter valores para BRL.
4. Armazenar histórico.
5. Criar rotina de atualização.
6. Validar resultados reais.

**Entregável:** monitoramento funcional de tarifas comerciais.

## FASE 4 – MILHAS

1. Implementar LATAM Pass.
2. Implementar Smiles.
3. Implementar Azul Fidelidade.
4. Normalizar emissões.
5. Calcular custo efetivo.
6. Comparar com dinheiro.
7. Registrar histórico.

Cada integração deverá ser desenvolvida e validada independentemente.

**Entregável:** motor de monitoramento de emissões.

## FASE 5 – PROMOÇÕES

1. Criar cadastro de eventos.
2. Implementar fontes automatizadas viáveis.
3. Criar cadastro manual administrativo.
4. Implementar cálculo de transferência bonificada.
5. Implementar cálculo de compra de milhas.
6. Construir histórico de promoções.

**Entregável:** monitor de eventos e custos de aquisição.

## FASE 6 – INTELIGÊNCIA DE PREÇOS

1. Construir estatísticas.
2. Implementar agrupamentos sazonais.
3. Implementar percentis.
4. Criar regras de classificação.
5. Implementar Deal Score.
6. Criar comparação entre dinheiro e milhas.
7. Criar testes matemáticos.

**Entregável:** motor determinístico de identificação de oportunidades.

## FASE 7 – DASHBOARD E ALERTAS

1. Criar painel inicial.
2. Criar filtros.
3. Criar histórico.
4. Criar página de promoções.
5. Criar configurações.
6. Integrar Telegram.
7. Implementar deduplicação de alertas.

**Entregável:** interface operacional.

## FASE 8 – OPERAÇÃO CONTÍNUA

1. Configurar execução automática.
2. Implementar monitoramento das integrações.
3. Configurar backups.
4. Configurar logs.
5. Testar recuperação após falhas.
6. Avaliar custos de infraestrutura.
7. Validar cobertura real de pesquisa.

**Entregável:** sistema operacional continuamente.

# 19. CRITÉRIOS DE ACEITAÇÃO

O projeto somente poderá ser considerado funcional quando:

1. Todas as origens e destinos configurados forem pesquisáveis.
2. O gerador produzir corretamente as combinações de datas.
3. Tarifas comerciais forem coletadas e armazenadas.
4. Os três programas de milhas tiverem suas integrações avaliadas e a cobertura efetivamente implementada documentada.
5. Promoções puderem ser cadastradas e calculadas.
6. Todos os valores forem normalizados em BRL.
7. O histórico for preservado.
8. O motor estatístico produzir resultados reproduzíveis.
9. O Deal Score possuir regras documentadas.
10. O sistema enviar alertas sem duplicidade indevida.
11. Falhas em uma fonte não interromperem as demais.
12. Nenhum preço ou disponibilidade fictícia for apresentado como resultado real.

# 20. PRINCÍPIOS FUNDAMENTAIS DO PROJETO

Estas regras devem orientar todo o desenvolvimento:

**1. Zero dependência de LLM**

Não utilizar Claude, GPT ou qualquer modelo generativo em tempo de execução.

Claude Code será utilizado apenas como ferramenta de desenvolvimento.

**2. Determinismo**

Os mesmos dados de entrada, configurações e versão do algoritmo devem produzir exatamente os mesmos resultados.

**3. Rastreabilidade**

Todo preço deve possuir fonte, data de coleta e identificação da pesquisa.

**4. Histórico permanente**

Não apagar observações anteriores para substituir por preços novos.

**5. Modularidade**

Adicionar uma companhia ou programa não deve exigir mudanças nos demais módulos.

**6. Honestidade dos dados**

Não apresentar indisponibilidade quando houve falha de consulta. Não apresentar preço antigo como atual. Não inventar resultados.

**7. Eficiência**

Pesquisar continuamente sem desperdiçar requisições ou ultrapassar limites das fontes.

**8. BRL como moeda de referência**

Todos os custos e comparações econômicas devem ser apresentados em reais.

---

# 21. PRIMEIRAS INSTRUÇÕES AO CLAUDE CODE

Comece pela FASE 0.

Não tente construir todo o projeto de uma vez.

Primeiro, faça uma investigação técnica das fontes de dados disponíveis e produza a documentação de viabilidade.

Apresente:

1. Quais fontes permitem pesquisar passagens em dinheiro.
2. Quais fontes permitem pesquisar emissões com milhas.
3. Quais fontes permitem acompanhar promoções.
4. Quais possuem APIs oficiais ou integrações documentadas.
5. Quais possuem custos.
6. Quais limitações técnicas existem.
7. Quais integrações podem ser implementadas imediatamente.
8. Quais dependem de alternativas ou intervenção manual.

Depois, proponha a arquitetura definitiva considerando as fontes efetivamente disponíveis.

Não invente APIs, endpoints, respostas ou funcionalidades.

Não implemente integrações simuladas como se fossem reais.

Priorize uma primeira versão que consiga monitorar passagens em dinheiro, armazenar histórico e identificar bons negócios. Em seguida, expanda para milhas e promoções.

**O objetivo final é ter um sistema autônomo de descoberta de oportunidades de passagens aéreas para a EasyGoing, que trabalhe continuamente e encontre negócios que dificilmente seriam identificados por uma pesquisa manual convencional.**
---

# 22. ALTERAÇÕES DA VERSÃO 1.1 (08/12/2026)

As alterações abaixo prevalecem sobre o texto original quando houver conflito.

## 22.1. Produto

O sistema passa a alimentar um produto de assinatura mensal, no qual os assinantes recebem pelo WhatsApp as melhores oportunidades de voo identificadas pelo monitoramento contínuo.

O canal final para os assinantes é o WhatsApp. Na fase de validação, as oportunidades são enviadas por um bot do Telegram ao responsável pela EasyGoing, que as encaminha manualmente aos clientes. O Telegram continua depois como canal interno de operação (alertas para a equipe e falhas de integração).

## 22.2. Região Sul nas origens

A lista inicial de origens passa a incluir a Região Sul, mantendo a regra de que a lista é configurável:

**Sul**
- POA – Porto Alegre
- FLN – Florianópolis
- CWB – Curitiba
- NVT – Navegantes
- IGU – Foz do Iguaçu

Outros aeroportos do Sul com voos regulares (por exemplo JOI, LDB, MGF, XAP e CXJ) podem ser ativados depois, conforme o volume de consultas disponível.

# 23. ALTERAÇÕES DA VERSÃO 1.2 (08/12/2026)

## 23.1. Fontes gratuitas por chamada direta e navegador

A seção 7.4 e o item "Não começar implementando scraping" da seção 10 passam a admitir coleta direta nos sites públicos (Google Flights, Smiles, LATAM, Azul e GOL) como alternativa gratuita às APIs pagas, desde que respeitadas as regras abaixo, detalhadas em `FONTES_GRATUITAS.md`:

1. Consultar apenas o que um visitante vê sem login. Qualquer uso de login depende de decisão explícita do responsável e de conta dedicada.
2. Manter ritmo de pessoa, com intervalos e horários configuráveis e pausa automática ao detectar bloqueio.
3. Não resolver CAPTCHA, não falsificar sinais de proteção antirrobô e não usar proxies rotativos para escapar de bloqueios.
4. Isolar cada site em um adaptador próprio, com status de execução registrado, para que a falha de um não afete os demais.
5. Enviar ao assinante apenas preço, horário da confirmação e link de reserva.

Os endereços e formatos de cada site serão descobertos a partir de arquivos HAR gerados conforme `GUIA_HAR.md`.

## 23.2. Execução

Na fase inicial o sistema roda no computador do responsável, com Docker Compose. A migração para um servidor pequeno acontece depois da validação.
