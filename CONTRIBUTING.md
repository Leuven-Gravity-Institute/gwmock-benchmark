# Contributing to gwmock-benchmark

🎉 Thank you for your interest in contributing to `gwmock-benchmark`! Your
ideas, fixes, and improvements are welcome and appreciated.

Whether you’re fixing a typo, reporting a bug, suggesting a feature, or
submitting a pull request—this guide will help you get started.

## How to Contribute

<!-- prettier-ignore-start -->

1. Open an Issue

    - Have a question, bug report, or feature suggestion?
    [Open an issue](https://github.com/isaac-cf-wong/gwmock-benchmark/issues/new/choose)
    and describe your idea clearly.
    - Check for existing issues before opening a new one.

2. Fork and Clone the Repository

    ```shell
    git clone git@github.com:<username>/gwmock-benchmark.git
    cd gwmock-benchmark
    ```

3. Set Up Your Environment

    We recommend using uv to manage virtual environments for installing `gwmock-benchmark`.
    If you don't have uv installed, you can install it with pip. See the project pages for more details:

    - Install via pip: `pip install --upgrade pip && pip install uv`
    - Project pages: [uv on PyPI](https://pypi.org/project/uv/) | [uv on GitHub](https://github.com/astral-sh/uv)
    - Full documentation and usage guide: [uv docs](https://docs.astral.sh/uv/)

    ```shell
    uv sync --extra dev
    ```

4. Set Up Pre-commit Hooks

    We use **pre-commit** to ensure code quality and consistency. After syncing
    dependencies, run:

    ```shell
    uv run pre-commit install
    ```

    This installs hooks so formatting, linting, and other checks run when you
    commit.

    Types are checked with [pyright](https://microsoft.github.io/pyright/), in CI for every pull
    request and by a commit hook. It needs the packages of the `signal` extra, which are not all
    available for Python 3.15, so this command uses an environment of its own:

    ```shell
    uv run --isolated --frozen --python 3.13 --extra signal pyright
    ```

    Every file must pass pyright's default mode. The files listed under `strict` in `[tool.pyright]`
    (`pyproject.toml`) must also pass its strict mode. A new file that can pass it belongs on that
    list. Any change to the list has to be declared (see `suiteguard (spec)` below), so add the file in
    a pull request of its own after the one that brings the code. A comment that silences pyright, such as
    `# pyright: ignore`, `# pyright: basic` or `# type: ignore`, has to be declared too, and
    `typing.no_type_check` and stub files (`.pyi`) are not allowed.

    The parts of the package are in layers, and each imports only from the layers below its own: the
    command line at the top, the suites below it, and the harness and the version at the bottom. A
    commit hook checks this with [import-linter](https://import-linter.readthedocs.io/), and
    pre-commit.ci runs it for every pull request:

    ```shell
    uv run prek run import-linter --all-files
    ```

    The layers are listed in `[tool.importlinter]` (`pyproject.toml`), without exceptions. Move code
    that two layers need to the lower one rather than adding an exception. A change to the list has to
    be declared (see `suiteguard (spec)` below), so it comes in a pull request of its own, before the
    code that needs it. For a new part of the package, add its name in parentheses, such as
    `(new_part)`, to the lowest layer that is above all it will import from: the parentheses let the
    check pass while the part does not exist yet.

    Inside the package, import from the module that defines a name, not from the package itself:
    `from gwmock_benchmark import X` counts as an import of every part that the package's
    `__init__.py` imports.

    The check reads import statements, so it does not see code that is found by its name at run time,
    such as the suites that the command line gives to `importlib.import_module`. It skips a folder
    without an `__init__.py` and compiled modules; `tests/test_source_tree.py` fails on them.

    Pull request titles are validated in GitHub Actions (see
    `.github/workflows/semantic_pull_request.yml`) using the same Conventional
    Commit vocabulary described under [Commit Message Guidelines](#commit-message-guidelines).

    !!!important
        The changelog is auto-generated from commits. Use Conventional Commits
        locally so `git-cliff` can classify changes, and match that style in PR
        titles so CI passes.

5. Create a New Branch

    Give it a meaningful name like fix-typo-in-docs or feature-add-summary-option.

6. Make Changes

    - Write clear, concise, and well-documented code.
    - Follow [PEP 8](https://pep8.org/) style conventions.
    - Add or update unit tests when applicable.
    - **Keep changes atomic and focused**: one type of change per commit
      (e.g., do not mix refactoring with feature addition).

7. Run Tests

    Ensure that all tests pass before opening a pull request:

    ```shell
    uv run pytest
    ```

    A pull request is also judged by [suiteguard](https://github.com/isaac-cf-wong/suiteguard),
    with the rules and the tests as they are on `main` (`.github/workflows/suiteguard.yml`; settings
    under `[tool.suiteguard]` in `pyproject.toml`). It has three checks:

    - **suiteguard (base-tests)** runs `main`'s copy of `tests/` against the pull request's code,
      plus any test files the pull request adds. Every test that passes on `main` must also pass
      against the pull request; being skipped or not running at all counts as a failure. Editing or
      deleting a test in the pull request therefore does not change the tests that judge it, and a
      `conftest.py` added by the pull request is not used.
    - **suiteguard (coverage)** runs the pull request's own tests and compares the line and branch
      coverage of each file under `src/` with its entry in `tests/coverage_baseline.json`. The
      coverage must equal the entry: a file whose coverage fell fails, and a file whose coverage rose
      needs its entry raised in the same pull request, so that the gain is kept. A new file under
      `src/` needs at least 95% line and branch coverage. The coverage of `scripts/` is not measured.
      A run in which any test fails fails the check. When it fails, its log shows the baseline it
      measured.
    - **suiteguard (spec)** compares the pull request with `main` and lists the ways it finds in which
      it weakens the checks: a removed test or assertion, an added skip, a loosened tolerance, a
      changed checker setting, and so on. Each must be declared in the spec-change record
      (`tests/spec_changes.toml`), in a pull request that changes no code. Two kinds of change may
      come with code once they are declared, since they often cannot be split from it: an added
      suppression comment (such as `# noqa`) and an added skip.

    To change behaviour that existing tests pin down, use two pull requests:

    1. A pull request that changes no code and no record (nothing under `src/`, `scripts/` or `data/`,
       comments in Python files aside): it loosens or removes the assertions or tests that pin the
       old behaviour, and adds one entry per change, with its reason, to the spec-change record. If
       that lowers the coverage of a source file, lower its entry in `tests/coverage_baseline.json`
       too, and declare that as well.
    2. A pull request that changes the code and adds tests for the new behaviour.

    An entry names the item exactly as the check prints it, and entries already on `main` are never
    edited or removed:

    ```toml
    [[change]]
    item = "assert-removed: tests/harness/test_record.py::test_name"
    reason = "Why the assertion no longer holds, and which test pins the new rule."
    ```

    The reference of the [spec check](https://isaac-cf-wong.com/suiteguard/api/spec_check/) describes
    every kind of item, how changed calls and their tolerances are compared, and what the check
    cannot see.

    Marking an existing test `integration` takes it out of the default run, so it has to be declared
    too. **suiteguard (base-tests)** and **suiteguard (coverage)** do not run the tests with that
    mark. Keep such tests in a file of their own, as `tests/suites/test_signal_integration.py` does,
    add that file to a job in `.github/workflows/ci.yml`, and list it in `checkers`, under
    `[tool.suiteguard.spec]`: any change to its code then has to be declared.

    Do not parametrize a test over the files of `data/` or the modules of the package: loop over them
    in the test instead, with pytest's `subtests`, as `tests/test_data.py` does. Each case would count
    as a test of its own, and **suiteguard (base-tests)** would refuse every pull request that removes
    or renames one of those files.

    You can run the checks locally, with `main` merged into your branch. These commands put a copy of
    `main` and their results in a new temporary directory:

    ```shell
    work=$(mktemp -d)
    git clone --quiet --branch main https://github.com/Leuven-Gravity-Institute/gwmock-benchmark.git "$work/main"
    uvx suiteguard@0.5.0 spec --base "$work/main" --head .
    UV_PYTHON=3.13 uvx suiteguard@0.5.0 base-tests --base "$work/main" --head . --work "$work/base-tests"
    UV_PYTHON=3.13 uvx suiteguard@0.5.0 coverage check --base "$work/main" --head . --work "$work/coverage"
    ```

    To write the coverage baseline for your branch, which also adds the entries of new source files:

    ```shell
    UV_PYTHON=3.13 uvx suiteguard@0.5.0 coverage update
    ```

    This measures with the pytest and coverage settings of your branch, while the check uses those of
    `main`. If your branch changes them, take the baseline that the check prints when it fails.

8. Open a Pull Request

    Clearly describe the motivation and scope of your change. Link it to the relevant issue if applicable.
    The pull request titles should match the [Conventional Commits spec](https://www.conventionalcommits.org/).

<!-- prettier-ignore-end -->

## Commit Message Guidelines

**Why this matters:** Our changelog is automatically generated from commit
messages using git-cliff. Commit messages must follow the Conventional Commits
format and adhere to strict rules.

### Rules

<!-- prettier-ignore-start -->

1. **One type of change per commit**

    - Do not mix different types of changes (e.g., bug fixes, features, refactoring) in a single commit.
    - Example: if you refactor code AND add a feature, make two separate commits.

2. **Descriptive and meaningful messages**

    - Describe _what_ changed and _why_, not just _what_ was edited.
    - Avoid vague messages like "fix bug" or "update code";
      instead use "fix: prevent signal saturation in noise simulation" or "feat: add support for multi-detector frame merging".

3. **Follow Conventional Commits format**

    - All commit messages must follow the [Conventional Commits](https://www.conventionalcommits.org/) standard.
    - Format: `<type>(<scope>): <subject>`
    - Allowed types:
        - build: Changes that affect the build system or external dependencies
        - ci: Changes to our CI configuration files and scripts
        - docs: Documentation only changes
        - feat: A new feature
        - fix: A bug fix
        - perf: A code change that improves performance
        - refactor: A code change that neither fixes a bug nor adds a feature
        - style: Changes that do not affect the meaning of the code (white-space, formatting, missing semi-colons, etc.)
        - test: Adding missing tests or correcting existing tests
    - Example:

        ```text
        feat(signal): add BBH waveform generation for aligned-spin systems

        This commit introduces support for aligned-spin binary black hole
        waveforms using PyCBC, enabling more realistic simulations.
        ```

    - PR titles are checked automatically in the **Lint PR** workflow.

<!-- prettier-ignore-end -->

### Examples

✅ **Good commits:**

```text
feat(parser): add support for YAML configuration files
fix(logger): prevent crash on empty log messages
docs(readme): update installation instructions for clarity
refactor(utils): simplify data processing pipeline
```

❌ **Bad commits:**

```text
fixed stuff
wip: many changes
update code
more fixes (no type/scope)
```

## 💡 Tips

- Be kind and constructive in your communication.
- Keep PRs focused and atomic—smaller changes are easier to review.
- Document new features and update existing docs if needed.
- Tag your PR with relevant labels if you can.

## Licensing

By contributing, you agree that your contributions will be licensed under the
project’s GNU General Public License v3 or later (GPL-3.0-or-later).

---

Thanks again for being part of the `gwmock-benchmark` community!

---
