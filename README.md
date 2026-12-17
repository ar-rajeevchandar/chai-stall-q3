# Question 3 · Chai Stall DevOps practical

Run each PowerShell line in order from the same window so the variables remain available. Keep Docker Desktop running in Linux container mode. Git, GitHub CLI, Docker Compose, and Docker Scout are installed on this computer. Use your own GitHub and Docker Hub accounts when prompted.

The included Flask app serves a menu and records orders in PostgreSQL. You will add Ginger Chai on a feature branch, merge it through a pull request, publish version `1.0.0` to Docker Hub, and deploy that image with Compose.

## 1. Configure Git and connect GitHub

```powershell
Set-Location -LiteralPath 'C:\Users\arras\Downloads\2547101 devops cia3\Question 3'
New-Item -ItemType Directory -Path .\evidence -Force | Out-Null
git --version
gh --version
docker compose version
docker scout version
git init -b main
$gitName = Read-Host 'Enter the name to display on your Git commits'
$gitEmail = Read-Host 'Enter your GitHub verified email or GitHub noreply email'
git config --local user.name "$gitName"
git config --local user.email "$gitEmail"
gh auth status
```

If `gh auth status` says you are signed out, run this line and complete the browser login.

```powershell
gh auth login --hostname github.com --git-protocol https --web
```

