# pre-requisites: pip install PyGithub PyYAML

import os
import textwrap
import yaml

from github import Github, Auth
from github.GithubException import IncompletableObject

ALIASES_FILE = 'dev-aliases.yml'
OUT_FILE = 'docs/contributors.md'
ORG_NAME = 'roboticslab-uc3m'

with open(ALIASES_FILE, 'r', encoding='utf-8') as f:
    aliases = yaml.safe_load(f)

# required fine-grained PAT permissions:
# * repository permissions: metadata (read-only)
# * organization permissions: members (read-only)
# also make sure to check the 'All repositories' checkbox
auth = Auth.Token(os.environ.get('GITHUB_PAT_AUTH', ''))

g = Github(auth=auth)
org = g.get_organization(ORG_NAME)

print(f'public repositories: {org.public_repos}')
print(f'private repositories: {org.total_private_repos}')

repos = [repo for repo in org.get_repos() if not repo.fork and '3rd-party' not in repo.topics]
print(f'retrieved {len(repos)} target repositories (excluding forks and 3rd-party)')

registered_users = {}
temp = {}
all_logins = set()

for count, repo in enumerate(repos, start=1):
    for contributor in repo.get_contributors(anon='true'):
        if contributor.type == 'Bot':
            continue

        try:
            registered_users[contributor.name or contributor.login] = contributor.login
            all_logins.add(contributor.login)
        except IncompletableObject as e:
            temp[aliases.get(contributor.name, contributor.name)] = None # anons

    print(f'({count}/{len(repos)}) {repo.name}')

temp = {k: v for k, v in temp.items() if k not in registered_users.values()} # ignore known GitHub nicknames
temp.update(registered_users) # overlapping items are overwritten by registered_users

sorted_users = dict(sorted(temp.items(), key=lambda i: i[0].casefold())) # ignore case

with open(OUT_FILE, 'w', encoding='utf-8') as f:
    f.write(textwrap.dedent(f"""\
        # Contributors

        This is a list of people who contributed to the {ORG_NAME} software ecosystem.

        """))

    for commit_name, github_nick in sorted_users.items():
        if github_nick is None:
            f.write(f'- {commit_name}\n')
            continue

        github_link = f'[{github_nick}](https://github.com/{github_nick})'

        if github_nick == commit_name:
            f.write(f'- {github_link}\n')
        else:
            f.write(f'- {commit_name} ({github_link})\n')
