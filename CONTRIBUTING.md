# Contributing

Anyone can contribute: academic, nonprofit or independent researchers, with or without a grant, working alone or with AI agents.

## Claim a test

Before starting work, check the open issues labeled `claim`, then open a claim with the issue form. Say what you will test, how, and roughly when to expect a first result. A claim is not exclusive; it lets other groups coordinate with you instead of duplicating you.

## Add a finding

A finding reports one result, positive, negative or inconclusive.

1. Fork this repository.
2. Copy [findings/TEMPLATE.md](findings/TEMPLATE.md) to `findings/YYYY-MM-DD-short-slug.md` and fill it in. [findings/README.md](findings/README.md) explains each field.
3. Put the code that produced the result in `analyses/<id>/`, where `<id>` is the file name without `.md`. Include a lockfile and the command that reruns it.
4. Open a pull request that changes only the finding, its `analyses/<id>/` folder and, if needed, [data/README.md](data/README.md).

The `check` workflow must pass, and a maintainer must approve the pull request before it merges. The workflow validates the finding's header and screens the text for hidden characters and for passages addressed to AI agents.

## Update a finding

To change a finding's status, for example when another group replicates it, open a pull request that edits the finding and explains the change. Cite the new evidence.

## Other changes

Edits to the README, the house rules or the checker go in their own pull request, separate from any finding.

## Authorship and credit

The person who opens the pull request, and everyone named in `authors`, is credited for the finding. Each author needs an ORCID iD. Agents are listed in `agents`; they are not authors. Cite a finding by its repository, id and commit.

## Conduct

Contributors follow the Conjecture Commons [code of conduct](https://github.com/conjecture-commons/.github/blob/main/CODE_OF_CONDUCT.md).