Open [GitHub’s New repository page](https://github.com/new). Choose your account as the owner, enter `chai-stall-q3` or another unused name, and select **Public**. Leave **Add a README**, **Add .gitignore**, and **Add license** unchecked so your local project supplies the first commit. Click **Create repository**, then copy the **HTTPS** URL from the new repository’s **Quick setup** screen. It should end in `.git`.

Commit the starter app and workflow locally, then connect `origin` to the URL you copied and push `main`.

```powershell
gh auth setup-git --hostname github.com
git add -- .github .dockerignore .env.example .gitignore app.py Dockerfile docker-compose.yml menu.csv README.md requirements.txt templates tests
git commit -m 'Create Chai Stall ordering app and build workflow'
$repoRemote = Read-Host 'Paste the HTTPS repository URL from GitHub Quick setup'
git remote add origin $repoRemote
git push -u origin main
git remote -v
$repoUrl = $repoRemote -replace '\.git$', ''
Write-Output "GitHub repository $repoUrl"
```

## 2. Add a menu feature on a branch and open a pull request

```powershell
git switch -c feature/ginger-chai
Add-Content -LiteralPath .\menu.csv -Value 'ginger-chai,Ginger Chai,30' -Encoding ascii
git diff -- menu.csv
git add -- menu.csv
git commit -m 'Add Ginger Chai to the menu'
git push -u origin feature/ginger-chai
git branch -a
Start-Process $repoUrl
```

On GitHub, click **Compare & pull request**. If the banner is absent, choose **Pull requests → New pull request** and select base `main` and compare `feature/ginger-chai`. Use `Add Ginger Chai to the menu` as the title and click **Create pull request**.

Save `01-feature-branch.png` showing `feature/ginger-chai` on the open pull request. Wait for the build check to turn green, then click **Merge pull request → Confirm merge**. If a merge method menu appears, choose **Create a merge commit**. Save `02-merged-pr.png` showing the **Merged** badge and copy the pull request URL from the browser address bar. Then update your local `main`.

```powershell
$prUrl = Read-Host 'Paste the merged pull request URL from the browser'
git switch main
git pull --ff-only origin main
git log -5 --oneline --decorate
Get-Content -LiteralPath .\menu.csv
```

## 3–4. Show the automatic GitHub Actions build

```powershell
gh run list --workflow ci.yml --branch main --limit 5
Start-Process "$repoUrl/actions"
```

Open the most recent `main` push run and wait until it is **Success**. If the merge run has just been queued, refresh the page. Open the `build` job and save `03-github-actions.png` showing the green run and its dependency installation, application verification, and Docker build steps.

The workflow runs on every push and on pull requests targeting `main`. It installs Python packages, compiles the source, tests the application against a PostgreSQL service, and builds the Docker image.

## 5–6. Build, tag, and push the image

Sign in to Docker Hub. If `chai-stall` does not already exist in your Docker Hub namespace, create a public repository named `chai-stall` under your account at [Docker Hub Repositories](https://hub.docker.com/repositories).

```powershell
docker login
$dockerHubUser = Read-Host 'Enter your Docker Hub username in lowercase'
$image = "$dockerHubUser/chai-stall:1.0.0"
docker build -t chai-stall:1.0.0 .
docker tag chai-stall:1.0.0 $image
docker push $image
docker image ls $image
$imageUrl = "https://hub.docker.com/r/$dockerHubUser/chai-stall/tags?name=1.0.0"
Start-Process $imageUrl
```

Confirm Docker Hub lists tag `1.0.0`. Save the URL for submission. The [Dockerfile](Dockerfile) installs the app dependencies and runs the Waitress web server as a non-root user.

## 7. Scan the versioned image with Docker Scout

```powershell
docker scout quickview $image
docker scout cves --output .\evidence\docker-scout-cves.txt $image
Get-Content -LiteralPath .\evidence\docker-scout-cves.txt
```

Submit `evidence\docker-scout-cves.txt` with the scan findings. Scan results depend on the published image and Scout’s vulnerability database.

## 8–10. Deploy with Compose and verify PostgreSQL

```powershell
Copy-Item -LiteralPath .\.env.example -Destination .\.env
$env:CHAI_IMAGE = $image
docker compose config --quiet
docker compose pull
docker compose up -d --wait --wait-timeout 120
docker compose ps | Tee-Object -FilePath .\evidence\compose-ps.txt
curl.exe --fail --silent --show-error --max-time 15 'http://127.0.0.1:18084/healthz'
Start-Process 'http://127.0.0.1:18084/'
```

Expect `web` and `db` to be running and healthy. The health request returns `{"database":"connected"}`. Save `04-compose-containers.png` showing the running services and health output.

In the browser, select quantity `2` for **Ginger Chai** and click **Order**. Confirm that **Recent orders** shows Ginger Chai, quantity `2`, and total `₹60`. Save `05-chai-stall-order.png` showing the browser address and order.

Run these commands to read the stored order directly from PostgreSQL and verify it persists after Compose recreates the containers.

```powershell
docker compose exec -T db psql -U chai -d chai_stall -c 'SELECT id, item_slug, quantity, unit_price FROM orders ORDER BY id DESC LIMIT 5;' | Tee-Object -FilePath .\evidence\postgres-orders.txt
docker compose up -d --force-recreate --wait --wait-timeout 120
docker compose exec -T db psql -U chai -d chai_stall -c 'SELECT id, item_slug, quantity, unit_price FROM orders ORDER BY id DESC LIMIT 5;' | Tee-Object -FilePath .\evidence\postgres-orders.txt -Append
docker volume ls --filter name=chai-stall-q3_postgres-data
```

The same order ID should appear before and after recreation. The [Compose file](docker-compose.yml) connects both containers to the `chai-net` bridge network. Flask connects to PostgreSQL at `db:5432`. Only the web port is published. The `postgres-data` named volume stores database files across container recreation. Compose reads the sample password from `.env`, which Git ignores.

## Submission checklist

Save the links from this PowerShell session.

```powershell
@("GitHub repository: $repoUrl", "Merged pull request: $prUrl", "Docker Hub image: $imageUrl", "Image tag: $image") | Set-Content -LiteralPath .\evidence\submission-links.txt
```

- GitHub repository link and screenshots `01-feature-branch.png`, `02-merged-pr.png`, and `03-github-actions.png`.
- `Dockerfile`, Docker Hub link with tag `1.0.0`, and `evidence\docker-scout-cves.txt`.
- `docker-compose.yml`, `04-compose-containers.png`, and `05-chai-stall-order.png`.
- `evidence\postgres-orders.txt` as proof of database access and persistence.

### References

- [Create a repository on GitHub](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository)
- [Create a pull request on GitHub](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request)
- [Docker Scout CVE command](https://docs.docker.com/reference/cli/docker/scout/cves/)
- [Compose startup order and health checks](https://docs.docker.com/compose/how-tos/startup-order/)
