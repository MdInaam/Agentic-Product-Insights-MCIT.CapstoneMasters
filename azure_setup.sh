#!/bin/bash
# Quick Setup Script for Azure Linux VM
# Run this after SSHing into your Azure Linux VM
# Usage: bash azure_setup.sh

set -e  # Exit on any error

echo "============================================"
echo "Capstone Project Azure Setup Script"
echo "============================================"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Step 1: Update system packages
echo -e "${BLUE}Step 1: Updating system packages...${NC}"
sudo apt-get update
sudo apt-get upgrade -y

# Step 2: Install Docker
echo -e "${BLUE}Step 2: Installing Docker...${NC}"
sudo apt-get install -y docker.io docker-compose git curl

# Step 3: Start Docker
echo -e "${BLUE}Step 3: Starting Docker service...${NC}"
sudo systemctl start docker
sudo systemctl enable docker

# Step 4: Add current user to docker group
echo -e "${BLUE}Step 4: Configuring Docker permissions...${NC}"
sudo usermod -aG docker $(whoami)
echo -e "${YELLOW}Note: You may need to log out and back in for Docker permissions to take effect${NC}"

# Step 5: Clone repository
echo -e "${BLUE}Step 5: Cloning repository...${NC}"
cd /home/azureuser
if [ -d "Agentic-Product-Sentiment-CapstoneMasters" ]; then
    echo "Repository already exists, pulling latest changes..."
    cd Agentic-Product-Sentiment-CapstoneMasters
    git pull origin main
else
    git clone https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git
    cd Agentic-Product-Sentiment-CapstoneMasters
fi

# Step 6: Create .env file
echo -e "${BLUE}Step 6: Setting up environment variables...${NC}"
if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${YELLOW}Created .env file. Please edit it with your settings:${NC}"
    echo "  nano .env"
    echo ""
    echo "Make sure to set:"
    echo "  - POSTGRES_PASSWORD"
    echo "  - DATABASE_URL"
    echo "  - VITE_API_BASE_URL (use your VM IP)"
else
    echo ".env file already exists"
fi

# Step 7: Check disk space
echo -e "${BLUE}Step 7: Checking disk space...${NC}"
df -h /

echo ""
echo -e "${YELLOW}Important: Ensure you have at least 10-15GB free space for the models${NC}"

# Step 8: Ready for deployment
echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}Setup Complete!${NC}"
echo -e "${GREEN}============================================${NC}"
echo ""
echo "Next steps:"
echo "1. Edit the .env file with your Azure VM IP:"
echo "   nano .env"
echo ""
echo "2. Start the application:"
echo "   docker-compose up -d"
echo ""
echo "3. Check if everything is running:"
echo "   docker-compose ps"
echo ""
echo "4. View logs:"
echo "   docker-compose logs -f"
echo ""
echo "5. Test the backend:"
echo "   curl http://localhost:8000/docs"
echo ""
echo "6. Access from your local machine:"
echo "   http://<your_azure_vm_ip>:8000  (Backend API)"
echo "   http://<your_azure_vm_ip>:3000  (Frontend)"
echo ""
echo -e "${YELLOW}Note: First model load may take 1-5 minutes. Be patient!${NC}"
