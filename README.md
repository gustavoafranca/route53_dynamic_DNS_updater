# Route53 Dynamic DNS Updater 🌐

Sistema automatizado para manter seu DNS sempre apontando para o IP público atual, ideal para redes sem IP fixo.

## 📋 Descrição

Esta aplicação monitora continuamente o IP público da rede local e atualiza automaticamente o registro DNS no AWS Route53 quando detecta mudanças. Perfeito para cenários onde você precisa:

- Acesso remoto a aplicações em redes com IP dinâmico
- Manter um subdomínio sempre acessível
- Evitar custos de IP fixo
- Automatizar a gestão de DNS para clientes

## ✨ Funcionalidades

- ✅ Detecção automática de IP público
- ✅ Criação automática de subdomínio se não existir
- ✅ Atualização automática quando o IP muda
- ✅ Suporte a qualquer subdomínio configurável
- ✅ Logs detalhados de todas as operações
- ✅ Containerizado com Docker
- ✅ Reinício automático em caso de falha
- ✅ TTL configurável para controle de cache DNS

## 🏗️ Arquitetura

```
┌─────────────────┐
│  Rede Local     │
│  (IP Dinâmico)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Docker         │
│  Container      │
│  dns-updater    │
└────────┬────────┘
         │
         ├──► Detecta IP público
         │    (ipify, ifconfig.me)
         │
         └──► Atualiza Route53
              (AWS API)
                 │
                 ▼
         ┌──────────────┐
         │ Route53 DNS  │
         │ app.seu.com  │
         └──────────────┘
```

## 🚀 Pré-requisitos

### 1. Conta AWS

- Conta AWS ativa
- Hosted Zone criada no Route53 para seu domínio
- IAM User com as seguintes permissões:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "route53:ListHostedZones",
        "route53:ListResourceRecordSets",
        "route53:ChangeResourceRecordSets"
      ],
      "Resource": "*"
    }
  ]
}
```

### 2. Docker

- Docker Engine instalado
- Docker Compose instalado

## 📦 Instalação

### 1. Clone ou copie os arquivos do projeto

```bash
cd /home/gustavofranca/Projetos/suprasoft
```

### 2. Configure as variáveis de ambiente

```bash
cp .env.example .env
nano .env
```

Configure as seguintes variáveis:

```env
# Credenciais AWS
AWS_ACCESS_KEY_ID=sua_access_key_aqui
AWS_SECRET_ACCESS_KEY=sua_secret_key_aqui
AWS_REGION=us-east-1

# Domínio completo (incluindo subdomínio)
DOMAIN_NAME=app.exemplo.com

# Intervalo de verificação (segundos)
CHECK_INTERVAL=300

# TTL do DNS (segundos)
DNS_TTL=60
```

### 3. Build e execute o container

```bash
# Build da imagem
docker-compose build

# Iniciar o serviço
docker-compose up -d
```

## 🔧 Configuração Detalhada

### Variáveis de Ambiente

| Variável | Obrigatória | Padrão | Descrição |
|----------|-------------|--------|-----------|
| `AWS_ACCESS_KEY_ID` | ✅ | - | Access Key do IAM User |
| `AWS_SECRET_ACCESS_KEY` | ✅ | - | Secret Key do IAM User |
| `DOMAIN_NAME` | ✅ | - | Domínio completo (ex: vpn.empresa.com) |
| `AWS_REGION` | ❌ | us-east-1 | Região AWS |
| `CHECK_INTERVAL` | ❌ | 300 | Intervalo de verificação em segundos |
| `DNS_TTL` | ❌ | 60 | TTL do registro DNS em segundos |

### Exemplos de Configuração

#### Exemplo 1: Aplicação corporativa
```env
DOMAIN_NAME=app.minhaempresa.com.br
CHECK_INTERVAL=300
DNS_TTL=60
```

#### Exemplo 2: VPN doméstica (verificação mais frequente)
```env
DOMAIN_NAME=vpn.casadojoao.com
CHECK_INTERVAL=120
DNS_TTL=30
```

#### Exemplo 3: Servidor de desenvolvimento (verificação menos frequente)
```env
DOMAIN_NAME=dev.projeto.io
CHECK_INTERVAL=600
DNS_TTL=300
```

## 📊 Uso

### Verificar logs

```bash
# Ver logs em tempo real
docker-compose logs -f

# Ver últimas 100 linhas
docker-compose logs --tail=100
```

### Comandos úteis

```bash
# Parar o serviço
docker-compose down

# Reiniciar o serviço
docker-compose restart

# Ver status
docker-compose ps

