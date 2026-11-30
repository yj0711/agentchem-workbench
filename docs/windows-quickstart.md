# AgentChem on Windows

Use **Windows PowerShell** for the blocks below. Open Start, type **PowerShell**, and open it. If Windows Terminal shows Command Prompt with a `C:\…>` prompt, type `powershell -NoLogo` and press Enter once. A PowerShell prompt begins with `PS`. Paste one block at a time. Stop on an error in the current block before running the next one.

## 1. Check your tools

```powershell
git --version
gh --version
python --version
```

Git saves versions on your PC. GitHub hosts a copy online. The `gh` program talks to GitHub from the terminal. Python runs AgentChem. If a tool is missing, run its corresponding installer, reopen PowerShell, and check the versions again.

```powershell
winget install --id Git.Git --exact
winget install --id GitHub.cli --exact
winget install --id Python.Python.3.12 --exact
```

## 2. Put the upgraded project in a fresh folder

Save **AgentChem-Workbench.zip** from this chat in Downloads. The original **agentchem.zip** in the Desktop folder contains your starting version. The upgraded ZIP contains the source files at the top level.

```powershell
$zip = Join-Path $env:USERPROFILE 'Downloads\AgentChem-Workbench.zip'
$project = Join-Path $env:USERPROFILE 'source\agentchem-workbench'
if (-not (Test-Path -LiteralPath $zip -PathType Leaf)) { throw "Download AgentChem-Workbench.zip into Downloads first." }
if (Test-Path -LiteralPath $project) { throw "This project folder already exists. Use a fresh folder name for a new import." }
New-Item -ItemType Directory -Force (Split-Path -Parent $project) | Out-Null
Expand-Archive -LiteralPath $zip -DestinationPath $project
Set-Location -LiteralPath $project
Get-Location
Get-ChildItem -Name
```

You should see `pyproject.toml`, `src`, `tests`, `scripts` and `sample_data`. All remaining commands run from this folder. To come back in a new terminal, run `Set-Location (Join-Path $env:USERPROFILE 'source\agentchem-workbench')`.

## 3. Initialize Git

```powershell
git init -b main
git status --short
```

A repository is a folder whose versions Git tracks. The new repository starts on a branch named `main`. At this stage, `??` means Git sees a file that you can add to the first version.

## 4. Install AgentChem in its own Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" pypdf
.\.venv\Scripts\python.exe -m agentchem.cli --help
```

`.venv` keeps project packages together. Using its Python executable directly also works on PCs that block PowerShell activation scripts. The `-e` option makes changes in `src` take effect in this installation. `dev` includes the tests and code checker. `pypdf` adds PDF reading.

## 5. Load the sample files and verify the code

```powershell
.\.venv\Scripts\python.exe -m agentchem.cli seed
.\.venv\Scripts\python.exe -m agentchem.cli stats
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests scripts
.\.venv\Scripts\python.exe scripts\verify_restart.py --out .runtime\restart.json
```

A clean seed gives four documents. The **restart** command makes a separate temporary database, queries it twice from different processes and saves both records in `.runtime\restart.json`. Expect a line beginning `PASS` and four verified passages for the shipped example. The test suite contains 26 checks.

To ask your own question directly from the command line and save its answer, run this from the same project folder.

```powershell
.\.venv\Scripts\python.exe -m agentchem.cli ask "What do the lab notes say about candidate_x solubility?" --no-auto-seed --record .runtime\my-query.json
Get-Content .runtime\my-query.json -Raw
```

## 6. Run the browser interface

```powershell
.\.venv\Scripts\python.exe -m uvicorn agentchem.backend.app:app --host 127.0.0.1 --port 8000
```

Leave this window open. In a **second PowerShell window**, run the following.

```powershell
Start-Process 'http://127.0.0.1:8000'
```

On the research desk, click **Use example question**, then **Run query**. Open **lab_notes.txt** in Evidence and compare the displayed passage with the answer. Expand **Execution trace** and click **Export JSON**. To try a spreadsheet, select **Analyze a CSV**, choose `sample_data\experiments.csv`, then run the example. E5 has the lowest IC50 in this sample and E6 the highest. Use **Ctrl+C** in the server window when you want the prompt back. If port 8000 is already occupied, use 8010 in both commands.

## 7. Save your first version and create the GitHub repository

Use the project terminal after stopping the server, or return to the project folder in the second window. Sign in interactively through GitHub. Do this in your own terminal.

```powershell
Set-Location (Join-Path $env:USERPROFILE 'source\agentchem-workbench')
gh auth login --hostname github.com --git-protocol https --web
gh auth status
gh auth setup-git
```

Set the author for this repository. The commands build GitHub's numeric-ID no-reply email from your signed-in account. Change the display name if you prefer.

```powershell
$accountLogin = gh api user --jq .login
$accountNumber = gh api user --jq .id
git config --local user.name "Yashwanth Sai Kumar Janpal"
git config --local user.email "$accountNumber+$accountLogin@users.noreply.github.com"
git add --all
git diff --cached --stat
git status --short
```

Check that the staged list contains the intended code, sample data and docs. The supplied ignore rules cover the virtual environment, local database files, journals, local settings and generated run records. Save the staged version and publish it to a **private** repository.

```powershell
git commit -m "Add AgentChem research workbench and reproducibility checks"
gh repo create agentchem-workbench --private --source=. --remote=origin --push
git remote -v
git status -sb
gh repo view --web
```

A commit is a saved version. `origin` is the name for the GitHub copy. A push sends commits there. If GitHub says you already own a repository with that name, choose another new name in `gh repo create`. If the repository was created successfully but only the push failed, inspect `git remote -v` and retry `git push -u origin main` once `origin` points to the intended URL. [GitHub CLI repository creation](https://cli.github.com/manual/gh_repo_create)

## 8. Make your next change

For a small UI edit, create a branch, open the stylesheet in a text editor, make and save your change, then review and publish it.

```powershell
git switch -c ui/refine-evidence-cards
notepad .\src\agentchem\backend\web\desk.css
git diff
.\.venv\Scripts\python.exe -m pytest
git add src/agentchem/backend/web/desk.css
git commit -m "Refine evidence card styling"
git push -u origin ui/refine-evidence-cards
gh pr create --base main --fill
```

A branch gives the change its own history. The pull request shows what changed before you merge it into `main`. The UI layout lives in `index.html`, its appearance in `desk.css`, and its interactions in `desk.js`.

## Interview demo

Ask the sample question, open its passage, and export the run record. Then show the restart command. SQLite keeps the source text and chunk identifiers on disk. The app rebuilds the NumPy search index in memory when the process starts. That makes recovery simple for this corpus. As the corpus grows, rebuilding takes more time. The next experiment would measure startup time and peak memory at increasing corpus sizes.
