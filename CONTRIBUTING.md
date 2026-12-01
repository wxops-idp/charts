# Contributing

Every pull request to `main` runs `.github/workflows/lint-test.yaml`. Releases are cut from `main` by `release.yaml`, which runs the same workflow first and publishes nothing if it fails.

## What the checks do

| Check | What it catches |
| --- | --- |
| `check_charts.py` | A chart missing a file, a `Chart.yaml` field or unit tests that CI or the release relies on |
| `ct lint` | `helm lint`, YAML style of `Chart.yaml` and `values.yaml`, and a missing `version` bump on a changed chart |
| `helm unittest` | The expectations in `<chart>/tests/`, including every required parameter |
| Render + `kubeconform` | `values-test.yaml` renders, and the manifests are valid against Kubernetes and CRD schemas |
| `helm-docs` | `README.md` matches `README.md.gotmpl` and the `# --` comments in `values.yaml` |
| `<chart>/tests/*_test.py` | What helm-unittest cannot see, such as a template another controller evaluates (needs Go for `dexidp`) |
| `helm package` | A chart that does not package, or a package without its release notes |

Run them locally before pushing. Use the helm-docs version pinned as `HELM_DOCS_VERSION` in the workflow, other versions can format the READMEs differently (`go install github.com/norwoodj/helm-docs/cmd/helm-docs@v1.14.2`):

```bash
python3 .github/scripts/check_charts.py
python3 -m unittest discover -s .github/scripts -p 'test_*.py'
helm repo add dex https://charts.dexidp.io   # once
helm dependency build dexidp          # once, and after changing dependencies
helm unittest dexidp pinniped
helm template t dexidp -f dexidp/values-test.yaml | kubeconform -strict -ignore-missing-schemas -summary
ct lint --config ct.yaml              # needs ct, yamllint and yamale
helm-docs --chart-search-root=. --template-files=README.md.gotmpl
```

## Adding a chart

Create a top-level directory with the chart's name. CI and the release workflow find it by its `Chart.yaml`, there is no list to add it to, and dependency repositories are read from `Chart.yaml` too. It needs:

- `Chart.yaml` with `apiVersion: v2`, a `name` equal to the directory name, `version`, `appVersion` and a one-line `description`
- `values.yaml` and `values-test.yaml`
- `tests/` with at least one `*_test.yaml`
- `README.md.gotmpl` and the `README.md` that helm-docs generates from it
- `CHANGELOG.md` with a section for the version

Merging to `main` publishes it.

## Archiving a chart

Set `deprecated: true` in `Chart.yaml`, bump `version`, say in the changelog and `README.md.gotmpl` why and where to go, then run `helm-docs` and `changelog.py sync`. The release marks the chart deprecated for Helm users and the chart table shows it as archived. Keep the directory until that release is published.

## Changing a chart

1. **Bump `version` in `Chart.yaml`.** chart-releaser skips a chart whose version already has a release, so without a bump the change never ships. Use a patch bump for fixes, a minor bump for new values, and a major bump for anything that breaks an existing install. The check only applies once the version on `main` has a release tag (`<chart>-<version>`), so a version that has not shipped yet, such as the first `0.1.0`, can still change without a bump.
2. **Add a `## <version> - YYYY-MM-DD` section at the top of `<chart>/CHANGELOG.md`**, written by hand: what was added, changed or fixed, and anything the core side or an upgrade needs to know. It becomes the body of the chart's GitHub release. Then run `python3 .github/scripts/changelog.py sync` (the `chart-changelog` pre-commit hook does this) and commit the regenerated chart table in the root `README.md`, which is also what the chart site shows.
3. **Update `values-test.yaml`** when you add a feature that needs values to render. It is the baseline the tests and `kubeconform` use, so it should render the chart with its main features on.
4. **Run `helm-docs`** and commit the regenerated `README.md`.

## Required parameters and core settings

A parameter is *required* when the chart cannot produce a working install without it (an issuer, a hostname, a secret store). Required parameters are enforced in the templates with `required` or `fail`, and each one has an expectation in `<chart>/tests/`:

```yaml
- it: fails when the FederationDomain has no issuer
  template: templates/supervisor/pinniped-extras.yaml
  set:
    supervisor.federationDomain.issuer: ""
  asserts:
    - failedTemplate:
        errorMessage: "supervisor.federationDomain.issuer is required when federationDomain.create=true"
```

When a PR changes a core setting, it must do all of the following in the same PR:

- **Adding a required parameter:** add the `required` / `fail` with a message that names the value and when it applies, add a failing case like the one above, and add the value to `values-test.yaml` (and to `dexidp/ci/default-values.yaml` if the default install needs it).
- **Removing or renaming one:** update or delete its test. A test that still passes against a removed guard means the guard was never covered.
- **Making an optional value required (or the other way round):** that changes what existing installs must set, so bump the major version and say so in the PR description.

Reviewers should treat a change to `tests/` that loosens an expectation as a change to the chart's contract.
