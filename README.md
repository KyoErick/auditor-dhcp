# Auditor de DHCP em Python

Uma checagem antes de configurar o roteador. O programa lê um trecho de configuração DHCP IPv4 em formato Cisco IOS e aponta gateways sem exclusão explícita, endereços inválidos e redes sobrepostas. Roda localmente com **Python 3.10+**, apenas com a biblioteca padrão.

## De onde veio a ideia

No [laboratório de roteamento dinâmico](https://github.com/KyoErick/laboratorio-roteamento-dinamico), cinco roteadores registraram avisos de conflito envolvendo os endereços dos gateways. A correção foi excluir o endereço `.1` de cada LAN do DHCP. Este projeto transforma essa revisão manual em uma verificação que pode ser repetida antes de aplicar mudanças.

| Cenário de demonstração | Exclusões de gateway | Alertas |
| --- | ---: | ---: |
| [Antes](antes.txt) | 0 | 5 |
| [Depois](depois.txt) | 5 | 0 |

Os dois exemplos reúnem as cinco LANs em um único arquivo para fins didáticos. São recortes reconstruídos a partir do laboratório. Para uso real, analise **um roteador por arquivo**, pois as exclusões valem para todos os pools do arquivo.

## Como reproduzir

Baixe o ZIP em **Code → Download ZIP**, extraia e abra o terminal na pasta do projeto.

```sh
python auditor.py antes.txt
python auditor.py depois.txt
python -m unittest -v
```

No Windows, você também pode usar `py` no lugar de `python`. O primeiro comando termina com código 1 porque o exemplo contém alertas intencionais.

### Exemplo de diagnóstico

```text
[REVISAR] LAN1 — gateway 192.168.1.1 — sem exclusão explícita no DHCP
```

Confira se o endereço pertence ao roteador. No exemplo, a linha que resolve esse alerta é `ip dhcp excluded-address 192.168.1.1`. Execute a análise novamente depois de atualizar o arquivo.

## Como verificar outra LAN

Crie um arquivo UTF-8, por exemplo `filial.txt`, com as diretivas abaixo e execute `python auditor.py filial.txt`.

```text
ip dhcp excluded-address 10.20.0.1 10.20.0.10
ip dhcp pool FILIAL
 network 10.20.0.0 255.255.255.0
 default-router 10.20.0.1
!
```

Use somente essas diretivas em minúsculas, nomes de pool sem espaços e máscaras decimais até /30. A exclusão pode ter um endereço ou um intervalo inclusivo. A linha `default-router` aceita vários gateways. Use `!` ou `exit` para encerrar um bloco.

| Código de saída | Interpretação |
| ---: | --- |
| 0 | Nenhum alerta nas regras verificadas |
| 1 | Revisar o plano de endereçamento |
| 2 | Arquivo ilegível, sintaxe inválida ou comando fora do escopo |

O módulo `ipaddress` verifica se cada gateway pertence à rede e se o endereço é utilizável. O programa também compara os pools entre si e avisa quando faltam as diretivas de rede ou gateway.

## Limites

A ferramenta não abre arquivos `.pkt`, não interpreta a configuração completa do IOS e não acessa equipamentos. Um alerta indica risco de configuração, sem provar que houve uma concessão conflitante. A validação de conectividade continua sendo feita no simulador ou no ambiente de teste.

Projeto desenvolvido com apoio de IA. Os [testes automatizados](test_auditor.py) cobrem os exemplos, os limites de intervalos, múltiplos gateways e entradas inválidas.
