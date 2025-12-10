# 🤝 Contributing

**How to submit your changes and collaborate on the project.**

---

## 📖 Table of Contents

1. [Git Workflow Overview](#git-workflow-overview)
2. [Making Changes](#making-changes)
3. [Committing Your Work](#committing-your-work)
4. [Pushing to GitHub](#pushing-to-github)
5. [Creating a Pull Request](#creating-a-pull-request)
6. [Git Commands Cheat Sheet](#git-commands-cheat-sheet)

---

## Git Workflow Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        GIT WORKFLOW                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. Pull latest changes                                         │
│     └── git pull origin main                                    │
│                                                                 │
│  2. Create a feature branch                                     │
│     └── git checkout -b feature/your-feature-name               │
│                                                                 │
│  3. Make your changes                                           │
│     └── Edit files, add features, fix bugs                      │
│                                                                 │
│  4. Stage your changes                                          │
│     └── git add .                                               │
│                                                                 │
│  5. Commit with a message                                       │
│     └── git commit -m "feat: Add new feature"                   │
│                                                                 │
│  6. Push to GitHub                                              │
│     └── git push origin feature/your-feature-name               │
│                                                                 │
│  7. Create a Pull Request                                       │
│     └── On GitHub, request merge into main                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Making Changes

### Step 1: Make Sure You're Up to Date

Before making changes, get the latest code:

```bash
git pull origin main
```

### Step 2: Create a Feature Branch

Never work directly on `main`. Create a branch for your work:

```bash
git checkout -b feature/your-feature-name
```

**Branch naming conventions:**

- `feature/add-dark-mode` — New feature
- `fix/login-bug` — Bug fix
- `docs/update-readme` — Documentation
- `refactor/cleanup-api` — Code refactoring

### Step 3: Make Your Changes

Edit files, add features, fix bugs. Use your favorite editor!

### Step 4: Check What Changed

See what files you modified:

```bash
git status
```

See the actual changes:

```bash
git diff
```

---

## Committing Your Work

### Step 1: Stage Your Changes

Add all changes:

```bash
git add .
```

Or add specific files:

```bash
git add Backend/app/routers/chat.py
git add Frontend/src/App.tsx
```

### Step 2: Write a Commit Message

```bash
git commit -m "feat: Add sentiment charts to dashboard"
```

**Commit message format:**

```
<type>: <short description>

<optional longer description>
```

**Types:**
| Type | When to use |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation changes |
| `style` | Formatting, no code change |
| `refactor` | Code restructuring |
| `test` | Adding tests |
| `chore` | Maintenance tasks |

**Good commit messages:**

```
feat: Add AI SQL assistant to dashboard
fix: Resolve duplicate mock IDs in scraper
docs: Update environment configuration guide
refactor: Extract chat logic into separate hook
```

**Bad commit messages:**

```
fixed stuff
WIP
asdf
update
```

---

## Pushing to GitHub

### Step 1: Push Your Branch

```bash
git push origin feature/your-feature-name
```

If it's your first time pushing this branch:

```bash
git push -u origin feature/your-feature-name
```

### Step 2: Authenticate (if needed)

**HTTPS:** Enter your GitHub username and Personal Access Token (not your password!)

**SSH:** Make sure your SSH key is set up

### Getting a Personal Access Token (PAT)

1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name like "Dev Machine"
4. Select scopes: `repo` (full access)
5. Click "Generate token"
6. Copy and save the token (you won't see it again!)

Use this token as your password when Git asks.

---

## Creating a Pull Request

### Step 1: Go to GitHub

Open the repository: https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters

### Step 2: Create Pull Request

1. Click **"Pull requests"** tab
2. Click **"New pull request"**
3. Select your branch in "compare" dropdown
4. Click **"Create pull request"**

### Step 3: Fill in Details

**Title:** Brief description of changes

```
Add AI SQL assistant feature
```

**Description:** Explain what and why

```
## What does this PR do?
- Adds natural language to SQL conversion
- Adds chat interface in SQL viewer tab
- Uses GPT-4o-mini for query generation

## How to test
1. Go to Dashboard → SQL Viewer tab
2. Type a question like "How many products do we have?"
3. Click "Generate SQL"

## Screenshots
(attach if UI changes)
```

### Step 4: Request Review

Add reviewers if required, then click **"Create pull request"**

---

## Quick Reference: Push to Main (Direct)

For small changes or if you have direct push access:

```bash
# Make sure you're on main
git checkout main

# Get latest
git pull origin main

# Make changes...

# Stage and commit
git add .
git commit -m "fix: Correct typo in readme"

# Push directly to main
git push origin main
```

---

## Git Commands Cheat Sheet

### Basic Commands

| Command               | Description            |
| --------------------- | ---------------------- |
| `git status`          | See changed files      |
| `git diff`            | See actual changes     |
| `git add .`           | Stage all changes      |
| `git add <file>`      | Stage specific file    |
| `git commit -m "msg"` | Commit with message    |
| `git push`            | Push to GitHub         |
| `git pull`            | Get latest from GitHub |

### Branch Commands

| Command                    | Description                          |
| -------------------------- | ------------------------------------ |
| `git branch`               | List branches                        |
| `git branch -a`            | List all branches (including remote) |
| `git checkout <branch>`    | Switch to branch                     |
| `git checkout -b <branch>` | Create and switch to new branch      |
| `git merge <branch>`       | Merge branch into current            |
| `git branch -d <branch>`   | Delete branch                        |

### Undo Commands

| Command                   | Description                        |
| ------------------------- | ---------------------------------- |
| `git checkout -- <file>`  | Discard changes to file            |
| `git reset HEAD <file>`   | Unstage file                       |
| `git reset --soft HEAD~1` | Undo last commit (keep changes)    |
| `git reset --hard HEAD~1` | Undo last commit (discard changes) |
| `git stash`               | Temporarily save changes           |
| `git stash pop`           | Restore stashed changes            |

### Information Commands

| Command             | Description               |
| ------------------- | ------------------------- |
| `git log`           | View commit history       |
| `git log --oneline` | Compact commit history    |
| `git show <commit>` | Show specific commit      |
| `git blame <file>`  | See who changed each line |

---

## Common Issues

### "Permission denied (publickey)"

Your SSH key isn't set up. Either:

1. Use HTTPS instead: `git remote set-url origin https://github.com/...`
2. Set up SSH keys: https://docs.github.com/en/authentication/connecting-to-github-with-ssh

### "Your branch is behind 'origin/main'"

Someone else pushed changes. Pull first:

```bash
git pull origin main
```

### "Merge conflict"

Two people changed the same code. You need to manually resolve:

1. Open the conflicted files
2. Look for `<<<<<<`, `======`, `>>>>>>` markers
3. Edit to keep the correct code
4. Remove the markers
5. `git add .` and `git commit`

### "fatal: not a git repository"

You're not in the project folder. Navigate to it:

```bash
cd path/to/Agentic-Product-Sentiment-CapstoneMasters
```

---

**[← Back to Environment Configuration](./Environment-Configuration.md)** | **[Back to Developer Guide →](./README.md)**
