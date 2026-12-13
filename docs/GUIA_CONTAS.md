# Guia passo a passo: criar as contas do EasyGoing Flight Monitor

Este guia foi escrito para quem nunca fez isso antes. Ele explica como criar três contas gratuitas e o que fazer com as informações que cada uma gera. Nenhuma delas pede cartão de crédito nesta etapa.

| Conta | Para que serve | Tempo estimado |
|---|---|---|
| SerpApi | Buscar preços de passagens do Google Flights em tempo real | 10 minutos |
| Travelpayouts | Buscar uma grande quantidade de preços já pesquisados por outras pessoas, sem custo | 15 minutos |
| Bot do Telegram | Enviar os alertas para o Lucas, que depois encaminha aos clientes | 5 minutos |

---

## Antes de começar

1. **Use o e-mail da EasyGoing**, ou um e-mail que o Lucas controle. As contas pertencem à empresa, então não use o seu e-mail pessoal.
2. **Tenha o celular por perto**, porque a SerpApi manda um código por SMS.
3. **Anote as senhas num lugar seguro** (por exemplo, um gerenciador de senhas) e entregue ao Lucas.
4. **Regra de ouro:** as "chaves" que você vai copiar funcionam como senhas. **Não mande essas chaves por WhatsApp, e-mail ou chat**, nem mesmo para o Claude. O próprio Lucas vai colá-las no lugar seguro descrito na Parte 4.

---

## Parte 1: SerpApi

1. Abra o site **https://serpapi.com** no computador.
2. No canto superior direito, clique em **Register** (cadastrar).
3. Cadastre-se com o e-mail da EasyGoing (ou clique em entrar com Google usando esse e-mail).
4. Abra a caixa de entrada desse e-mail e clique no link de confirmação que a SerpApi enviou.
5. O site vai pedir um **número de celular**. Digite o número e informe o código que chegar por SMS.
6. Se aparecer uma tela de planos, escolha **Free** (gratuito, 250 buscas por mês). **Não escolha um plano pago.**
7. No menu lateral, procure **Your Account** e depois **API Key**. Se não encontrar, abra direto o endereço **https://serpapi.com/manage-api-key**.
8. Você vai ver um campo chamado **Your Private API Key**, com uma sequência longa de letras e números. **Essa é a chave.** Não copie para lugar nenhum ainda; o Lucas vai buscar essa chave quando fizer a Parte 4.

**Se der problema:** se o código por SMS não chegar, espere alguns minutos e peça de novo. Se continuar falhando, use o botão de suporte do site, porque alguns usuários relatam que a SerpApi resolve a verificação manualmente.

---

## Parte 2: Travelpayouts

1. Abra o site **https://www.travelpayouts.com**.
2. Clique em **Join** ou **Cadastre-se**.
3. Cadastre-se com o e-mail da EasyGoing e crie uma senha.
4. Confirme o e-mail clicando no link que a Travelpayouts enviar.
5. O site vai fazer algumas perguntas sobre o seu projeto. Responda com a verdade, por exemplo:
   - Tipo de projeto: canal de mensagens ou serviço de alertas.
   - Descrição: "Serviço de alertas de passagens aéreas para assinantes no Brasil".
   - **Se o site exigir o endereço de um site e a EasyGoing não tiver um, pare aqui e avise o Lucas.** Não invente um endereço.
6. No menu, entre em **Programs** (Programas) e procure **Aviasales**. Em contas novas, a Aviasales costuma vir conectada automaticamente, e por isso não aparece nenhum botão **Join** ou **Conectar**. O sinal de que está tudo certo é o cartão mostrar **Reward rate**, **Cookie lifetime** e os botões **Generate links** e **Performance**. Se aparecer um botão **Join** ou **Conectar**, clique nele, porque os dados de passagens só são liberados para quem participa do programa da Aviasales.
7. Abra o **Profile** (Perfil) e procure a aba **API token**. A sequência de letras e números que aparece ali é a chave da Travelpayouts. Ela é secreta: não tire print dessa tela e não envie a chave por chat ou e-mail. Se ela aparecer por engano num print enviado a alguém, clique em **Regenerate token** para gerar uma nova, e a antiga deixa de funcionar.
8. Na página da Aviasales, na parte **API**, ao lado do token, aparece um número chamado **My Partner ID** (também chamado de **marker**). Esse número **não é secreto** e pode ser enviado normalmente ao Lucas.

