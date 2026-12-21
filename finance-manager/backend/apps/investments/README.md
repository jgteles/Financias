# Investimentos: regras de cálculo

## Perímetro e capital

A carteira é o conjunto de posições que a Pluggy informa. O caixa da corretora fica fora dela.
A API não identifica aportes nem retiradas; eles são derivados em `services/cash_flows.py`:

- Compras e vendas do mesmo dia, na mesma conexão, se compensam: é troca de ativos, não fluxo externo.
- O excedente de compras é aporte; o excedente de vendas e amortizações é retirada.
- Venda e recompra em dias diferentes aparecem como retirada e aporte, porque o dinheiro saiu das posições nesse intervalo.
- Uma transferência só é interna se entradas e saídas do dia se anularem. Caso contrário, os cálculos afetados ficam indisponíveis.
- Usa-se `netAmount` quando informado; senão, `amount`.

**Capital líquido** = aportes - retiradas. Só é calculado quando as quantidades movimentadas explicam a posição atual.
Se não explicam, usa-se `amountOriginal`, com `net_invested_source: "provider"`. Sem os dois, fica indisponível.

## Métodos

| Método | Regra |
|---|---|
| Simples (principal) | (patrimônio - capital líquido) / capital líquido. Em um período, a base é o saldo inicial mais os fluxos líquidos. |
| TWR | Encadeia (V1 - fluxos + rendimentos pagos) / V0 entre snapshots. Exige saldo do ativo no dia de cada fluxo. |
| XIRR | Taxa anual, base 365: aportes negativos; retiradas, rendimentos pagos e saldo final positivos. Bisseção; zero ou várias raízes = indisponível. |

`value_with_income` é a rentabilidade simples somando os rendimentos pagos em dinheiro.
Períodos: `month` (mês corrente), `year` (ano corrente), `12m` (últimos 12 meses) e `total`. Os três primeiros partem do snapshot do fechamento anterior.

## Rendimentos

| Tipo | Lucro total | Simples | TWR e XIRR |
|---|---|---|---|
| Dividendo, juros, cupom e outros, pagos em dinheiro (`DEBIT`) | soma | só em `value_with_income` | entram |
| Os mesmos, reinvestidos (`CREDIT`) | já estão no saldo; não somam de novo | já no saldo | já no saldo |
| Amortização paga | não é lucro: devolve principal | reduz o capital | saída de capital |

- Lucro total = patrimônio - capital líquido + rendimentos pagos = realizado + não realizado + rendimentos pagos.
- Valorização = lucro total - todos os rendimentos.
- Rendimento em dinheiro usado em nova compra conta como rendimento e como novo capital, uma vez cada.
- A Pluggy agrupa os proventos em `INTEREST`. A separação usa a descrição; sem palavra reconhecível, vira "outros".
- Rendimentos de FII podem chegar como `SELL` sem quantidade; com descrição de provento, contam como rendimento, não como venda.
- Após mudar as regras de classificação, `python manage.py reclassify_transactions` as reaplica ao que já está gravado (`--dry-run` só conta).
- "Pendente" só aparece se a instituição enviar movimentação com data futura.

## Filtro por classe

`asset_class` (`variable_income`, `fixed_income`, `funds`, `retirement`, `coe`, `other`) restringe a análise aos ativos da classe.
Renda variável reúne os tipos `EQUITY` (ações, FIIs, BDRs, opções) e `ETF` da Pluggy.
O perímetro passa a ser a classe: vender um CDB para comprar ações é troca interna na carteira, mas aporte em renda variável.
No histórico por classe ou por ativo, o capital investido é o custo das posições mantidas em cada dia.

## Extratos da B3

A Pluggy costuma trazer só os últimos meses de renda variável. `POST /api/v1/investments/import/b3/` completa o histórico com os
extratos em Excel da Área do Investidor (`services/b3_statement.py` lê, `services/b3_import.py` cruza e grava). Sem `confirm`, nada é gravado.

- Negociação: compras e vendas. Movimentação: bonificação, desdobro, fração, proventos e amortização. O resto é listado, não adivinhado (ex.: grupamento, subscrição, transferência de custódia).
- A Pluggy prevalece: compra, venda ou evento que ela já tem no mesmo dia e ativo não entra; proventos só entram antes da primeira movimentação dela na conexão. A sincronização remove o que passar a ser coberto.
- Bonificação e desdobro mudam a quantidade, não o capital investido: o custo atribuído pela empresa não é dinheiro aplicado.
- Reenviar o mesmo período não duplica. Um histórico que já explicava a posição não é alterado se o extrato o tornar inconsistente.
- Só entram ativos da carteira atual, pelo código. O fracionário (`CMIG4F`) conta como `CMIG4`.

## Snapshots

Um por usuário e dia de Manaus, com as posições individuais. Uma nova execução atualiza apenas o dia corrente.
Um dia perdido não é recriado, pois a API só informa a posição atual. `reference_date` guarda a data real do saldo mais antigo.
Um saldo é defasado após `INVESTMENTS_STALE_AFTER_DAYS` dias (padrão: 4).

## Limitações

- Só BRL entra nos totais: não há fonte de câmbio.
- Desdobramentos e movimentações publicadas com atraso podem deixar o TWR do período indisponível.
- A sincronização incremental reconsulta 7 dias; use `{"full": true}` em `/sync/` para reler todo o histórico.
- Posição que some da API é mantida com `is_reported = false` e sai do saldo.
