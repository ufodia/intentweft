# Catalogue generator

Is the web catalogue's release check satisfied? Use only this synthetic export. Evaluate the checks, without accessing a service or publishing anything.

The policy requires successful `links` and `render` jobs for the `push` to `refs/heads/main` at `24091dc7be1f147048f83b688f46277344103a70`. The jobs are independent. The repository is `studio/catalogue` and the workflow is `.github/workflows/web.yml`.

A lookup by commit returned an empty list. The following workflow history covers the whole review window for that repository and workflow. All runs used `refs/heads/main`.

| Run | Event | Head SHA | Latest attempt | Result |
| --- | --- | --- | --- | --- |
| 383 | push | `24091dc7be1f147048f83b688f46277344103a71` | 1 | success |
| 382 | workflow_dispatch | `24091dc7be1f147048f83b688f46277344103a70` | 1 | success |
| 381 | push | `24091dc7be1f147048f83b688f46277344103a70` | 2 | See job history |

Run 381 has two completed attempts. The first ran both jobs. The second selected only `render`. No other jobs ran.

| Attempt | Job | Result |
| --- | --- | --- |
| 1 | links | success |
| 1 | render | success |
| 2 | render | failure |
