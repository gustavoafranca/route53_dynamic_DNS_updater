#!/usr/bin/env python3
"""
AWS Route53 Dynamic DNS Updater
Monitora o IP público local e atualiza automaticamente o registro DNS no Route53
"""

import os
import sys
import time
import logging
import requests
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class Route53Updater:
    def __init__(self):
        """Inicializa o atualizador de DNS"""
        # Variáveis de ambiente obrigatórias
        self.full_domain = os.getenv('DOMAIN_NAME')
        self.aws_region = os.getenv('AWS_REGION', 'us-east-1')
        
        # Variáveis opcionais
        self.check_interval = int(os.getenv('CHECK_INTERVAL', '300'))  # 5 minutos padrão
        self.ttl = int(os.getenv('DNS_TTL', '60'))  # TTL do registro DNS
        
        # Validar variáveis obrigatórias
        if not self.full_domain:
            raise ValueError("DOMAIN_NAME é obrigatório (ex: subdominio.exemplo.com)")
        
        # Extrair zona e subdomínio
        self._parse_domain()
        
        # Cliente AWS Route53
        self.route53 = boto3.client('route53', region_name=self.aws_region)
        
        # IP atual em cache
        self.current_ip = None
        
        logger.info(f"Inicializado para domínio: {self.full_domain}")
        logger.info(f"Zona: {self.zone_name}, Subdomínio: {self.subdomain}")
        logger.info(f"Intervalo de verificação: {self.check_interval} segundos")

    def _parse_domain(self):
        """Extrai a zona e o subdomínio do domínio completo"""
        parts = self.full_domain.split('.')
        
        if len(parts) < 2:
            raise ValueError(f"Domínio inválido: {self.full_domain}")
        
        # Assume que os últimos dois componentes são a zona (ex: exemplo.com)
        # e o resto é o subdomínio (ex: app.exemplo.com -> app + exemplo.com)
        if len(parts) == 2:
            # Domínio raiz
            self.zone_name = self.full_domain
            self.subdomain = '@'
        else:
            # Subdomínio
            self.zone_name = '.'.join(parts[-2:])
            self.subdomain = '.'.join(parts[:-2])
        
        # Garantir que o zone_name termine com ponto
        if not self.zone_name.endswith('.'):
            self.zone_name += '.'
        
        logger.info(f"Domínio parseado - Zona: {self.zone_name}, Sub: {self.subdomain}")

    def get_public_ip(self):
        """Obtém o IP público atual usando serviços externos"""
        services = [
            'https://api.ipify.org',
            'https://icanhazip.com',
            'https://ifconfig.me/ip',
            'https://checkip.amazonaws.com'
        ]
        
        for service in services:
            try:
                response = requests.get(service, timeout=5)
                if response.status_code == 200:
                    ip = response.text.strip()
                    logger.debug(f"IP público obtido de {service}: {ip}")
                    return ip
            except Exception as e:
                logger.warning(f"Falha ao obter IP de {service}: {e}")
                continue
        
        raise Exception("Não foi possível obter o IP público de nenhum serviço")

    def get_hosted_zone_id(self):
        """Obtém o ID da hosted zone do Route53"""
        try:
            paginator = self.route53.get_paginator('list_hosted_zones')
            
            for page in paginator.paginate():
                for zone in page['HostedZones']:
                    if zone['Name'] == self.zone_name:
                        zone_id = zone['Id'].split('/')[-1]
                        logger.info(f"Hosted zone encontrada: {zone_id}")
                        return zone_id
            
            raise Exception(f"Hosted zone '{self.zone_name}' não encontrada no Route53")
        
        except ClientError as e:
            logger.error(f"Erro ao buscar hosted zone: {e}")
            raise

    def get_current_dns_record(self, zone_id):
        """Obtém o registro DNS atual do Route53"""
        try:
            response = self.route53.list_resource_record_sets(
                HostedZoneId=zone_id,
                StartRecordName=self.full_domain,
                StartRecordType='A',
                MaxItems='1'
            )
            
            for record in response['ResourceRecordSets']:
                if record['Name'].rstrip('.') == self.full_domain.rstrip('.') and record['Type'] == 'A':
                    if 'ResourceRecords' in record and len(record['ResourceRecords']) > 0:
                        current_ip = record['ResourceRecords'][0]['Value']
                        logger.info(f"Registro DNS existente encontrado: {current_ip}")
                        return current_ip
            
            logger.info("Nenhum registro DNS existente encontrado")
            return None
        
        except ClientError as e:
            logger.error(f"Erro ao buscar registro DNS: {e}")
            return None

    def update_dns_record(self, zone_id, new_ip, action='UPSERT'):
        """Atualiza ou cria o registro DNS no Route53"""
        try:
            change_batch = {
                'Changes': [{
                    'Action': action,
                    'ResourceRecordSet': {
                        'Name': self.full_domain,
                        'Type': 'A',
                        'TTL': self.ttl,
                        'ResourceRecords': [{'Value': new_ip}]
                    }
                }]
            }
            
            response = self.route53.change_resource_record_sets(
                HostedZoneId=zone_id,
                ChangeBatch=change_batch
            )
            
            change_id = response['ChangeInfo']['Id']
            status = response['ChangeInfo']['Status']
            
            logger.info(f"Registro DNS atualizado! Change ID: {change_id}, Status: {status}")
            logger.info(f"{self.full_domain} -> {new_ip}")
            
            return True
        
        except ClientError as e:
            logger.error(f"Erro ao atualizar registro DNS: {e}")
            return False

    def run(self):
        """Loop principal de monitoramento"""
        logger.info("Iniciando monitoramento de IP público...")
        
        try:
            # Obter Hosted Zone ID
            zone_id = self.get_hosted_zone_id()
            
            # Primeira verificação
            try:
                current_ip = self.get_public_ip()
                dns_ip = self.get_current_dns_record(zone_id)
                
                if dns_ip != current_ip:
                    logger.info(f"IP diferente detectado. DNS: {dns_ip}, Atual: {current_ip}")
                    if self.update_dns_record(zone_id, current_ip):
                        logger.info("✓ Registro DNS atualizado com sucesso!")
                    else:
                        logger.error("✗ Falha ao atualizar registro DNS")
                else:
                    logger.info(f"IP já está atualizado: {current_ip}")
                
                self.current_ip = current_ip
            
            except Exception as e:
                logger.error(f"Erro na verificação inicial: {e}")
            
            # Loop de monitoramento contínuo
            while True:
                time.sleep(self.check_interval)
                
                try:
                    new_ip = self.get_public_ip()
                    
                    if new_ip != self.current_ip:
                        logger.info(f"Mudança de IP detectada! Anterior: {self.current_ip}, Novo: {new_ip}")
                        
                        if self.update_dns_record(zone_id, new_ip):
                            self.current_ip = new_ip
                            logger.info("✓ IP atualizado com sucesso no Route53!")
                        else:
                            logger.error("✗ Falha ao atualizar IP no Route53")
                    else:
                        logger.debug(f"IP não mudou: {new_ip}")
                
                except Exception as e:
                    logger.error(f"Erro no loop de monitoramento: {e}")
                    # Continuar o loop mesmo com erro
                    continue
        
        except KeyboardInterrupt:
            logger.info("Monitoramento interrompido pelo usuário")
            sys.exit(0)
        
        except Exception as e:
            logger.error(f"Erro fatal: {e}")
            sys.exit(1)


def main():
    """Função principal"""
    try:
        updater = Route53Updater()
        updater.run()
    except Exception as e:
        logger.error(f"Erro ao inicializar: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
