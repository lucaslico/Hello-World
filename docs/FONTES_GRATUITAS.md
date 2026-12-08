# FONTES_GRATUITAS.md
## Alternativas gratuitas: chamadas diretas aos sites e coleta pelo navegador

**Data:** 08/12/2026

## Resumo

Existe um caminho gratuito para as passagens em dinheiro e um caminho possível, mas mais frágil, para as milhas. Os dois funcionam melhor rodando no seu PC, porque os sites das companhias bloqueiam com frequência endereços de servidores em nuvem e aceitam melhor uma conexão doméstica.

- **Dinheiro:** o Google Flights pode ser consultado diretamente pela mesma interface interna que o site usa, sem abrir navegador, por bibliotecas abertas como a `fli` (pacote `flights` no PyPI) e a `fast-flights`. Isso substitui a SerpApi sem custo, com o risco de o Google mudar a interface ou bloquear o acesso.
- **Milhas na Smiles:** projetos abertos mostram que a busca do site funciona como visitante, sem login, chamando um endereço da própria Smiles com uma chave pública que o site carrega. Um desses projetos registra que a chamada parou de funcionar em julho de 2025, então o formato atual precisa ser confirmado com um arquivo HAR.
- **Milhas na LATAM Pass e na Azul Fidelidade:** os sites usam proteção antirrobô (Akamai). O caminho é um navegador real controlado pelo sistema no seu PC, em ritmo de pessoa, e os arquivos HAR vão mostrar se a busca com pontos exige login.
- **Promoções:** os feeds RSS já testados continuam sendo a fonte principal, e as páginas de promoção das companhias podem ser lidas com regras fixas, como faz um projeto aberto que monitora bônus de compra de milhas.

A Travelpayouts continua útil e gratuita para a varredura ampla. A SerpApi passa a ser opcional, como reserva para quando a consulta direta ao Google falhar.

---

## 1. Opções por tipo de dado

| Dado | Fonte gratuita | Como funciona | Precisa de navegador? | Principal risco | Status |
|---|---|---|---|---|---|
| Dinheiro | Google Flights pela biblioteca `fli` | Chamada direta à interface interna do Google Flights, com filtros de companhia, escalas, cabine e ordenação | Não | Mudança da interface pelo Google ou bloqueio por excesso de consultas | A testar no seu PC |
| Dinheiro | Google Flights pela biblioteca `fast-flights` | Monta o parâmetro codificado da busca e lê o resultado | Não | O mesmo da anterior; o projeto avisa que o endereço interno pode mudar sem aviso | Reserva da anterior |
| Dinheiro | Travelpayouts | API oficial com preços em cache | Não | Preços com até 7 dias de atraso | Aguardando conta (Carol) |
| Dinheiro | Sites de LATAM, GOL e Azul | Chamadas que o próprio site faz, descobertas pelo HAR | Provavelmente sim | Proteção Akamai | A investigar com HAR |
| Milhas | Smiles como visitante | Endereço `api-air-flightsearch-*.smiles.com.br/v1/airlines/search` com a chave pública do site | Talvez não | Mudança de formato (já aconteceu em 2025) | A confirmar com HAR |
| Milhas | LATAM Pass | Busca "com pontos" no site da LATAM | Sim | Akamai e possível exigência de login | A investigar com HAR |
| Milhas | Azul Fidelidade | Busca "com pontos" no site da Azul | Sim | Akamai e possível exigência de login | A investigar com HAR |
| Promoções | Feeds RSS de blogs | Leitura do feed e filtro por palavras-chave | Não | Baixo | Testado |
| Promoções | Páginas de promoção das companhias | Leitura da página com regras fixas | Às vezes | Página muda a cada campanha | A implementar depois |

## 2. Quanto dá para consultar sem pagar

O limite deixa de ser dinheiro e passa a ser o ritmo que os sites toleram sem bloquear. Os números abaixo são o ponto de partida configurável, e o sistema reduz o ritmo sozinho ao receber sinais de bloqueio.