**Observação:** o nome dos menus pode mudar um pouco. Se não encontrar algum item, procure pelas palavras "API token" e "Aviasales" na tela.

---

## Parte 3: bot do Telegram

Esta parte precisa ser feita **no celular do Lucas**, porque é ele quem vai receber os alertas.

1. Instale o **Telegram** e entre com o número do Lucas, se ainda não tiver.
2. Na lupa de busca, digite **@BotFather**. Escolha o que tem o **selo azul de verificado**.
3. Toque em **Iniciar** (ou envie a mensagem `/start`).
4. Envie a mensagem **`/newbot`**.
5. O BotFather vai pedir um **nome**. Envie, por exemplo: `EasyGoing Alertas`.
6. Depois ele pede um **nome de usuário**, que precisa terminar com a palavra `bot`. Envie, por exemplo: `easygoing_alertas_bot`. Se esse já existir, tente outro, como `easygoing_voos_bot`.
7. O BotFather responde com uma mensagem que contém uma linha parecida com `123456789:AAH...`. **Essa linha é a chave do bot.**
8. Na mesma mensagem há um link do tipo `t.me/easygoing_alertas_bot`. Toque nele e depois em **Iniciar**. Isso autoriza o bot a mandar mensagens para o Lucas.

---

## Parte 4: entregar as chaves com segurança (feito pelo Lucas)

Ao final, existem estas informações:

| Informação | É secreta? | Como entregar |
|---|---|---|
| Chave da SerpApi (Private API Key) | Sim | Variável de ambiente `SERPAPI_API_KEY` (passos abaixo) |
| Chave do bot do Telegram | Sim | Variável de ambiente `TELEGRAM_BOT_TOKEN` (passos abaixo) |
| Chave da Travelpayouts (API token) | Sim | Formulário seguro que o Claude abre na conversa |
| Partner ID (marker) da Travelpayouts | Não | Pode ser enviado na conversa |
| Nome de usuário do bot (ex.: `@easygoing_alertas_bot`) | Não | Pode ser enviado na conversa |

### Variáveis de ambiente (SerpApi e Telegram)

1. No aplicativo do Claude, abra esta sessão de trabalho.
2. Na barra do título da sessão, toque no **menu do ambiente** e depois em **Editar**.
3. Procure a área de **variáveis de ambiente** e adicione duas linhas, copiando a chave de cada site:
   - `SERPAPI_API_KEY=` seguida da chave da SerpApi
   - `TELEGRAM_BOT_TOKEN=` seguida da chave do bot
4. Salve. As variáveis passam a valer numa **nova sessão**, então avise o Claude para continuar o trabalho numa sessão nova.

### Formulário seguro (Travelpayouts)

Quando você avisar o Claude que as contas estão prontas, ele abre um formulário na própria conversa. Basta colar a chave da Travelpayouts ali. O Claude não vê o valor, que fica guardado no ambiente e é usado apenas nas chamadas para a Travelpayouts.

---

## Checklist final

- [ ] Conta SerpApi criada, no plano Free, com e-mail e celular confirmados
- [ ] Conta Travelpayouts criada e participando do programa Aviasales
- [ ] Bot do Telegram criado e iniciado no celular do Lucas
- [ ] Senhas das contas guardadas e entregues ao Lucas
- [ ] `SERPAPI_API_KEY` e `TELEGRAM_BOT_TOKEN` cadastradas nas variáveis de ambiente
- [ ] Partner ID da Travelpayouts e nome do bot enviados ao Claude
- [ ] Claude avisado para abrir o formulário da Travelpayouts
