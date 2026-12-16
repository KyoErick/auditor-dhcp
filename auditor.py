"""Auditoria offline de trechos DHCP IPv4 em sintaxe Cisco IOS."""

import argparse
import sys
from dataclasses import dataclass, field
from ipaddress import IPv4Address, IPv4Network
from itertools import combinations
from pathlib import Path


@dataclass
class Pool:
    nome: str
    rede: IPv4Network | None = None
    gateways: list[IPv4Address] = field(default_factory=list)


def ler(texto: str):
    """Interpreta somente as diretivas documentadas. Falha em caso de dúvida."""
    pools = {}
    exclusoes = []
    atual = None
    for numero, linha in enumerate(texto.splitlines(), 1):
        itens = linha.split()
        if not itens:
            continue
        if itens[0].startswith("!") or itens == ["exit"]:
            atual = None
            continue
        try:
            match itens:
                case ["ip", "dhcp", "excluded-address", inicio, *resto] if len(resto) <= 1:
                    primeiro = IPv4Address(inicio)
                    ultimo = IPv4Address(resto[0]) if resto else primeiro
                    if primeiro > ultimo:
                        raise ValueError("intervalo de exclusão invertido")
                    exclusoes.append((primeiro, ultimo))
                    atual = None
                case ["ip", "dhcp", "pool", nome]:
                    if nome in pools:
                        raise ValueError("nome de pool repetido")
                    atual = pools[nome] = Pool(nome)
                case ["network", endereco, mascara] if atual:
                    if atual.rede is not None:
                        raise ValueError("segunda rede no mesmo pool")
                    rede = IPv4Network((endereco, mascara))
                    if str(rede.netmask) != mascara or rede.prefixlen > 30:
                        raise ValueError("use máscara decimal de uma LAN até /30")
                    atual.rede = rede
                case ["default-router", primeiro, *outros] if atual:
                    if atual.gateways:
                        raise ValueError("segunda linha default-router no mesmo pool")
                    atual.gateways = [IPv4Address(ip) for ip in [primeiro, *outros]]
                case _:
                    raise ValueError("diretiva fora do escopo ou em bloco incorreto")
        except ValueError as erro:
            raise ValueError(f"linha {numero} — {erro}") from erro
    if not pools:
        raise ValueError("nenhum pool encontrado")
    return list(pools.values()), exclusoes


def auditar(texto: str) -> list[str]:
    pools, exclusoes = ler(texto)
    alertas = []
    for pool in pools:
        rede = pool.rede
        if not rede:
            alertas.append(f"{pool.nome} — falta network")
        if not pool.gateways:
            alertas.append(f"{pool.nome} — falta default-router")
        if not rede:
            continue
        for ip in pool.gateways:
            if ip not in rede:
                motivo = f"fora de {rede}"
            elif ip in (rede.network_address, rede.broadcast_address):
                motivo = "endereço de rede ou broadcast"
            elif not any(a <= ip <= b for a, b in exclusoes):
                motivo = "sem exclusão explícita no DHCP"
            else:
                continue
            alertas.append(f"{pool.nome} — gateway {ip} — {motivo}")

    for a, b in combinations(pools, 2):
        if a.rede and b.rede and a.rede.overlaps(b.rede):
            alertas.append(f"{a.nome} e {b.nome} — redes sobrepostas ({a.rede} e {b.rede})")
    return alertas


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", type=Path, help="trecho DHCP em texto UTF-8")
    args = parser.parse_args(argv)
    try:
        alertas = auditar(args.arquivo.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as erro:
        print(f"Entrada inválida — {erro}", file=sys.stderr)
        return 2
    for alerta in alertas:
        print(f"[REVISAR] {alerta}")
    print(f"Total de alertas = {len(alertas)}")
    return 1 if alertas else 0


if __name__ == "__main__":
    sys.exit(main())
