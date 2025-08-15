#!/usr/bin/env python3
import socket
import argparse
import concurrent.futures
import json
import ipaddress
import sys
from datetime import datetime

def scan_port(target, port, timeout):
    """Tente de se connecter à un port et retourne l'état"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            result = s.connect_ex((target, port))
            if result == 0:
                return {"port": port, "status": "open"}
    except Exception:
        pass
    return None

def scan_target(target, ports, timeout, threads):
    """Scanne les ports d'une cible"""
    open_ports = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        futures = [executor.submit(scan_port, target, port, timeout) for port in ports]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res:
                open_ports.append(res)
    return open_ports

def parse_ports(ports_str):
    """Convertit une chaîne de ports en liste"""
    ports = set()
    for part in ports_str.split(','):
        if '-' in part:
            start, end = part.split('-')
            ports.update(range(int(start), int(end) + 1))
        else:
            ports.add(int(part))
    return sorted(ports)

def main():
    parser = argparse.ArgumentParser(description="nmap-like Python Port Scanner")
    parser.add_argument("targets", nargs="+", help="Adresse(s) IP ou plage CIDR à scanner")
    parser.add_argument("-p", "--ports", default="1-1024", help="Plage de ports à scanner (ex: 22,80,443 ou 1-1000)")
    parser.add_argument("-t", "--threads", type=int, default=100, help="Nombre de threads (par défaut: 100)")
    parser.add_argument("-o", "--output", choices=["text", "json"], default="text", help="Format de sortie")
    parser.add_argument("--timeout", type=float, default=1.0, help="Timeout de connexion en secondes")
    args = parser.parse_args()

    ports = parse_ports(args.ports)
    all_results = {}

    print(f"[+] Scan démarré à {datetime.now().strftime('%H:%M:%S')}")
    for target in args.targets:
        try:
            targets_list = [str(ip) for ip in ipaddress.ip_network(target, strict=False)]
        except ValueError:
            targets_list = [target]

        for ip in targets_list:
            print(f"\n[+] Scan de {ip}...")
            results = scan_target(ip, ports, args.timeout, args.threads)
            all_results[ip] = results

            if args.output == "text":
                if results:
                    for r in results:
                        print(f"    Port {r['port']} : {r['status']}")
                else:
                    print("    Aucun port ouvert trouvé.")

    if args.output == "json":
        print(json.dumps(all_results, indent=2))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Scan interrompu.")
        sys.exit(0)