| Fonte | Ritmo inicial | Consultas por dia | Comparação |
|---|---|---|---|
| Google Flights direto | 1 consulta a cada 20 segundos, das 7 h às 23 h | ~2.900 | Equivale a mais de 85 mil por mês, quase 6 vezes o plano recomendado da SerpApi |
| Smiles (visitante) | 1 a cada 30 segundos | ~1.900 | Suficiente para checar em milhas as datas que o dinheiro apontou como boas |
| LATAM e Azul pelo navegador | 1 a cada 60 a 90 segundos | ~600 a 900 cada | Foco nas rotas e datas prioritárias |

Mesmo assim, a varredura completa de ~305 mil combinações continua fora de alcance, então a arquitetura de três camadas se mantém: a Travelpayouts aponta onde olhar, o Google Flights direto confirma e alimenta a amostra de referência, e as milhas são consultadas só nas datas que valem a pena.

## 3. Regras que o sistema vai seguir

Essas regras protegem o seu IP, as suas contas e a reputação da EasyGoing, e ficam registradas na seção 23 da especificação.

1. **Somente o que um visitante vê.** O sistema consulta o que aparece sem login. Se alguma busca com pontos exigir login, a decisão é sua, e a recomendação é usar uma conta criada só para isso, nunca uma conta com saldo de milhas relevante, porque a companhia pode bloquear a conta.
2. **Ritmo de pessoa.** Intervalos configuráveis, horário de funcionamento e pausa automática ao receber erro de bloqueio (403 ou 429) ou uma página de verificação.
3. **Nada de driblar proteção.** O sistema não resolve CAPTCHA, não falsifica os sinais que a proteção antirrobô coleta e não usa proxies rotativos para escapar de bloqueio. Quando um site bloquear, a fonte fica marcada como bloqueada e as outras seguem funcionando.
4. **Falha não vira "sem voo".** Cada consulta registra se deu certo, se veio vazia ou se foi bloqueada, como já exige a especificação.
5. **O assinante recebe preço e link.** O que vai para o cliente é o preço encontrado, o horário da confirmação e o link para a companhia ou para o Google Flights, nunca uma cópia do conteúdo do site.

## 4. Riscos que você precisa aceitar

- **Termos de uso.** Em geral, os termos do Google e das companhias proíbem o acesso automatizado. Não li os termos de cada uma nesta pesquisa. Na prática, a consequência mais provável é o bloqueio temporário do IP da sua casa e, se houver login, da conta usada. Quando o produto crescer, vale uma conversa com um advogado sobre o uso comercial desses dados.
- **Manutenção.** Essas integrações quebram quando os sites mudam. O sistema vai avisar no Telegram quando uma fonte parar, e o conserto normalmente começa com um novo HAR.
- **Teste ainda não feito.** O ambiente onde eu trabalho bloqueou a instalação da biblioteca `fli` para teste, e os sites das companhias costumam bloquear servidores em nuvem de qualquer forma. Os testes reais serão feitos no seu PC.

## 5. Próximos passos

1. Carol cria as contas da Travelpayouts, da SerpApi (reserva) e do bot do Telegram.
2. Você (ou Carol) gera os arquivos HAR seguindo o `GUIA_HAR.md` e me envia na conversa.
3. Eu analiso os HAR e escrevo os adaptadores de cada site.
4. O sistema roda no seu PC com Docker, e os testes reais de cobertura acontecem lá.

## Fontes

- fli (Google Flights): https://github.com/punitarani/fli e https://pypi.org/project/flights/
- fast-flights: https://github.com/AWeirdDev/flights
- Smiles, projetos abertos: https://github.com/rafael-pereira-tech/viagens-do-pe e https://github.com/yunathan51/Smiles-API
- Bloqueio por Akamai nos sites das companhias: https://github.com/acgoj/flight-tracker
- Monitor de promoções de compra de milhas: https://github.com/fparmezani/Milhas
- Monitor de transferências via RSS: https://github.com/Ibjunior01/Monitor_Milhas
- Panorama de APIs após o fim do Amadeus Self-Service: https://dev.to/ishemah/i-read-55-flight-deal-finder-repos-made-since-amadeus-shut-down-26-of-them-now-call-serpapi-363
