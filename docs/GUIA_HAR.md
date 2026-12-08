# Guia passo a passo: como gerar arquivos HAR

Um arquivo HAR é uma gravação de tudo o que o navegador conversa com um site enquanto você usa a página. Com ele, o Claude descobre como cada site busca os voos e consegue reproduzir essa busca no sistema. O processo leva cerca de 5 minutos por site e não exige nenhum conhecimento técnico.

## O que você precisa

- Um computador com **Google Chrome** ou **Microsoft Edge** (o passo a passo é igual nos dois).
- Cerca de 1 hora para gerar todos os arquivos da lista abaixo.

## Cuidados importantes

1. **Use sempre uma janela anônima** (no Chrome, `Ctrl + Shift + N`; no Mac, `Cmd + Shift + N`). Assim, o arquivo não leva logins e dados pessoais seus.
2. **Não faça login** em nenhum site, a não ser que o Lucas peça.
3. **Salve sempre na versão "sanitizada"**, que remove senhas e cookies (o passo 9 explica).
4. **Envie os arquivos apenas na conversa com o Claude.** Não mande por WhatsApp ou e-mail e não coloque no GitHub, porque o arquivo pode conter informações da sua navegação.

---

## Passo a passo (repita para cada site da lista)

1. Abra uma **janela anônima** no Chrome ou no Edge.
2. Entre no site da lista (por exemplo, `www.smiles.com.br`). Se aparecer aviso de cookies, aceite normalmente.
3. Aperte a tecla **F12**. Se não abrir nada, clique com o botão direito em qualquer lugar da página e escolha **Inspecionar**. Vai abrir um painel cheio de informações técnicas, o que é normal.
4. No topo desse painel, clique na aba **Network** (ou **Rede**). Se não aparecer, clique em `>>` para ver as abas escondidas.
5. Marque a caixa **Preserve log** (ou **Preservar registro**).
6. Marque também a caixa **Disable cache** (ou **Desativar cache**).
7. Clique no ícone de **círculo cortado** (🚫), que limpa a lista. A lista deve ficar vazia.
8. Agora, **use o site normalmente** para fazer a busca indicada na lista:
    - Preencha origem, destino, data de ida e data de volta.
    - Escolha **1 adulto** e **classe econômica**.
    - Clique em buscar e **espere todos os resultados aparecerem**, inclusive os preços.
    - Se o site mostrar um calendário de preços ou abas com outros dias, clique em um dia vizinho também.
9. No painel, clique no ícone de **seta para baixo** (⤓), que tem o nome **Export HAR (sanitized)** ou **Exportar HAR (sanitizado)**. Se aparecer mais de uma opção, escolha sempre a que tem "sanitized" ou "sanitizado".
10. Salve o arquivo com o nome no formato `site_origem_destino_tipo.har`, por exemplo `smiles_GRU_MCO_milhas.har`.
11. **Tire um print da tela de resultados**, mostrando os preços. O Claude usa o print para conferir se leu os valores certos.
12. Feche a janela anônima antes de começar o próximo site.

### Se algo diferente acontecer

| O que aconteceu | O que fazer |
|---|---|
| O site pediu login para mostrar preços em milhas ou pontos | Não faça login. Gere o HAR até a tela de login, salve com `_login` no fim do nome (ex.: `latam_GRU_MCO_pontos_login.har`) e avise o Lucas |
| Apareceu um "não sou um robô" ou uma página de verificação | Resolva normalmente, como pessoa, e siga com a busca. Anote no nome do arquivo: `_verificacao` |
| O site não mostrou resultados | Salve o HAR mesmo assim e tire o print da mensagem que apareceu |
| O painel ficou em inglês e confuso | Os nomes em inglês estão entre parênteses neste guia; procure por eles |

---

## Lista de arquivos a gerar

Use datas de ida e volta cerca de 3 meses à frente. As sugestões abaixo usam **ida em 10/03/2027 e volta em 20/03/2027**; se não houver voo nessas datas, escolha outras próximas e anote as datas usadas.

| # | Site | Tipo de busca | Rota | Nome do arquivo |
|---|---|---|---|---|
| 1 | smiles.com.br | Passagem com milhas | GRU → MCO, ida e volta | `smiles_GRU_MCO_milhas.har` |
| 2 | smiles.com.br | Passagem com milhas | REC → CDG, ida e volta | `smiles_REC_CDG_milhas.har` |
| 3 | latamairlines.com/br | Comprar com dinheiro | GRU → MCO, ida e volta | `latam_GRU_MCO_dinheiro.har` |
| 4 | latamairlines.com/br | Usar pontos LATAM Pass | GRU → MCO, ida e volta | `latam_GRU_MCO_pontos.har` |
| 5 | voeazul.com.br | Comprar com dinheiro | VCP → MCO, ida e volta | `azul_VCP_MCO_dinheiro.har` |
| 6 | voeazul.com.br | Usar pontos Azul Fidelidade | VCP → MCO, ida e volta | `azul_VCP_MCO_pontos.har` |
| 7 | voegol.com.br | Comprar com dinheiro | GRU → MCO, ida e volta | `gol_GRU_MCO_dinheiro.har` |
| 8 | google.com/travel/flights | Comprar com dinheiro | POA → JFK, ida e volta | `google_POA_JFK_dinheiro.har` |

Na LATAM e na Azul, a opção de pagar com pontos costuma ser uma chave ou caixa de seleção perto do botão de busca, com nomes como "usar pontos", "pagar com pontos" ou "resgatar".

## Como enviar

1. Abra a conversa com o Claude.
2. Anexe os arquivos `.har` e os prints, alguns de cada vez se forem grandes.
3. Escreva junto quais datas foram usadas em cada busca.

## Checklist final

- [ ] Os 8 arquivos HAR gerados em janela anônima e exportados na versão sanitizada
- [ ] Um print da tela de resultados para cada arquivo
- [ ] Datas usadas anotadas
- [ ] Arquivos enviados apenas na conversa com o Claude
