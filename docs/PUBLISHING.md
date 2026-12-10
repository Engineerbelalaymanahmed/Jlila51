# Publishing Jlila51 v0.1.0

Everything in the repository is ready: the tree is committed, the documentation
and release notes are written, the CI workflow is in place, and the URLs in
`CITATION.cff`, `CHANGELOG.md`, `README.md` and `CONTRIBUTING.md` point at the
final destination.

What is **not** done is the push itself: the environment this was prepared in has
no GitHub credential that can create a repository or push to one (see
§"Why this step is manual" below). These are the exact steps, in order.

## 1. Create the repository and push

```bash
# From a machine authenticated as Engineerbelalaymanahmed
cd Jlila51

gh repo create Engineerbelalaymanahmed/Jlila51 \
  --public \
  --description "Python-based cybersecurity research framework for authorized OSINT, digital intelligence, security assessment, and automated reporting." \
  --source . \
  --remote origin \
  --push
```

Without `gh`:

```bash
git remote add origin https://github.com/Engineerbelalaymanahmed/Jlila51.git
git push -u origin main
```

Then set the topics (Settings &rarr; Topics, or):

```bash
gh repo edit Engineerbelalaymanahmed/Jlila51 --add-topic cybersecurity,osint,python,security-research,digital-intelligence,domain-intelligence,security-assessment,automation
```

## 2. Watch the first CI run

The workflow has never executed on GitHub, so this is its first real test rather
than a formality. If it fails, fix the failure and re-run; do not disable or
loosen a step to make it pass.

```bash
gh run list --repo Engineerbelalaymanahmed/Jlila51 --limit 3
gh run watch --repo Engineerbelalaymanahmed/Jlila51
```

## 3. Tag and publish the release

```bash
git tag -a v0.1.0 -m "Jlila51 v0.1.0"
git push origin v0.1.0

gh release create v0.1.0 \
  --repo Engineerbelalaymanahmed/Jlila51 \
  --title "Jlila51 v0.1.0" \
  --notes-file docs/RELEASE-NOTES-v0.1.0.md \
  --verify-tag
```

## 4. Independent verification after publication

Do this from a clean directory, not from the working copy:

```bash
cd /tmp && rm -rf jlila51-verify
git clone https://github.com/Engineerbelalaymanahmed/Jlila51.git jlila51-verify
cd jlila51-verify
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
jlila51 version
jlila51 scan example.com
```

Then confirm on GitHub itself: the default branch is `main`, the latest commit
matches `git rev-parse HEAD`, the README renders (logo, tables, badges), the tag
`v0.1.0` exists, the release page shows the notes, and the CI badge is green.

## Why this step is manual

The preparation environment had:

- no `GITHUB_TOKEN` / `GH_TOKEN`, and `gh auth status` reported "You are not
  logged into any GitHub hosts";
- no git credential helper, and no `~/.git-credentials`;
- a connected GitHub account visible to the assistant's integration, but the
  integration exposes only repository *reads*, issues and pull requests — there
  is no action that creates a repository or pushes commits.

Creating a token, or driving the GitHub web UI to mint one, would be a credential
operation nobody authorised, so it was not attempted. Pushing from an
authenticated machine is the intended path.
