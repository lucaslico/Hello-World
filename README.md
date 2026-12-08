# EasyGoing Flight Monitor

Monitoramento contínuo de passagens aéreas em dinheiro e milhas, com entrega das melhores oportunidades aos assinantes, primeiro pelo Telegram (validação) e depois pelo WhatsApp.

## Situação atual

| Fase | Conteúdo | Situação |
|---|---|---|
| 0 | Investigação das fontes, custos, mercado e alternativas gratuitas | Concluída; aguardando contas e arquivos HAR |
| 1 | Infraestrutura: API, banco, migrações, Docker e configuração | Concluída |
| 2 | Motor de datas, planejador com cotas e fila de pesquisas | Concluída |
| 5 | Calculadora de milhas, promoções, sinais RSS e cadastro manual de milhas | Concluída |
| 3 | Coletores de preço em dinheiro | Depende dos HAR e das contas |
| 4, 6, 7, 8 | Estatística, oportunidades, envio e operação | Próximas |

## Documentação

- [Especificação](docs/ESPECIFICACAO.md)
- [Fase 0: fontes de dados e viabilidade](docs/DATA_SOURCES.md)
- [Alternativas gratuitas](docs/FONTES_GRATUITAS.md)
- [Proposta de arquitetura](docs/ARCHITECTURE.md)
- [Estimativa de custos](docs/CUSTOS.md)
- [Pesquisa de mercado](docs/PESQUISA_MERCADO.md)
- [Guia para criar as contas](docs/GUIA_CONTAS.md)
- [Guia para gerar arquivos HAR](docs/GUIA_HAR.md)

## Como rodar no seu computador

1. Instale o **Docker Desktop** (Windows ou Mac) e abra o programa.
2. Baixe este repositório (pelo GitHub Desktop ou pelo botão "Code" e depois "Download ZIP").
3. Na pasta do projeto, copie o arquivo `.env.example` com o nome `.env` e troque `POSTGRES_PASSWORD` e `ADMIN_TOKEN` por valores longos inventados por você.
4. Abra um terminal nessa pasta e rode:

   ```bash
   docker compose up -d --build
   ```

5. Abra **http://localhost:8000/docs** no navegador. A página lista todas as rotas da API e permite testá-las.

Comandos úteis:

```bash
docker compose run --rm api python -m app.cli preview        # tamanho do espaço de pesquisa
docker compose run --rm api python -m app.cli plan           # roda o planejador uma vez
docker compose run --rm api python -m app.cli fetch-rates    # baixa a PTAX de USD e EUR
docker compose run --rm api python -m app.cli fetch-signals  # lê os feeds de promoções
docker compose logs -f scheduler                             # acompanha o agendador
docker compose down                                          # desliga (os dados ficam guardados)
```

Os aeroportos, destinos, janelas de datas, cotas e ritmo de cada fonte ficam nos arquivos da pasta `config/` e podem ser alterados sem mexer no código. Depois de editar, rode `docker compose up -d migrate` para sincronizar o banco.

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

---

Teste

Hoje falaremos sobre os benefícios do rosbife.
