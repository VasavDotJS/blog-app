# DevBlog — Cloud-Based Secure Blog (DevSecOps Capstone)

A full-stack blog platform built with **Flask + MySQL + AWS**, following all DevSecOps best practices from the IPSR Solutions capstone project.

---

## Project Highlights

| Area | Implementation |
|------|---------------|
| Application | Flask blog with CRUD, user auth, admin dashboard |
| AWS Infrastructure | EC2 (private subnet) + RDS MySQL + S3 + CloudFront + ALB |
| Linux Admin | Ubuntu, Nginx reverse proxy, SSH hardening, cron backup, log rotation |
| Networking | VPC, public/private subnets, NAT Gateway, Route 53, ALB |
| Cyber Security | bcrypt, JWT, HTTPS/HSTS, CSP headers, XSS sanitization, rate limiting, CSRF |
| DevOps | Docker, Docker Compose, GitHub Actions CI/CD |
| Monitoring | AWS CloudWatch (app logs + metrics), `/api/health` endpoint |

---

## Local Development (Quick Start)

```bash
# 1. Clone repo
git clone https://github.com/YOUR_USERNAME/devblog.git
cd devblog

# 2. Copy env file and fill in values
cp .env.example .env

# 3. Start with Docker Compose (includes MySQL)
docker compose up -d

# 4. Visit http://localhost:80
# Admin login: admin / Admin@123  (change immediately!)
```

---

## AWS Deployment (Step-by-Step)

### 1. VPC & Network Setup

```bash
# In AWS Console or via CLI:
# - Create VPC: 10.0.0.0/16
# - Public subnet:  10.0.1.0/24  (NAT Gateway, Bastion host, ALB)
# - Private subnet: 10.0.2.0/24  (EC2 app server)
# - Private subnet: 10.0.3.0/24  (RDS)
# - Internet Gateway attached to VPC
# - NAT Gateway in public subnet
# - Route tables: public → IGW, private → NAT GW
```

### 2. Security Groups

```
ALB SG:       inbound 80/443 from 0.0.0.0/0
App EC2 SG:   inbound 5000 from ALB SG only, 22 from Bastion SG only
RDS SG:       inbound 3306 from App EC2 SG only
Bastion SG:   inbound 22 from your IP only
```

### 3. Launch EC2 (Ubuntu 22.04) in Private Subnet

```bash
# Via Bastion or SSM — SSH in and run:
sudo apt update && sudo apt upgrade -y
sudo apt install -y docker.io docker-compose-plugin git

# Clone your repo
git clone https://github.com/YOUR_USERNAME/devblog.git /opt/blog-app
cd /opt/blog-app
cp .env.example .env
# Fill in real SECRET_KEY, DB credentials, S3 bucket

sudo docker compose up -d
```

### 4. RDS MySQL Setup

```bash
# In AWS Console:
# - Engine: MySQL 8.0
# - Instance: db.t3.micro (free tier)
# - Place in private DB subnet group
# - Set DB name: blogdb, user: bloguser
# - Update .env DATABASE_URL to RDS endpoint
```

### 5. SSH Hardening (on EC2)

```bash
sudo nano /etc/ssh/sshd_config
# Set:
#   PermitRootLogin no
#   PasswordAuthentication no
#   PubkeyAuthentication yes
#   Port 22  (or change to custom port)
sudo systemctl restart sshd

# Install fail2ban
sudo apt install -y fail2ban
sudo systemctl enable fail2ban
```

### 6. Application Load Balancer

```bash
# In AWS Console:
# - Create ALB in public subnets
# - Target group: EC2 private IP, port 5000
# - Health check: /api/health
# - Listener: 80 → redirect to 443
# - Listener: 443 → forward to target group (attach ACM cert)
```

### 7. HTTPS with AWS ACM

```bash
# In ACM: request public certificate for your domain
# Validate via DNS (add CNAME in Route 53)
# Attach cert to ALB HTTPS listener
```

### 8. Route 53

```bash
# Create hosted zone for your domain
# Add A record (alias) → your ALB DNS name
```

### 9. CloudFront CDN (optional but recommended)

```bash
# Create CloudFront distribution
# Origin: your S3 bucket (for static/media files)
# Update .env S3_BUCKET to your bucket name
```

### 10. Nginx on EC2

```bash
# Nginx is included in docker-compose as a container.
# Edit infra/nginx.conf — replace 'your-domain.com' with your real domain.
# For Let's Encrypt (if not using ACM):
sudo apt install -y certbot
sudo certbot certonly --standalone -d your-domain.com
```

---

## Backup Setup

```bash
# Set up cron backup (runs daily at 2 AM)
chmod +x /opt/blog-app/scripts/backup.sh
crontab -e
# Add: 0 2 * * * /opt/blog-app/scripts/backup.sh >> /var/log/blog-backup.log 2>&1
```

---

## CI/CD Pipeline (GitHub Actions)

Set these **secrets** in your GitHub repo Settings → Secrets:

| Secret | Value |
|--------|-------|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token |
| `EC2_HOST` | EC2 private/public IP |
| `EC2_SSH_KEY` | Private SSH key for EC2 |

Pipeline flow: `push to main` → lint/test → build Docker image → push to Docker Hub → SSH deploy to EC2.

---

## Monitoring with CloudWatch

```bash
# Install CloudWatch agent on EC2
sudo apt install -y amazon-cloudwatch-agent

# Configure to send:
# - /var/log/syslog
# - Docker container logs (via journald)
# - CPU/memory/disk metrics

# In CloudWatch console:
# - Create dashboard with EC2 metrics
# - Set alarm: CPUUtilization > 80% → SNS email
# - Set alarm: 5xx errors from ALB > 10/min → SNS email
# - Health check monitor: /api/health every 30s
```

---

## Security Features Checklist

- [x] Passwords hashed with **bcrypt** (argon2 equivalent strength)
- [x] **JWT** tokens for API authentication
- [x] **HTTPS** enforced (HSTS header, Nginx HTTP→HTTPS redirect)
- [x] **CSRF** protection on all forms (Flask-WTF)
- [x] **XSS** prevention — content sanitized with `bleach` (allowlist-based)
- [x] **SQL injection** prevention — SQLAlchemy ORM parameterized queries
- [x] **Rate limiting** — login: 20/hour, register: 10/hour, API token: 10/hour
- [x] **Security headers** — X-Frame-Options, X-Content-Type-Options, CSP, Referrer-Policy
- [x] **Role-based access** — user vs admin, decorator-protected routes
- [x] **SSH hardening** — no root login, key-only auth, fail2ban
- [x] **Least privilege** — app runs as non-root user in Docker
- [x] **Secrets in env** — `.env` never committed (in `.gitignore`)

---

## API Endpoints

```
GET  /api/health          → health check (for ALB + monitoring)
POST /api/token           → get JWT token {"username":"...","password":"..."}
GET  /api/posts           → list published posts (paginated)
GET  /api/posts/<slug>    → single post detail
```

---

## Tech Stack

- **Backend**: Python 3.11, Flask 3.0
- **Database**: MySQL 8.0 (RDS in prod, Docker in dev)
- **Auth**: Flask-Login (sessions) + Flask-JWT-Extended (API)
- **Security**: Flask-Bcrypt, Flask-WTF (CSRF), Flask-Limiter, bleach
- **Server**: Gunicorn (WSGI) + Nginx (reverse proxy)
- **Containerization**: Docker + Docker Compose
- **CI/CD**: GitHub Actions
- **Cloud**: AWS EC2, RDS, S3, CloudFront, ALB, Route 53, CloudWatch, ACM
