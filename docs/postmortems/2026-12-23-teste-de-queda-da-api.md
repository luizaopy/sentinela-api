# Postmortem: teste de queda da API

- **Data:** 23/12/2026 (horários de Brasília)
- **Tipo:** teste planejado
- **Serviço:** sentinela-api, ambiente `dev` (VPS)
- **Autor:** Luiz

## Resumo

A API foi parada de propósito por cerca de 12 minutos para testar os alertas. A sonda detectou a
queda e dois e-mails foram enviados. O serviço voltou sozinho, por um início agendado antes do teste.

A investigação revelou um problema maior que o teste: se a VPS reiniciasse, a API não voltaria.
Isso foi corrigido e testado em 29/12.

## Linha do tempo

| Horário | Evento | Fonte |
| --- | --- | --- |
| 16:21:57 | API parada com `systemctl stop backend` | journalctl da VPS |
| 16:23 | Primeira falha registrada pela sonda (Ohio) | Grafana, `probe_success` |
| 16:24:00 | "API fora do ar" entra em espera (`Pending`) | histórico de alertas |
| 16:27:00 | "API fora do ar" dispara | histórico de alertas |
| 16:27:35 | E-mail "API fora do ar" enviado | e-mail |
| 16:29:00 | "Orçamento de erro acabando rápido" dispara | histórico de alertas |
| 16:29:38 | E-mail do orçamento enviado | e-mail |
| 16:32:00 | "API parou de enviar métricas" entra em espera; não chegou a disparar | histórico de alertas |
| 16:34:01 | API iniciada pelo agendamento | journalctl da VPS |
| 16:36:00 | "API fora do ar" volta ao normal | histórico de alertas |

## Números

| Medida | Valor | Como calcular |
| --- | --- | --- |
| Tempo de detecção | 5 min 38 s | primeiro e-mail menos parada |
| Tempo fora do ar | 12 min 4 s | início menos parada |
| Orçamento de 14 dias consumido | 12% | minutos fora do ar ÷ 100,8 |
| Requisições com erro 502 | 20 | log do nginx |

O orçamento é de 100,8 minutos: 0,5% de 14 dias.

## Análise

**1. Quem foi afetado, e o que essa pessoa veria?**

Nenhum cliente real, porque a API ainda não tem usuários. Quem chamou a API nesses 12 minutos recebeu
erro 502 do nginx: foram 20 requisições, a maioria provavelmente da própria sonda. Com usuários de
verdade, todos teriam ficado sem o serviço, porque só existe um servidor.

**2. A causa foi um comando. Que situações reais causariam a mesma queda sem ninguém digitar nada?**

- A VPS reiniciar, por manutenção da Oracle ou falha. No dia do teste, a API não voltaria sozinha.
- Um deploy com defeito que passe nos testes, mas impeça a API de iniciar.
- Falta de memória ou disco cheio na VPS.

Se só o processo quebrar, o systemd o reinicia em 3 segundos (`Restart=always`).

**3. O que funcionou bem?**

- A sonda externa detectou a queda. As métricas da própria API não: o gráfico de erros 5xx ficou em 0%
  o tempo todo, porque uma API parada não registra erros.
- Os e-mails saíram menos de 1 minuto depois de cada alerta disparar.
- O alerta exigiu 3 minutos de falha em 2 ou mais lugares, o que evita aviso por oscilação curta.

**4. O que não funcionou, ou só deu certo por sorte?**

- A volta só aconteceu porque foi agendada antes do teste.
- O início automático estava desativado (`disabled`). Isso só foi descoberto ao investigar para este
  documento, e não pelo teste.
- Dois e-mails chegaram para o mesmo problema, e um terceiro estava a caminho.
- O texto do alerta de orçamento saiu ilegível, com mais de 100 casas decimais.
- Não havia um roteiro de recuperação: quem recebesse o e-mail teria de saber de memória o que fazer.

**5. Se fosse de madrugada e sem o agendamento, quanto tempo a API ficaria fora?**

Depende da causa:

- **Processo quebrou:** cerca de 3 segundos. O systemd reinicia.
- **VPS reiniciou:** no dia do teste, até alguém acordar e ligar a API à mão, ou seja, horas. Desde 29/12,
  ela volta sozinha; no teste de reinício, a API subiu 26 segundos depois da máquina.
- **Deploy com defeito, disco cheio ou parada manual:** ainda horas. O aviso é só por e-mail, que não
  acorda ninguém. Oito horas fora consumiriam 476% do orçamento de 14 dias.

## Ações

| Ação | Evita, detecta ou recupera? | Situação |
| --- | --- | --- |
| Arredondar o percentual no texto do alerta de orçamento | detecta | feito em 23/12 |
| Ativar o início automático da API quando a VPS liga (`systemctl enable backend`) e testar reiniciando a VPS | recupera | feito em 29/12: a API subiu 26 s depois da máquina |
| Escrever um roteiro de recuperação e citá-lo no texto do alerta | recupera | a fazer |
| Guardar no repositório a configuração do systemd e do nginx, que hoje só existe na VPS | recupera | a fazer |
| Repetir o teste de queda quando o período de teste do Grafana acabar, para confirmar os e-mails | detecta | a fazer |