# Reconstruir após mudanças
docker-compose up -d --build
```

### Exemplo de Logs

```
2025-11-18 10:30:00 - INFO - Inicializado para domínio: app.exemplo.com
2025-11-18 10:30:00 - INFO - Zona: exemplo.com., Subdomínio: app
2025-11-18 10:30:00 - INFO - Intervalo de verificação: 300 segundos
2025-11-18 10:30:00 - INFO - Hosted zone encontrada: Z1234567890ABC
2025-11-18 10:30:01 - INFO - Nenhum registro DNS existente encontrado
2025-11-18 10:30:01 - INFO - Registro DNS atualizado! Change ID: /change/C123456789
2025-11-18 10:30:01 - INFO - app.exemplo.com -> 203.0.113.45
2025-11-18 10:30:01 - INFO - ✓ Registro DNS atualizado com sucesso!
2025-11-18 10:35:01 - DEBUG - IP não mudou: 203.0.113.45
```

## 🔍 Troubleshooting

### Container não inicia

```bash
# Verificar logs de erro
docker-compose logs

# Verificar se as variáveis estão corretas
docker-compose config
```

### Erro de autenticação AWS

- Verifique se `AWS_ACCESS_KEY_ID` e `AWS_SECRET_ACCESS_KEY` estão corretos
- Confirme que o IAM User tem as permissões necessárias
- Teste as credenciais com AWS CLI:
  ```bash
  aws route53 list-hosted-zones --profile seu-perfil
  ```

### DNS não atualiza

- Verifique se a Hosted Zone existe no Route53
- Confirme que o domínio está correto (ex: `app.exemplo.com`)
- Verifique se o domínio base (`exemplo.com`) existe no Route53
- Revise os logs para mensagens de erro específicas

### IP não é detectado

- O container precisa de acesso à internet
- Firewall pode estar bloqueando acesso aos serviços de detecção de IP
- Tente testar manualmente: `curl https://api.ipify.org`

## 🏢 Casos de Uso

### 1. Acesso Remoto para Clientes

```
Cliente com rede doméstica → IP Dinâmico
↓
Container monitora e atualiza
↓
cliente.suaempresa.com sempre acessível
```

### 2. VPN/Servidor Doméstico

```
Servidor em casa → IP muda periodicamente
↓
DNS atualizado automaticamente
↓
vpn.seudominio.com sempre funcionando
```

### 3. Ambiente de Desenvolvimento

```
Servidor dev com IP dinâmico
↓
Time sempre acessa pelo mesmo DNS
↓
dev.projeto.com.br atualizado automaticamente
```

## 🔐 Segurança

- ✅ Nunca commite o arquivo `.env` com credenciais reais
- ✅ Use IAM User com permissões mínimas necessárias
- ✅ Considere usar IAM Roles se rodar em EC2
- ✅ Rotacione as credenciais periodicamente
- ✅ Monitore o CloudTrail para atividades suspeitas

## 🛠️ Desenvolvimento

### Estrutura do Projeto

```
suprasoft/
├── dns_updater.py      # Script principal Python
├── Dockerfile          # Imagem Docker
├── docker-compose.yml  # Orquestração Docker
├── requirements.txt    # Dependências Python
├── .env.example        # Template de configuração
├── .dockerignore       # Arquivos ignorados no build
├── .gitignore         # Arquivos ignorados no Git
└── README.md          # Este arquivo
```

### Executar localmente (sem Docker)

```bash
# Criar ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Configurar variáveis
export DOMAIN_NAME=app.exemplo.com
export AWS_ACCESS_KEY_ID=sua_key
export AWS_SECRET_ACCESS_KEY=sua_secret

# Executar
python dns_updater.py
```

## 📝 TODO / Melhorias Futuras

- [ ] Suporte a múltiplos domínios
- [ ] Notificações por email/Slack quando IP muda
- [ ] Dashboard web para monitoramento
- [ ] Suporte a outros provedores DNS (Cloudflare, etc)
- [ ] Healthcheck HTTP endpoint
- [ ] Métricas Prometheus

## 📄 Licença

Este projeto foi desenvolvido pela **Alti Tecnologia** para atender aos clientes que necessitam de acesso remoto com IP dinâmico.

**Autor:** Gustavo França  
**Email:** gustavo.franca@altitecnologia.com  
**Empresa:** Alti Tecnologia

© 2025 Alti Tecnologia. Todos os direitos reservados.

## 🤝 Suporte

Para dúvidas ou problemas:
1. Verifique os logs: `docker-compose logs -f`
2. Revise a seção de Troubleshooting
3. Confirme as permissões AWS
4. Valide a configuração do `.env`

---

**Desenvolvido para facilitar o acesso remoto em redes com IP dinâmico** 🚀
