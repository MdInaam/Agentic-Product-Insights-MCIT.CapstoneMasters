# 📋 Prerequisites

**What you need installed before you begin.**

---

## 📖 Table of Contents

1. [Required Software](#required-software)
2. [Installation Guides](#installation-guides)
3. [Verify Your Setup](#verify-your-setup)

---

## Required Software

| Software    | Version | Purpose                           | Required?      |
| ----------- | ------- | --------------------------------- | -------------- |
| **Git**     | 2.40+   | Version control                   | ✅ Yes         |
| **Python**  | 3.11+   | Backend runtime                   | ✅ Yes         |
| **Node.js** | 18+     | Frontend runtime                  | ✅ Yes         |
| **npm**     | 9+      | Package manager (comes with Node) | ✅ Yes         |
| **VS Code** | Latest  | Code editor                       | 🟡 Recommended |
| **Docker**  | 24+     | Containerization                  | 🟡 Optional    |

---

## Installation Guides

### 🪟 Windows

#### Git

1. Download from https://git-scm.com/download/win
2. Run the installer
3. Use default options (click Next through the wizard)
4. Open PowerShell and verify: `git --version`

#### Python 3.11+

1. Download from https://www.python.org/downloads/
2. **Important:** Check "Add Python to PATH" during installation
3. Run the installer
4. Open PowerShell and verify: `python --version`

#### Node.js 18+

1. Download LTS version from https://nodejs.org/
2. Run the installer with default options
3. Open PowerShell and verify: `node --version` and `npm --version`

#### VS Code

1. Download from https://code.visualstudio.com/
2. Install and launch
3. Recommended extensions:
   - Python (Microsoft)
   - Pylance
   - ESLint
   - Prettier

---

### 🍎 macOS

#### Git

```bash
# Usually pre-installed. If not:
xcode-select --install
```

#### Python 3.11+

```bash
# Using Homebrew (recommended)
brew install python@3.11

# Verify
python3 --version
```

#### Node.js 18+

```bash
# Using Homebrew
brew install node

# Verify
node --version
npm --version
```

---

### 🐧 Linux (Ubuntu/Debian)

#### Git

```bash
sudo apt update
sudo apt install git

# Verify
git --version
```

#### Python 3.11+

```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip

# Verify
python3.11 --version
```

#### Node.js 18+

```bash
# Using NodeSource repository
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# Verify
node --version
npm --version
```

---

## Verify Your Setup

Run these commands to make sure everything is installed:

### Windows (PowerShell)

```powershell
# Check all versions
Write-Host "Git: $(git --version)"
Write-Host "Python: $(python --version)"
Write-Host "Node: $(node --version)"
Write-Host "npm: $(npm --version)"
```

Expected output:

```
Git: git version 2.43.0
Python: Python 3.11.7
Node: v18.19.0
npm: 10.2.3
```

### macOS / Linux (Terminal)

```bash
# Check all versions
echo "Git: $(git --version)"
echo "Python: $(python3 --version)"
echo "Node: $(node --version)"
echo "npm: $(npm --version)"
```

---

## Optional: Docker

Docker is only needed if you want to:

- Run the full stack in containers
- Deploy to production

### Install Docker Desktop

1. Download from https://www.docker.com/products/docker-desktop/
2. Install and launch
3. Verify: `docker --version`

---

## ✅ Ready to Continue?

If all the verification commands work, you're ready to clone the repository!

---

**[← Back to Developer Guide](./README.md)** | **[Next: Cloning & Setup →](./Cloning-And-Setup.md)**
