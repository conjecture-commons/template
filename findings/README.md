# Findings

One Markdown file per result, named `YYYY-MM-DD-short-slug.md`. Start from [TEMPLATE.md](TEMPLATE.md).

## Header fields

| Field | Required | Contents |
|---|---|---|
| `id` | yes | The file name without `.md`. |
| `title` | yes | One sentence stating the result. |
| `status` | yes | `proposed`, `supported`, `refuted`, `inconclusive` or `replicated`. |
| `date` | yes | Date of the result, `YYYY-MM-DD`. |
| `authors` | yes | One or more people, each with `name`, `orcid` and `affiliation`. |
| `agents` | yes | AI agents used, each with `model`, `harness` and `role`. Use `[]` if none. |
| `builds_on` | yes | Ids of earlier findings this one depends on. Use `[]` if none. |
| `data` | yes | Accessions, DOIs or URLs for every dataset used. |
| `claims` | no | Numbers of the claim issues this finding answers. |
| `code` | no | `analyses/<id>/` when the finding has code. |

Any other field fails the check.

## Body sections

`## Result`, `## Method`, `## Evidence`, `## Limitations` and `## Next steps`, in that order. Further sections may follow.

## Status

- `proposed`: reported by its authors and not yet tested by anyone else.
- `supported`: further evidence agrees, from the same or another group.
- `refuted`: evidence contradicts it.
- `inconclusive`: the test could not distinguish the possibilities.
- `replicated`: reproduced independently by another group, whose finding is cited.
