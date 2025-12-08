# Quick Setup Script for Azure Linux VM (Windows PowerShell)
# This script helps you connect and setup your Azure Linux VM from Windows
# Usage: .\azure_setup_from_windows.ps1

# Configuration
$AZURE_USERNAME = "azureuser"
$AZURE_VM_IP = "your_vm_ip_here"  # Replace with your actual IP
$GITHUB_REPO = "https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git"

Write-Host "============================================" -ForegroundColor Green
Write-Host "Capstone Project - Azure Setup from Windows" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""

# Step 1: Check SSH connectivity
Write-Host "Step 1: Testing SSH connection to Azure VM..." -ForegroundColor Cyan
Write-Host "VM IP: $AZURE_VM_IP"
Write-Host "Username: $AZURE_USERNAME"
Write-Host ""

$ping_test = Test-Connection -ComputerName $AZURE_VM_IP -Count 1 -Quiet
if (-not $ping_test) {
    Write-Host "WARNING: Cannot reach VM IP. Check your NSG rules and firewall." -ForegroundColor Yellow
    Write-Host "Make sure you've added NSG rules for SSH (port 22) and HTTP (ports 8000, 3000)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "To connect to your VM, run:" -ForegroundColor Yellow
Write-Host "ssh $AZURE_USERNAME@$AZURE_VM_IP" -ForegroundColor White
Write-Host ""

# Step 2: Run remote setup script
Write-Host "Step 2: Running setup on remote VM..." -ForegroundColor Cyan
Write-Host "Copy and paste this command in your SSH session:" -ForegroundColor Yellow
Write-Host ""

$setup_command = @"
curl -fsSL https://raw.githubusercontent.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/main/azure_setup.sh | bash
"@

Write-Host $setup_command -ForegroundColor White
Write-Host ""

# Step 3: Or do it manually
Write-Host "Step 3: Or run these commands manually:" -ForegroundColor Cyan
Write-Host ""

$manual_steps = @"
# Update packages
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
sudo apt-get install -y docker.io docker-compose git

# Start Docker
sudo systemctl start docker
sudo systemctl enable docker

# Add user to docker group
sudo usermod -aG docker azureuser

# Clone repository
cd /home/azureuser
git clone https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git
cd Agentic-Product-Sentiment-CapstoneMasters

# Create .env file
cp .env.example .env
nano .env  # Edit with your values

# Start application
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f
"@

Write-Host $manual_steps -ForegroundColor White
Write-Host ""

# Step 4: Environment setup for local testing
Write-Host "Step 4: Testing locally before Azure deployment..." -ForegroundColor Cyan
Write-Host ""
Write-Host "Run these commands in PowerShell on your local machine:" -ForegroundColor Yellow
Write-Host ""

$local_test = @"
# Navigate to project root
cd C:\Users\MDIna\CapstoneMasters

# Create .env file
cp .env.example .env

# Build Docker images
docker-compose build

# Start application
docker-compose up -d

# Check logs
docker-compose logs -f backend

# Test endpoint
curl http://localhost:8000/docs

# Test chat
`$body = @{
    message = 'Hello'
    chat_session_id = 'test-1'
} | ConvertTo-Json

Invoke-WebRequest -Uri http://localhost:8000/chat `
    -Method POST `
    -Headers @{'Content-Type'='application/json'} `
    -Body `$body
"@

Write-Host $local_test -ForegroundColor White
Write-Host ""

# Step 5: Testing Azure deployment
Write-Host "Step 5: After deployment on Azure, test with:" -ForegroundColor Cyan
Write-Host ""

$azure_test = @"
# Test backend API
curl http://$AZURE_VM_IP:8000/docs

# Test frontend
# Open in browser: http://$AZURE_VM_IP:3000

# Test chat endpoint
`$body = @{
    message = 'Hello from Azure'
    chat_session_id = 'azure-test-1'
} | ConvertTo-Json

Invoke-WebRequest -Uri http://$AZURE_VM_IP:8000/chat `
    -Method POST `
    -Headers @{'Content-Type'='application/json'} `
    -Body `$body
"@

Write-Host $azure_test -ForegroundColor White
Write-Host ""

# Step 6: Troubleshooting
Write-Host "Step 6: Troubleshooting Commands" -ForegroundColor Cyan
Write-Host ""

$troubleshooting = @"
# SSH into VM
ssh azureuser@$AZURE_VM_IP

# View logs
docker-compose logs -f

# View specific container logs
docker-compose logs backend
docker-compose logs frontend
docker-compose logs db

# Check running containers
docker ps

# Check if model is mounted
docker-compose exec backend ls -la /app/models/LLM/

# Check environment variables
docker-compose exec backend env | grep MODEL

# View disk usage
df -h

# Restart services
docker-compose restart

# Full restart
docker-compose down
docker-compose up -d
"@

Write-Host $troubleshooting -ForegroundColor White
Write-Host ""

Write-Host "============================================" -ForegroundColor Green
Write-Host "Setup Instructions Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Key Reminders:" -ForegroundColor Yellow
Write-Host "1. Replace 'your_vm_ip_here' with your actual Azure VM IP" -ForegroundColor White
Write-Host "2. Ensure NSG rules allow traffic on ports 22 (SSH), 8000 (API), 3000 (Web)" -ForegroundColor White
Write-Host "3. First model load may take 1-5 minutes" -ForegroundColor White
Write-Host "4. Check costs: https://portal.azure.com -> Cost Management" -ForegroundColor White
Write-Host ""
